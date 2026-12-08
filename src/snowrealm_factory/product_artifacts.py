"""Materialize agent-authored product text artifacts; never run or release them."""
import hashlib
import json
import re
import tempfile
import zipfile
from pathlib import Path
from . import licensing
from .intake_service import digest
from .planning_gate import scope_approved, scope_digest
from .portable import _artifact_name, _validate_names, SECRET

ROOT_FILES = {'SKILL.md', 'README.md', 'LICENSE.md', 'CHANGELOG.md'}
FOLDERS = {'scripts', 'references', 'assets', 'templates', 'examples', 'locales', 'tests'}
VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-[a-z0-9]+(?:[.-][a-z0-9]+)*)?')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _version(value):
    if not isinstance(value, str) or len(value) > 64 or not VERSION.fullmatch(value):
        raise ValueError('invalid product version')
    return value


def _path(name):
    if not isinstance(name, str) or not _artifact_name('source/' + name):
        raise ValueError('invalid artifact path')
    if name not in ROOT_FILES and ('/' not in name or name.split('/')[0] not in FOLDERS):
        raise ValueError('unsupported product artifact path')
    return name


def _compile(plan, proposal):
    if not isinstance(proposal, dict) or set(proposal) != {'version', 'files'}:
        raise ValueError('invalid artifact proposal')
    version = _version(proposal['version'])
    files = proposal['files']
    if not isinstance(files, list) or not 2 <= len(files) <= 100:
        raise ValueError('artifact count limit')
    required = {r['id'] for r in plan['review']['items'] if r['kind'] == 'requirement'}
    if not required:
        raise ValueError('approved requirements missing')
    from .engineering import validate_materialization
    validate_materialization(plan,files)
    payload, entries, covered = {}, {}, set()
    total = 0
    for f in files:
        if not isinstance(f, dict) or set(f) != {'path', 'content', 'requirement_ids'}:
            raise ValueError('invalid artifact fields')
        name = _path(f['path'])
        text, refs = f['content'], f['requirement_ids']
        if name in payload or not isinstance(text, str) or not text.strip() or '\x00' in text or SECRET.search(text):
            raise ValueError('duplicate, empty or possibly sensitive artifact')
        if not isinstance(refs, list) or any(not isinstance(r, str) or r not in required for r in refs) or len(set(refs)) != len(refs):
            raise ValueError('invalid requirement mapping')
        raw = text.encode('utf-8')
        total += len(raw)
        if total > 1024 * 1024:
            raise ValueError('text artifact size limit')
        payload[name] = raw
        entries[name] = {'sha256': _sha(raw), 'bytes': len(raw), 'requirement_ids': sorted(refs)}
        covered.update(refs)
    _validate_names(['source/' + name for name in payload])
    if not {'SKILL.md', 'README.md'} <= payload.keys() or covered != required:
        raise ValueError('missing entry point, guide or requirement coverage')
    skill = payload['SKILL.md'].decode('utf-8').splitlines()
    if not skill or skill[0] != '---' or '---' not in skill[1:]:
        raise ValueError('SKILL.md frontmatter required')
    front = skill[1:skill[1:].index('---') + 1]
    if not any(re.fullmatch(r'name: [a-z0-9]+(?:-[a-z0-9]+)*', line) for line in front) or not any(line.startswith('description: ') and line[13:].strip() for line in front):
        raise ValueError('SKILL.md name and description required')
    manifest = {'schema_version': 1, 'version': version, 'scope_sha256': scope_digest(plan), 'files': entries,
                'status': 'UNTESTED', 'release_authorized': False}
    return payload, manifest


def prepare_artifacts(service, job, proposal, *, expected_scope, expected_revision, apply=False, expected_sha256=None, license_path=None):
    if apply:
        licensing.require('scaffold', license_path)
    directory = service.store.directory(job)
    with service.store.locked(directory):
        state, plan = service.store.read(job), service._read(directory)
        if state['status'] != 'RUNNING' or state['revision'] != expected_revision or not scope_approved(plan) or scope_digest(plan) != expected_scope:
            raise PermissionError('current running approved scope required')
        payload, manifest = _compile(plan, proposal)
        from .production_modes import verify_delta
        verify_delta(directory,plan,manifest['version'],manifest['files'])
        sha = digest({'job': job, 'revision': expected_revision, 'manifest': manifest})
        if apply:
            if sha != expected_sha256:
                raise ValueError('artifact proposal changed since preview')
            root = directory / 'source'
            if root.is_symlink():
                raise ValueError('unsafe source directory')
            root.mkdir(exist_ok=True)
            dest = root / ('product-' + manifest['version'])
            if dest.exists() or dest.is_symlink():
                raise FileExistsError('product version exists')
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                stage = Path(tmp) / 'product'
                stage.mkdir()
                for name, raw in payload.items():
                    target = stage / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                (stage / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2), encoding='utf-8')
                stage.rename(dest)
        return {'proposal_sha256': sha, 'manifest': manifest, 'applied': apply,
                'artifact_directory': 'source/product-' + manifest['version'] if apply else None,
                'tests_executed': False, 'release_authorized': False}


def _read_version(directory, version):
    root = directory / 'source' / ('product-' + _version(version))
    path = root / 'manifest.json'
    if root.parent.is_symlink() or root.is_symlink() or path.is_symlink():
        raise ValueError('unsafe artifact directory')
    with path.open('rb') as f:
        raw = f.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('manifest size limit')
    from .portable import _strict_json
    manifest = _strict_json(raw)
    if (not isinstance(manifest,dict) or set(manifest) != {'schema_version','version','scope_sha256','files','status','release_authorized'}
            or type(manifest['schema_version']) is not int or manifest['schema_version'] != 1 or manifest['version'] != version
            or not isinstance(manifest['scope_sha256'],str) or not re.fullmatch('[a-f0-9]{64}',manifest['scope_sha256'])
            or manifest['status'] != 'UNTESTED' or manifest['release_authorized'] is not False
            or not isinstance(manifest['files'], dict) or not 2 <= len(manifest['files']) <= 100
            or not {'SKILL.md','README.md'} <= manifest['files'].keys()):
        raise ValueError('invalid artifact manifest')
    names = set()
    for p in root.rglob('*'):
        if p.is_symlink() or not (p.is_dir() or p.is_file()):
            raise ValueError('unsafe artifact')
        if p.is_file():
            names.add(p.relative_to(root).as_posix())
    if names != set(manifest['files']) | {'manifest.json'}:
        raise ValueError('artifact inventory changed')
    payload = {}
    total = 0
    _validate_names(['source/' + name for name in manifest['files']])
    for name, entry in manifest['files'].items():
        _path(name)
        if (not isinstance(entry,dict) or set(entry)!={'sha256','bytes','requirement_ids'}
                or not isinstance(entry['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',entry['sha256'])
                or type(entry['bytes']) is not int or not 1<=entry['bytes']<=1048576
                or not isinstance(entry['requirement_ids'],list) or any(not isinstance(x,str) for x in entry['requirement_ids'])
                or len(set(entry['requirement_ids']))!=len(entry['requirement_ids'])):
            raise ValueError('invalid artifact entry')
        with (root / name).open('rb') as f:
            raw = f.read(1048577)
        total += len(raw)
        if total > 1048576 or len(raw) != entry['bytes'] or _sha(raw) != entry['sha256']:
            raise ValueError('artifact content changed')
        if SECRET.search(raw.decode('utf-8')):
            raise ValueError('possibly sensitive artifact')
        payload[name] = raw
    return manifest, payload


def verify_artifacts(service, job, version):
    directory = service.store.directory(job)
    with service.store.locked(directory):
        manifest, _ = _read_version(directory, version)
    return {'version': version, 'integrity': 'MATCH', 'manifest_sha256': digest(manifest),
            'tests_executed': False, 'release_authorized': False}


def export_draft(service, job, version, output, *, expected_sha256, license_path=None):
    """Export an explicitly untested product candidate, not a commercial release."""
    licensing.require('package', license_path)
    directory = service.store.directory(job)
    output = Path(output).resolve()
    if output.is_relative_to(service.store.root) or not output.name.endswith('-DRAFT.zip'):
        raise ValueError('draft ZIP must be outside job storage and end with -DRAFT.zip')
    with service.store.locked(directory):
        manifest, payload = _read_version(directory, version)
        if digest(manifest) != expected_sha256:
            raise ValueError('manifest changed since verification')
    payload['manifest.json'] = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8')
    with output.open('xb') as file:
        try:
            with zipfile.ZipFile(file, 'w', compression=zipfile.ZIP_STORED) as z:
                for name in sorted(payload):
                    z.writestr(zipfile.ZipInfo(name), payload[name])
        except BaseException:
            file.close()
            output.unlink(missing_ok=True)
            raise
    return {'version': version, 'archive_sha256': _sha(output.read_bytes()), 'files': sorted(payload),
            'status': 'UNTESTED_DRAFT', 'release_authorized': False}

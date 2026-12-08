"""Local package integrity and separate marketplace draft; no publishing authority."""
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path
from . import licensing
from .intake_service import digest
from .portable import _strict_json, _validate_names, _check_private_text
from .product_artifacts import _path, _version

LIMIT = 4 * 1048576
SHA = re.compile(r'[a-f0-9]{64}')
ENGINEERING = {'engineering/planning.json', 'engineering/TODO.md',
               'engineering/source-manifest.json', 'engineering/delivery-review.json', 'engineering/README.md'}
REQUIRED = {'SKILL.md', 'README.md', 'LICENSE.md', 'CHANGELOG.md'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_package(path, *, expected_sha256=None, expected_version=None, expected_kind=None):
    """Validate bounded existing SRF-PACKAGE/1 bytes, not an authenticity claim."""
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT + 262144:
        raise ValueError('invalid package file')
    with path.open('rb') as f:
        raw = f.read(LIMIT + 262145)
    if len(raw) > LIMIT + 262144:
        raise ValueError('package file too large')
    archive_sha = sha(raw)
    if expected_sha256 is not None and archive_sha != expected_sha256:
        raise ValueError('archive hash mismatch')
    import io
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos = z.infolist()
            names = [i.filename for i in infos]
            if not 3 <= len(names) <= 106 or len(set(names)) != len(names) or 'manifest.json' not in names:
                raise ValueError('invalid package inventory')
            if sum(i.file_size for i in infos) > LIMIT:
                raise ValueError('package payload limit')
            for i in infos:
                if i.is_dir() or i.flag_bits & 1 or stat.S_IFMT(i.external_attr >> 16) not in (0, stat.S_IFREG):
                    raise ValueError('unsafe package entry')
                if i.compress_type != zipfile.ZIP_STORED:
                    raise ValueError('unsupported package compression')
            manifest = _strict_json(z.read('manifest.json'))
            if not isinstance(manifest, dict) or set(manifest) != {'protocol','version','kind','status','release_authorized','files'} or manifest['protocol'] != 'SRF-PACKAGE/1':
                raise ValueError('invalid package manifest')
            version = _version(manifest['version']); kind = manifest['kind']; status = manifest['status']
            valid = {('buyer','UNTESTED_DRAFT'):False, ('buyer','OWNER_APPROVED_LOCAL_RELEASE'):True, ('development','DEVELOPMENT_ONLY'):False}
            if (kind,status) not in valid or manifest['release_authorized'] is not valid[kind,status]:
                raise ValueError('invalid package authority label')
            if expected_version is not None and version != expected_version or expected_kind is not None and kind != expected_kind:
                raise ValueError('package identity mismatch')
            entries = manifest['files']
            if not isinstance(entries,dict) or set(entries) != set(names)-{'manifest.json'}:
                raise ValueError('manifest coverage mismatch')
            product = []
            for name, entry in entries.items():
                if kind == 'buyer':
                    if name.startswith('tests/'):
                        raise ValueError('buyer package contains tests')
                    product.append(_path(name))
                elif name.startswith('product/'):
                    product.append(_path(name[8:]))
                elif name not in ENGINEERING:
                    raise ValueError('unknown development metadata')
                data = z.read(name)
                if not isinstance(entry,dict) or set(entry) != {'sha256','bytes'} or type(entry['bytes']) is not int or entry['bytes'] != len(data) or entry['sha256'] != sha(data):
                    raise ValueError('package entry hash mismatch')
                data.decode('utf-8'); _check_private_text(data)
            _validate_names(['source/'+n for n in product])
            if not {'SKILL.md','README.md'} <= set(product):
                raise ValueError('package missing skill entry')
            if status == 'OWNER_APPROVED_LOCAL_RELEASE' and not REQUIRED <= set(product):
                raise ValueError('release missing required documents')
            if kind == 'development':
                if not ENGINEERING <= entries.keys():
                    raise ValueError('development metadata incomplete')
                planning = _strict_json(z.read('engineering/planning.json'))
                if planning.get('approval') is not None or planning.get('production_authorized') is not False:
                    raise ValueError('development package carries approval')
    except (zipfile.BadZipFile, RuntimeError, UnicodeError, KeyError, TypeError) as exc:
        raise ValueError('invalid package') from exc
    return {'protocol':'SRF-PACKAGE-VERIFICATION/1','version':version,'kind':kind,'status':status,
            'archive_sha256':archive_sha,'manifest_sha256':digest(manifest),'files':sorted(entries),
            'integrity':'MATCH','authenticity':'NOT_VERIFIED','release_authorized':False}


def listing_preview(service, job, version, details, *, license_path=None):
    """A separate seller-only draft. Never embed listing data in buyer ZIP."""
    licensing.require('package',license_path)
    fields = {'title','description','minimum_host','minimum_plan','limitations','support','license_summary'}
    if not isinstance(details,dict) or set(details) != fields:
        raise ValueError('listing fields required')
    for value in details.values():
        if not isinstance(value,str) or not value.strip() or len(value)>4000 or '\x00' in value:
            raise ValueError('invalid listing text')
        _check_private_text(value)
    from .delivery import preview
    p = preview(service,job,version)
    payload = {'protocol':'SRF-LISTING-DRAFT/1','version':version,'product_manifest_sha256':p['manifest_sha256'],
               'details':dict(details),'buyer_files':p['buyer_files'],'readiness':'UNVERIFIED_DRAFT',
               'claims':'SELLER_DECLARED_NOT_VERIFIED','publication_authorized':False,'release_authorized':False}
    return {**payload,'listing_sha256':digest(payload)}

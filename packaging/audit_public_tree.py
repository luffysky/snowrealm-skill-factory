"""Fail-closed public development snapshot check; not a full secret/history audit."""
import argparse
import json
from pathlib import Path
import re
import stat
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from snowrealm_factory.security_scan import CREDENTIAL

ROOT_FILES = frozenset({'.gitignore', 'README.md', 'SKILL.md', 'HANDOVER.md', 'TODO.md', 'pyproject.toml'})
PUBLIC_PATHS = tuple(re.compile(p) for p in (
    r'\.github/workflows/[A-Za-z0-9_-]+\.ya?ml',
    r'docs/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.md',
    r'docs/evidence/P07-public-baseline\.json',
    r'interfaces/browser/[A-Za-z0-9_-]+\.(?:html|js)',
    r'owner-tools/issue_license\.py',
    r'owner-tools/accept_issuer\.py',
    r'packaging/[A-Za-z0-9_-]+\.py',
    r'packaging/requirements-[A-Za-z0-9_-]+\.(?:txt|lock)',
    r'src/snowrealm_factory/[A-Za-z0-9_]+\.py',
    r'tests/[A-Za-z0-9_]+\.py',
    # Fixed, synthetic P09-T010 prompt/expectation cases. No user transcripts.
    r'tests/fixtures/beginner-discovery-cases\.json',
    # Small, explicitly reviewed owner acceptance utility. Keep this allowlist
    # narrow; a broad tools/** exception would hide new code.
    r'tools/owner_acceptance_inventory\.py',
    # Reviewed offline Community text-to-ZIP user utility; no network access.
    r'tools/community-skill-packager\.html',
))
MAX_FILE = 1024 * 1024
MAX_TOTAL = 8 * 1024 * 1024
MAX_ENTRIES = 1000


def audit(archive_path):
    """Read an exact committed ZIP without extracting or executing contents."""
    issues = []
    count = total = 0
    seen = set()
    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ENTRIES:
            return {'status':'BLOCK', 'files':0, 'findings':[{'code':'ENTRY_LIMIT'}]}
        for info in infos:
            name = info.filename
            parts = name.rstrip('/').split('/')
            if '\\' in name or any(p in ('', '.', '..') for p in parts) or ':' in name:
                issues.append({'code':'UNSAFE_PATH'}); continue
            key = name.rstrip('/').casefold()
            if key in seen:
                issues.append({'code':'DUPLICATE_PATH'}); continue
            seen.add(key)
            mode = stat.S_IFMT(info.external_attr >> 16)
            if info.is_dir():
                if mode not in (0, stat.S_IFDIR): issues.append({'code':'UNSAFE_ENTRY'})
                continue
            count += 1
            if mode not in (0, stat.S_IFREG) or info.flag_bits & 1:
                issues.append({'code':'UNSAFE_ENTRY'}); continue
            if name not in ROOT_FILES and not any(p.fullmatch(name) for p in PUBLIC_PATHS):
                issues.append({'code':'UNREVIEWED_PATH'}); continue
            total += info.file_size
            if info.file_size > MAX_FILE or total > MAX_TOTAL:
                issues.append({'code':'SIZE_LIMIT'}); continue
            with archive.open(info) as member:
                raw = member.read(MAX_FILE + 1)
            if len(raw) != info.file_size or len(raw) > MAX_FILE:
                issues.append({'code':'SIZE_MISMATCH'}); continue
            try:
                content = raw.decode('utf-8')
            except UnicodeError:
                issues.append({'code':'NON_TEXT', 'path':name}); continue
            if '\x00' in content:
                issues.append({'code':'NON_TEXT', 'path':name}); continue
            for match in CREDENTIAL.finditer(content):
                issues.append({'code':'POSSIBLE_CREDENTIAL', 'path':name,
                               'line':content.count('\n', 0, match.start()) + 1})
    if count == 0:
        issues.append({'code':'EMPTY_SNAPSHOT'})
    return {'status':'BLOCK' if issues else 'PASS', 'files':count, 'findings':issues,
            'scope':'CURRENT_PUBLIC_DEVELOPMENT_TREE_ONLY'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    try:
        result = audit(args.archive)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, NotImplementedError):
        result = {'status':'BLOCK','findings':[{'code':'INVALID_SNAPSHOT'}]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result['status'] == 'PASS' else 1)

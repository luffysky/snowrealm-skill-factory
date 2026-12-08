"""Build a deterministic, manual-load AI Native DEVELOPMENT kit from one source."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
HOSTS = frozenset('chatgpt codex claude claude-code workbuddy cursor gemini-cli opencode codebuddy deepseek openclaw antigravity copilot cline other'.split())
DOCS = ('DELIVERY', 'FIRST-RUN', 'MOBILE-I18N', 'OPPORTUNITY-LAB', 'PRODUCT-CONTRACT',
        'PRODUCT-ENGINEERING', 'PRODUCT-MODULES', 'INTERFACES', 'PRODUCT-LIFECYCLE', 'QUALITY-LAB', 'REFERENCE-INTAKE', 'SAHP', 'TOKEN-EFFICIENCY')
MODULES = ('__init__ acceptance audit_store benchmark bootstrap browser_intake catalog change_impact checkpoints '
           'contracts core_cli delivery economics github_handover gui host_adapter host_probes host_setup intake_service interaction '
           'job_state job_store licensing locales navigation onboarding operations opportunity planning_gate '
           'portable product_artifacts product_blueprint production_gate protocol quality quality_score reference_intake '
           'release research_store research_tools security_scan tasks text_handover workbench').split()


def _read(root, name):
    p = root
    for part in Path(name).parts:
        p = p / part
        if p.is_symlink():
            raise ValueError('symlink source')
    if not p.is_file():
        raise ValueError('required source missing: ' + name)
    with p.open('rb') as f:
        raw = f.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('source exceeds limit')
    raw.decode('utf-8')
    return raw


def build(host, output, *, root=ROOT, mode='files'):
    if host not in HOSTS or mode not in ('files', 'text'):
        raise ValueError('unsupported host or mode')
    root = Path(root).resolve()
    output = Path(output).resolve()
    if output.is_relative_to(root) or not output.name.endswith('-DEVELOPMENT.zip'):
        raise ValueError('output must be external and labeled DEVELOPMENT')
    names = ['SKILL.md'] + ['docs/' + d + '.md' for d in DOCS]
    if mode == 'files':
        names += ['pyproject.toml', 'packaging/requirements-runtime-linux-py313.lock', 'packaging/requirements-runtime.lock', 'packaging/requirements-build-backend.lock'] + ['src/snowrealm_factory/' + m + '.py' for m in MODULES]
    files = {name: _read(root, name) for name in names}
    start = ('# SnowRealm Skill Factory - development kit\n\n'
             f'Target host: {host}. Delivery mode: {mode}.\n\n'
             'Manual file loading only. Native installation and activation have NOT been verified. '
             'Read SKILL.md first and select the language before checking actual host tools. '
             'Never infer execution capability from a device or host name. '
             'No license, issuer trust anchor, paid assets, customer data or release authorization is included. '
             'Use the available host file tools or the text fallback; do not run untrusted scripts automatically.\n')
    files['START.md'] = start.encode('utf-8')
    if mode == 'text':
        files['START-TEXT.md'] = (start + '\nLoad only the current task resource separately; do not paste every document.\n\n' +
            '## Reference: SKILL.md\n\n' + files['SKILL.md'].decode('utf-8')).encode('utf-8')
    manifest = {'protocol': 'SRF-HOST-KIT/1', 'host': host, 'mode': mode,
                'status': 'DEVELOPMENT', 'host_acceptance': 'NOT_RUN', 'release_authorized': False,
                'files': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
                          for name, raw in sorted(files.items())}}
    files['manifest.json'] = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8')
    with output.open('xb') as f:
        try:
            with zipfile.ZipFile(f, 'w', compression=zipfile.ZIP_STORED) as archive:
                for name, raw in sorted(files.items()):
                    archive.writestr(zipfile.ZipInfo(name), raw)
        except BaseException:
            f.close()
            output.unlink(missing_ok=True)
            raise
    return {**manifest, 'archive_sha256': hashlib.sha256(output.read_bytes()).hexdigest()}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('host', choices=sorted(HOSTS))
    p.add_argument('output', type=Path)
    p.add_argument('--mode', choices=['files', 'text'], default='files')
    args = p.parse_args()
    print(json.dumps(build(args.host, args.output, mode=args.mode), ensure_ascii=False, indent=2))

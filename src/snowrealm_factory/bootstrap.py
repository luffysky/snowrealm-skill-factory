"""Local-first environment probes and portable preferences."""
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from .onboarding import route, STATUSES
from .locales import choose

DEFAULTS = {'language': 'zh-TW', 'interface': 'auto', 'interaction': 'guided',
            'allow_paid_api': False, 'github_opt_in': False, 'language_confirmed': False,
            'conversation_language': 'zh-TW', 'research_language': 'zh-TW',
            'product_language': 'zh-TW', 'documentation_language': 'zh-TW',
            'target_market': 'unspecified'}
HOST_CAPABILITIES = frozenset({'network', 'github_write', 'archive_download', 'mcp',
                               'native_forms', 'gui', 'config', 'host_ai'})

def probe(workspace):
    """Probe only the selected directory and the current Python process."""
    root = Path(workspace)
    caps = {name: 'UNKNOWN' for name in HOST_CAPABILITIES}
    frozen = bool(getattr(sys, 'frozen', False))
    caps.update(python='UNKNOWN' if frozen else 'VERIFIED', cli='VERIFIED', script_execution='UNKNOWN',
                workspace_read='UNAVAILABLE', workspace_write='UNAVAILABLE',
                shell='UNKNOWN', git='UNKNOWN')
    try:
        with os.scandir(root) as entries:
            next(entries, None)
        caps['workspace_read'] = 'VERIFIED'
    except OSError:
        pass
    try:
        with tempfile.TemporaryFile(dir=root) as f:
            f.write(b'srf-probe'); f.seek(0)
            if f.read() == b'srf-probe':
                caps['workspace_write'] = 'VERIFIED'
    except OSError:
        pass
    if not frozen:
        try:
            run = subprocess.run([sys.executable, '-I', '-c', 'print("srf-probe")'],
                                 capture_output=True, text=True, timeout=5, check=True)
            if run.stdout.strip() == 'srf-probe':
                caps['script_execution'] = 'VERIFIED'
        except (OSError, subprocess.SubprocessError):
            pass
    shell = shutil.which('cmd.exe' if os.name == 'nt' else 'sh')
    if shell:
        caps['shell'] = 'REPORTED'
        args = [shell, '/d', '/c', 'echo srf-probe'] if os.name == 'nt' else [shell, '-c', 'printf srf-probe']
        try:
            run = subprocess.run(args, capture_output=True, text=True, timeout=5, check=True)
            if run.stdout.strip() == 'srf-probe':
                caps['shell'] = 'VERIFIED'
        except (OSError, subprocess.SubprocessError):
            pass
    if shutil.which('git'):
        caps['git'] = 'REPORTED'
    from .python_runtime import diagnose
    return {'python_diagnostic': diagnose(frozen=frozen), 'schema_version': 1, 'os': platform.system(),
            'python_version': platform.python_version(), 'capabilities': caps}

def preferences(values=None):
    if values is None:
        values = {}
    if not isinstance(values, dict) or set(values) - set(DEFAULTS):
        raise ValueError('unknown preference')
    p = {**DEFAULTS, **values}
    choose(p['language'])
    for key in ('conversation_language','research_language','product_language','documentation_language'):
        if key not in values: p[key] = p['language']
        choose(p[key])
    if not isinstance(p['target_market'], str) or not p['target_market'].strip() or len(p['target_market']) > 120:
        raise ValueError('invalid target market')
    if p['interface'] not in ('auto', 'native', 'gui', 'cli', 'config'):
        raise ValueError('invalid interface')
    if p['interaction'] not in ('guided', 'expert', 'auto'):
        raise ValueError('invalid interaction')
    if any(type(p[k]) is not bool for k in ('allow_paid_api', 'github_opt_in', 'language_confirmed')):
        raise ValueError('consent must be boolean')
    return p

def save_preferences(path, values):
    """Atomic replacement; no runtime capabilities or credentials persisted."""
    p = preferences(values)
    _atomic_json(path, p)
    return p

def _atomic_json(path, p):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.preferences-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(p, f, ensure_ascii=False, indent=2)
            f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


def load_preferences(path):
    path = Path(path)
    return preferences(json.loads(path.read_text(encoding='utf-8'))) if path.exists() else preferences()

def setup(workspace, values=None, reports=None, *, network_probe=False):
    if type(network_probe) is not bool:
        raise ValueError('network probe must be explicitly enabled')
    p = preferences(values); runtime = probe(workspace)
    # Host assertions are not proof. Only an independently exercised adapter may promote them.
    for key, value in (reports or {}).items():
        if key not in HOST_CAPABILITIES or value not in STATUSES:
            raise ValueError('invalid host report')
        runtime['capabilities'][key] = 'REPORTED' if value == 'VERIFIED' else value
    if network_probe:
        from .host_probes import probe_operations, public_network_probe
        statuses, _ = probe_operations({'network': public_network_probe})
        runtime['capabilities'].update(statuses)
        runtime['probe_scope'] = {'network': 'PINNED_PUBLIC_HTTPS_FIXTURE_ONLY'}
    return {'preferences': p, 'runtime': runtime,
            'route': route(runtime['capabilities'], p['interface'], p['github_opt_in'])}


def initialize(workspace, profile_dir, values=None, reports=None):
    """Refresh runtime evidence on every launch; saved runtime is never trusted as current."""
    directory = Path(profile_dir)
    saved = load_preferences(directory / 'preferences.json')
    overrides = preferences({**saved, **(values if values is not None else {})})
    result = setup(workspace, overrides, reports)
    save_preferences(directory / 'preferences.json', overrides)
    _atomic_json(directory / 'runtime.json', result['runtime'])
    return result

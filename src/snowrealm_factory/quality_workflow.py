"""Registered external host trials and version-bound reviewer worksheets.

No provider call, arbitrary code execution, network access or release authority.
Host traces and reviewer identity require independent human verification.
"""
import copy
import json
from datetime import datetime, timezone

from . import licensing
from .benchmark import _keys, evaluate, digest_bytes
from .host_profiles import profile
from .intake_service import digest
from .paired_capture import _snapshot, _json, _public_text, SESSION
from .quality import _evidence
from .security_scan import CREDENTIAL



def _entitled(license_path):
    licensing.require('record', license_path)
    licensing.require('benchmark', license_path)


def _prepare(service, job, version, spec):
    _keys(spec, 'host config source bundle')
    host = profile(spec['host'])
    bundle = spec['bundle']
    if bundle is not None:
        if not isinstance(bundle, dict) or any(not isinstance(v, str) for v in bundle.values()):
            raise ValueError('competitor bundle must be text files')
        bundle = {k: v.encode('utf-8') for k, v in bundle.items()}
    registration, plan, payloads = _snapshot(service, job, version, spec['config'], spec['source'], bundle)
    cases = {c['id']: c['input'] for c in plan['benchmark']['cases']}
    if any(CREDENTIAL.search(value) for value in cases.values()):
        raise ValueError('possible sensitive host input')
    slots = [{'case_id': s['case_id'], 'repetition': s['repetition'], 'arm': arm,
              'input': cases[s['case_id']]} for s in registration['schedule'] for arm in s['order']]
    payload_hashes = {arm: {k: digest_bytes(v) for k, v in sorted(files.items()) if not k.startswith('tests/')}
                      for arm, files in payloads.items()}
    packet = {'protocol': 'SRF-HOST-TRIAL/1', 'registration': registration,
              'host': host, 'payload_sha256': payload_hashes, 'slots': slots,
              'execution': 'NOT_RUN', 'release_authorized': False}
    if len(json.dumps(packet,ensure_ascii=False).encode('utf-8')) > 1000000:
        raise ValueError('host trial packet size limit')
    return packet, plan


def preview(service, job, version, spec):
    packet, _ = _prepare(service, job, version, spec)
    return {**packet, 'packet_sha256': digest(packet)}


def register(service, job, version, spec, *, expected_sha256, confirm, license_path=None):
    """Create the registration before external runs; do not execute the host."""
    _entitled(license_path)
    spec = copy.deepcopy(spec)
    packet, _ = _prepare(service, job, version, spec)
    sha = digest(packet)
    if expected_sha256 != sha:
        raise ValueError('stale host trial preview')
    if not callable(confirm) or confirm(copy.deepcopy(packet)) is not True:
        raise PermissionError('host trial registration requires confirmation')
    _entitled(license_path)
    if _prepare(service, job, version, spec)[0] != packet:
        raise ValueError('host trial changed during confirmation')
    directory = service.store.directory(job)
    with service.store.locked(directory):
        _current(service, job, version, packet)
        root = directory / 'evidence'
        if root.is_symlink():
            raise ValueError('unsafe evidence root')
        root.mkdir(exist_ok=True)
        run = root / ('host-trial-' + sha)
        run.mkdir()
        _json(run / 'registration.json', {'packet': packet, 'packet_sha256': sha,
              'registered_at': datetime.now(timezone.utc).isoformat()})
    return {**packet, 'packet_sha256': sha, 'registered': True,
            'registration_trust': 'LOCAL_NOT_TAMPER_PROOF'}


def _current(service, job, version, packet):
    from .acceptance import _plan
    directory = service.store.directory(job)
    r = packet['registration']
    if (service._read(directory)['revision'] != r['planning_revision']
            or service.store.read(job)['revision'] != r['lifecycle_revision']
            or _plan(service, job, version)['manifest_sha256'] != r['manifest_sha256']):
        raise ValueError('registered product changed')


def report(service, job, version, spec, observations, *, license_path=None):
    """Recompute from registered cases and separate actual output/trace files."""
    _entitled(license_path)
    _keys(observations, 'packet_sha256 trials')
    packet, plan = _prepare(service, job, version, spec)
    sha = digest(packet)
    if observations['packet_sha256'] != sha:
        raise ValueError('host trial registration mismatch')
    directory = service.store.directory(job)
    version_key = version + '@' + packet['registration']['manifest_sha256']
    regpath = 'evidence/host-trial-' + sha + '/registration.json'
    receipts = []
    used = {regpath}
    sessions = set()
    slots = {(s['case_id'], s['repetition'], s['arm']) for s in packet['slots']}
    rows = observations['trials']
    if not isinstance(rows, list) or len(rows) > len(slots):
        raise ValueError('host trial count')
    seen = {}
    total = 0
    def evidence(item):
        nonlocal total
        _keys(item, 'path sha256')
        e = _evidence(directory, item['path'], version_key)
        if e['sha256'] != item['sha256'] or e['path'] in used:
            raise ValueError('changed or reused host evidence')
        raw = (directory / e['path']).read_bytes()
        if digest_bytes(raw) != e['sha256'] or b'\x00' in raw or CREDENTIAL.search(raw.decode('utf-8')):
            raise ValueError('unsafe or changed host evidence')
        total += len(raw)
        if total > 7 * 1048576:
            raise ValueError('host evidence total limit')
        used.add(e['path'])
        receipts.append(e)
        return e['path']
    with service.store.locked(directory):
        _current(service, job, version, packet)
        reg = _evidence(directory, regpath, version_key)
        raw = (directory / regpath).read_bytes()
        from .portable import _strict_json
        saved = _strict_json(raw)
        _keys(saved, 'packet packet_sha256 registered_at')
        if digest_bytes(raw) != reg['sha256'] or saved['packet'] != packet or saved['packet_sha256'] != sha:
            raise ValueError('registration changed')
        receipts.append(reg)
        for row in rows:
            _keys(row, 'case_id repetition arm status session_id profile trigger output trace')
            key = (row['case_id'], row['repetition'], row['arm'])
            if type(row['repetition']) is not int or key not in slots or key in seen:
                raise ValueError('unknown or repeated host trial')
            status = row['status']
            if status == 'NOT_RUN':
                if any(row[k] is not None for k in ('session_id', 'profile', 'trigger', 'output', 'trace')):
                    raise ValueError('NOT_RUN cannot carry observed evidence')
                seen[key] = {'status': 'NOT_RUN', 'output': None}
                continue
            sid = row['session_id']
            if (status not in ('COMPLETED', 'ERROR') or row['profile'] != spec['config']['profile']
                    or not isinstance(sid, str) or not SESSION.fullmatch(sid) or sid in sessions):
                raise ValueError('invalid status, profile or fresh session')
            _public_text(sid)
            sessions.add(sid)
            trigger = row['trigger']
            if trigger not in ('SKILL_ACTIVE', 'SKILL_INACTIVE', 'MANUAL_LOADED', 'NO_SKILL', 'UNKNOWN'):
                raise ValueError('invalid trigger')
            expected = 'NO_SKILL' if key[2] == 'baseline' and spec['config']['baseline']['kind'] == 'no_skill' else (
                'MANUAL_LOADED' if packet['host']['delivery'] == 'MANUAL_FILE_OR_TEXT' else 'SKILL_ACTIVE')
            evidence(row['trace'])
            seen[key] = {'status': status if trigger == expected else 'ERROR', 'output': evidence(row['output'])}
    missing = {'status': 'NOT_RUN', 'output': None}
    trials = [{'case_id': s['case_id'], 'repetition': s['repetition'],
               **{arm: seen.get((s['case_id'], s['repetition'], arm), missing) for arm in ('baseline', 'candidate')}}
              for s in packet['registration']['schedule']]
    checked = evaluate(service, job, version, {**plan['benchmark'], 'trials': trials}, license_path=license_path)
    _entitled(license_path)
    if _prepare(service, job, version, spec)[0] != packet:
        raise ValueError('host trial changed during review')
    with service.store.locked(directory):
        _current(service, job, version, packet)
        for e in receipts:
            if _evidence(directory, e['path'], version_key) != e:
                raise ValueError('host evidence changed')
    return {'protocol': 'SRF-HOST-TRIAL-REPORT/1', 'packet_sha256': sha,
            'observations': {'plan_sha256': plan['plan_sha256'], 'trials': trials},
            'report': checked, 'evidence': receipts, 'host_identity': 'CALLER_REPORTED',
            'trigger_verification': 'TRACE_PRESENT_NOT_AUTHENTICATED',
            'native_trigger_claim': 'NOT_INDEPENDENTLY_VERIFIED', 'release_authorized': False}


def capability_checks(plan):
    """Derive mandatory objective reviewer checks from the approved scope."""
    contract = (plan.get('review') or {}).get('product_blueprint', {}).get('engineering')
    if contract is None:
        return {}
    checks = {'capability:' + c['id']: {'dimension': c['dimension'], 'responsible': c['responsible'],
              'requirement': c['requirement'], 'acceptance': c['acceptance'], 'deliverable': c['deliverable'],
              'resolution': c['resolution']} for c in contract['capabilities'] if c['mandatory']}
    checks['professional_scope'] = copy.deepcopy(contract['safety'])
    return checks

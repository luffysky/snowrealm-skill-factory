"""Offline entitlement checks. Public local code is not tamper-proof DRM."""
import base64
import json
import re
from pathlib import Path
from datetime import datetime, timezone
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

LEVELS = {'community':0,'creator':1,'professional':2,'studio':3,'enterprise':4}
# Community must be able to complete and export one Skill. Paid editions add
# scale/assurance workflows; they must not put the core deliverable behind pay.
FEATURES = {'route':0,'init':0,'status':0,'doctor':0,'validate':0,'discover':0,'scaffold':0,'advance':0,'record':0,'package':0,'gui':0,'handover':1,'batch':1,'benchmark':2,'adapt':2,'custom_policy':3,'enterprise_policy':4}
PRODUCT = 'snowrealm-skill-factory'
RELEASE_SERIES = '0.2'
PUBLIC_KEY = Path(__file__).with_name('issuer-public.pem')
EDITION_POLICY = Path(__file__).with_name('edition-policy.json')


def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def read_json(path, limit=65536):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result: raise ValueError('duplicate JSON key')
            result[k] = v
        return result
    with Path(path).open('rb') as stream:
        raw = stream.read(limit+1)
    if len(raw)>limit: raise ValueError('entitlement file too large')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique)


def edition_ceiling():
    """Absent in the public development source; generated in each edition kit."""
    if not EDITION_POLICY.exists() and not EDITION_POLICY.is_symlink():
        return 'enterprise'
    try:
        if EDITION_POLICY.is_symlink(): raise ValueError('symlink policy')
        p = read_json(EDITION_POLICY)
        if not isinstance(p, dict) or set(p) != {'schema_version','product','release_series','edition'} or type(p['schema_version']) is not int or p['schema_version'] != 1 or p['product'] != PRODUCT or p['release_series'] != RELEASE_SERIES or p['edition'] not in LEVELS:
            raise ValueError('invalid distribution policy')
        return p['edition']
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        raise PermissionError('invalid distribution policy') from exc


def effective_edition(edition):
    return min((edition, edition_ceiling()), key=LEVELS.__getitem__)


def verify(path, key_path=PUBLIC_KEY):
    if path is None: return {'edition':'community','license_id':'community'}
    try:
        envelope=read_json(path)
        if set(envelope) != {'payload','signature'}: raise ValueError('invalid envelope')
        data=envelope['payload']
        if not isinstance(data,dict) or not {'product','edition','license_id','release_series'} <= set(data) or set(data)-{'product','edition','license_id','release_series','expires_at'}:
            raise ValueError('invalid entitlement fields')
        key=load_pem_public_key(Path(key_path).read_bytes())
        if not isinstance(key,Ed25519PublicKey): raise ValueError('invalid issuer key')
        key.verify(base64.b64decode(envelope['signature'],validate=True),canonical(data))
        if data['product']!=PRODUCT or data['edition'] not in LEVELS or not isinstance(data['license_id'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',data['license_id']) or data['release_series'] != RELEASE_SERIES:
            raise ValueError('invalid entitlement or release series')
        if 'expires_at' in data:
            expiry=datetime.fromisoformat(data['expires_at'].replace('Z','+00:00'))
            if expiry.tzinfo is None or expiry<=datetime.now(timezone.utc): raise ValueError('expired license')
        return data
    except (OSError,KeyError,TypeError,ValueError,AttributeError,RecursionError,InvalidSignature) as exc:
        raise PermissionError('License verification failed; contact issuer') from exc


def require(feature, license_path=None):
    data=verify(license_path)
    edition=effective_edition(data['edition'])
    if LEVELS[edition]<FEATURES[feature]: raise PermissionError(f'{feature} requires a higher edition')
    return {**data,'edition':edition}

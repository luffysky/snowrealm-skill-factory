"""Offline signed entitlement verification. Local code is not tamper-proof."""
import base64, json
from pathlib import Path
from datetime import datetime, timezone
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
LEVELS = {'community':0,'creator':1,'professional':2,'studio':3,'enterprise':4}
FEATURES = {'route':0,'init':0,'status':0,'doctor':0,'validate':0,'discover':1,'scaffold':1,'advance':1,'record':1,'package':1,'gui':1,'handover':1,'batch':2,'benchmark':2,'adapt':2,'custom_policy':3,'enterprise_policy':4}
PRODUCT = 'snowrealm-skill-factory'
PUBLIC_KEY = Path(__file__).with_name('issuer-public.pem')
def canonical(data): return json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def verify(path, key_path=PUBLIC_KEY):
    if path is None: return {'edition':'community','license_id':'community'}
    try:
        envelope=json.loads(Path(path).read_text(encoding='utf-8')); data=envelope['payload']
        key=load_pem_public_key(Path(key_path).read_bytes())
        if not isinstance(key,Ed25519PublicKey): raise ValueError('invalid issuer key')
        key.verify(base64.b64decode(envelope['signature'],validate=True),canonical(data))
        if data['product']!=PRODUCT or data['edition'] not in LEVELS or not data['license_id']: raise ValueError('invalid entitlement')
        if data.get('expires_at'):
            expiry=datetime.fromisoformat(data['expires_at'].replace('Z','+00:00'))
            if expiry.tzinfo is None or expiry<=datetime.now(timezone.utc): raise ValueError('expired license')
        return data
    except (OSError,KeyError,TypeError,ValueError,InvalidSignature) as exc: raise PermissionError('License verification failed; contact issuer') from exc
def require(feature, license_path=None):
    data=verify(license_path)
    if LEVELS[data['edition']]<FEATURES[feature]: raise PermissionError(f'{feature} requires a higher edition')
    return data

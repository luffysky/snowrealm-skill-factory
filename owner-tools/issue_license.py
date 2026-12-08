"""Offline owner-only tooling. Never include in customer kits or run in shared hosts."""
import argparse
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    BestAvailableEncryption, Encoding, PrivateFormat, PublicFormat, load_pem_private_key)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from snowrealm_factory import licensing as L


def external(path):
    p = Path(path)
    if p.is_symlink():
        raise ValueError('symlink path')
    p = p.resolve()
    if p.is_relative_to(ROOT):
        raise ValueError('owner material must be outside source repository')
    return p


def write_new(path, raw, mode=0o600):
    p = external(path)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        p.unlink(missing_ok=True)
        raise
    return p


def password(value):
    if not isinstance(value, bytes) or len(value) < 12:
        raise ValueError('use a passphrase of at least 12 bytes')
    return value


def generate(path, passphrase):
    key = Ed25519PrivateKey.generate()
    raw = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8,
                            BestAvailableEncryption(password(passphrase)))
    write_new(path, raw)
    return {'status':'KEY_CREATED', 'private_key_exported':False}


def load(path, passphrase):
    with external(path).open('rb') as f:
        raw = f.read(16385)
    if len(raw) > 16384:
        raise ValueError('key file too large')
    key = load_pem_private_key(raw, password(passphrase))
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError('Ed25519 key required')
    return key


def public_key(path, passphrase, output):
    key = load(path, passphrase).public_key()
    write_new(output, key.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo), 0o644)
    return {'fingerprint':hashlib.sha256(key.public_bytes(Encoding.Raw, PublicFormat.Raw)).hexdigest()}


def issue(path, passphrase, output, *, edition, license_id=None, expires_at=None):
    if edition not in L.LEVELS or edition == 'community':
        raise ValueError('paid edition required')
    key = load(path, passphrase)
    data = dict(product=L.PRODUCT, edition=edition, license_id=license_id or uuid.uuid4().hex,
                release_series=L.RELEASE_SERIES)
    if expires_at is not None:
        data['expires_at'] = expires_at
    envelope = {'payload':data, 'signature':base64.b64encode(key.sign(L.canonical(data))).decode('ascii')}
    raw = json.dumps(envelope, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8')
    # Use the same verifier as the buyer before publishing any license file.
    with tempfile.TemporaryDirectory() as tmp:
        pem = Path(tmp) / 'public.pem'
        pem.write_bytes(key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
        candidate = Path(tmp) / 'license.json'
        candidate.write_bytes(raw)
        L.verify(candidate, pem)
    write_new(output, raw)
    return {'license_id':data['license_id'], 'edition':edition, 'release_series':L.RELEASE_SERIES}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('generate'); q.add_argument('private_key',type=Path)
    q = sub.add_parser('public-key'); q.add_argument('private_key',type=Path); q.add_argument('output',type=Path)
    q = sub.add_parser('issue'); q.add_argument('private_key',type=Path); q.add_argument('output',type=Path)
    q.add_argument('--edition',choices=[e for e in L.LEVELS if e!='community'],required=True)
    q.add_argument('--license-id'); q.add_argument('--expires-at')
    a=p.parse_args()
    phrase=getpass.getpass('Private-key passphrase: ').encode('utf-8')
    if a.cmd=='generate':
        if phrase!=getpass.getpass('Repeat passphrase: ').encode('utf-8'):
            p.error('passphrases differ')
        result=generate(a.private_key,phrase)
    elif a.cmd=='public-key': result=public_key(a.private_key,phrase,a.output)
    else: result=issue(a.private_key,phrase,a.output,edition=a.edition,license_id=a.license_id,expires_at=a.expires_at)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__': main()

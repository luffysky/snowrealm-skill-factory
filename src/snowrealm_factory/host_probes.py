"""Operation-specific capability checks for trusted host bindings.

No credentials, paid API calls, publication, or unapproved remote writes.
"""
import hashlib
import http.client
import io
import re
import secrets
import ssl
import zipfile
from urllib.parse import urlsplit
from dataclasses import dataclass


OPERATIONS = frozenset({'network', 'archive_download', 'mcp', 'github_write'})
REPO = re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+')
SHA256 = re.compile(r'[a-f0-9]{64}')
LIMIT = 65536
# Public, immutable, product-owned fixture. No job data or user-supplied URL
# enters this request. A blocked endpoint means UNKNOWN, not global offline.
PUBLIC_FIXTURE_URL = ('https://raw.githubusercontent.com/luffysky/snowrealm-skill-factory/'
                      'e5df54d4e160e5048d22f1d94c8ca94ca1eef71a/README.md')
PUBLIC_FIXTURE_SHA256 = '4113a57c822e7fd77910ead889f5dd3dc45e970b3e4418db070eda5de902c945'


def fetch_public_fixture(url, limit):
    """One explicit HTTPS GET; verify TLS, no redirect or credentials."""
    if url != PUBLIC_FIXTURE_URL or type(limit) is not int or not 0 < limit <= LIMIT:
        raise ValueError('fixture outside allowlist')
    parsed = urlsplit(PUBLIC_FIXTURE_URL)
    conn = http.client.HTTPSConnection(parsed.hostname, port=443, timeout=5,
                                       context=ssl.create_default_context())
    try:
        conn.request('GET', parsed.path, headers={'Accept': 'text/plain', 'Connection': 'close',
                                                  'User-Agent': 'SnowRealm-Factory-Probe/1'})
        with conn.getresponse() as response:
            if response.status != 200:
                return None
            raw = response.read(limit + 1)
            return raw if len(raw) <= limit else None
    finally:
        conn.close()


def public_network_probe():
    """Only the pinned fixture read is proven; not search or paid API access."""
    return network_read(fetch_public_fixture, PUBLIC_FIXTURE_URL, PUBLIC_FIXTURE_SHA256)


def network_read(fetch, url, expected_sha256):
    """Fetch a trusted, allowlisted public HTTPS fixture with a known digest.

    The host binding must enforce the endpoint allowlist, timeout and byte limit.
    No endpoint from imported product data is eligible.
    """
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('public HTTPS fixture required')
    if not isinstance(expected_sha256, str) or not SHA256.fullmatch(expected_sha256):
        raise ValueError('trusted fixture digest required')
    raw = fetch(url, LIMIT)
    return isinstance(raw, bytes) and 0 < len(raw) <= LIMIT and hashlib.sha256(raw).hexdigest() == expected_sha256 or None


def archive_roundtrip(transfer):
    """Verify bytes retrieved through the actual download path, not ZIP creation."""
    marker = secrets.token_hex(16).encode('ascii')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as archive:
        archive.writestr('probe.txt', marker)
    raw = buf.getvalue()
    received = transfer('srf-capability-probe.zip', raw)
    return isinstance(received, bytes) and received == raw or None


def mcp_ping(exchange):
    """Exercise MCP ping on an already-authorized connected session."""
    rid = secrets.token_hex(16)
    response = exchange({'jsonrpc': '2.0', 'id': rid, 'method': 'ping'})
    return isinstance(response, dict) and response.get('jsonrpc') == '2.0' and response.get('id') == rid and response.get('result') == {} and 'error' not in response or None


def github_permission(read_repository, repository):
    """Read only the explicitly selected repository's permission metadata.

    A push flag is REPORTED, not proof of a successful write. Actual authorized
    branch creation/readback is handled by github_handover.create_handover.
    """
    if not isinstance(repository, str) or not REPO.fullmatch(repository):
        raise ValueError('explicit repository required')
    info = read_repository(repository)
    if not isinstance(info, dict) or info.get('repository_full_name') != repository:
        return 'UNKNOWN'
    if info.get('visibility') != 'private':
        return 'UNAVAILABLE'
    permissions = info.get('permissions')
    if not isinstance(permissions, dict):
        return 'UNKNOWN'
    push = permissions.get('push')
    return 'REPORTED' if push is True else 'UNAVAILABLE' if push is False else 'UNKNOWN'


def probe_operations(operations, *, github_opt_in=False):
    """Run only trusted callbacks, one per requested operation.

    Each callback is constructed by the installed adapter using the checks
    above. Ordinary results may verify operations, but GitHub metadata never
    grants write authority. Failures are redacted, with no automatic retries.
    """
    if type(github_opt_in) is not bool or not isinstance(operations, dict):
        raise ValueError('invalid operation probe configuration')
    if any(k not in OPERATIONS or not callable(v) for k, v in operations.items()):
        raise ValueError('invalid operation probe')
    statuses, skipped = {}, []
    for name, operation in operations.items():
        if name == 'github_write' and not github_opt_in:
            skipped.append(name)
            continue
        try:
            result = operation()
        except Exception:
            result = None
        if name == 'github_write':
            statuses[name] = result if isinstance(result, str) and result in ('REPORTED', 'UNAVAILABLE', 'UNKNOWN') else 'UNKNOWN'
        else:
            statuses[name] = 'VERIFIED' if result is True else 'UNAVAILABLE' if result is False else 'UNKNOWN'
    return statuses, skipped


@dataclass(frozen=True)
class HostBindings:
    """Installed, trusted host callables; never construct from imported job data.

    Each callable is supplied by the host integration, not discovered by name.
    External I/O timeouts and permission checks belong to that integration.
    No API credentials, arbitrary URLs or repository writes are accepted here.
    """
    fetch: object = None
    transfer: object = None
    exchange: object = None
    read_repository: object = None
    repository: str | None = None

    def operations(self):
        for value in (self.fetch, self.transfer, self.exchange, self.read_repository):
            if value is not None and not callable(value):
                raise ValueError('invalid trusted host binding')
        if (self.read_repository is None) != (self.repository is None):
            raise ValueError('repository and read binding must be supplied together')
        if self.repository is not None and (not isinstance(self.repository, str) or not REPO.fullmatch(self.repository)):
            raise ValueError('explicit repository required')
        operations = {}
        if self.fetch is not None:
            operations['network'] = lambda: network_read(self.fetch, PUBLIC_FIXTURE_URL, PUBLIC_FIXTURE_SHA256)
        if self.transfer is not None:
            operations['archive_download'] = lambda: archive_roundtrip(self.transfer)
        if self.exchange is not None:
            operations['mcp'] = lambda: mcp_ping(self.exchange)
        if self.read_repository is not None:
            operations['github_write'] = lambda: github_permission(self.read_repository, self.repository)
        return operations

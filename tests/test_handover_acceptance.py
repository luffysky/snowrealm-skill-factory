import hashlib
import json
import unittest
import zipfile
from unittest.mock import patch

import test_portable
from snowrealm_factory.portable import import_snapshot, read_snapshot, _bounded_read
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.production_gate import begin


class HandoverAcceptanceTests(unittest.TestCase):
    def setUp(self):
        f = test_portable.PortableTests('test_roundtrip')
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.f = f
        f.export()

    def rewrite(self, name, raw):
        with zipfile.ZipFile(self.f.zip) as archive:
            files = {n: archive.read(n) for n in archive.namelist()}
        if name != 'manifest.json':
            manifest = json.loads(files['manifest.json'])
            manifest['files'][name] = hashlib.sha256(raw).hexdigest()
            files['manifest.json'] = json.dumps(manifest).encode()
        files[name] = raw
        with zipfile.ZipFile(self.f.zip, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for n, data in files.items():
                archive.writestr(n, data)

    def test_duplicate_manifest_keys(self):
        with zipfile.ZipFile(self.f.zip) as archive:
            raw = archive.read('manifest.json')
        self.rewrite('manifest.json', b'{"protocol":"SAHP/2",' + raw[1:])
        self.assertRaises(ValueError, read_snapshot, self.f.zip)

    def test_duplicate_plan_keys(self):
        with zipfile.ZipFile(self.f.zip) as archive:
            raw = archive.read('planning.json')
        self.rewrite('planning.json', b'{"revision":9,' + raw[1:])
        self.assertRaises(ValueError, read_snapshot, self.f.zip)

    def test_nonfinite_json(self):
        with zipfile.ZipFile(self.f.zip) as archive:
            raw = archive.read('planning.json')
        self.rewrite('planning.json', b'{"invalid":NaN,' + raw[1:])
        self.assertRaises(ValueError, read_snapshot, self.f.zip)

    def test_bounded_member_read(self):
        with zipfile.ZipFile(self.f.zip) as archive:
            self.assertRaises(ValueError, _bounded_read, archive, 'planning.json', 10)

    def test_import_requires_new_approval_and_entitlement(self):
        s = self.f.s
        with patch('snowrealm_factory.portable.licensing.require'):
            import_snapshot(s, self.f.zip, 'b')
        plan = s._read(s.store.directory('b'))
        scope = scope_digest(plan)
        def start():
            return begin(s, 'b', action='start', expected_revision=0,
                         expected_scope=scope, authorize=lambda *_: True)
        with patch('snowrealm_factory.production_gate.licensing.require'):
            self.assertRaises(PermissionError, start)
        approve(s, 'b', expected_revision=0, expected_digest=scope, confirm=lambda _: True)
        self.assertRaises(PermissionError, start)
        with patch('snowrealm_factory.production_gate.licensing.require'):
            self.assertEqual(start()['status'], 'RUNNING')

    def test_rejects_unlicensed_import(self):
        self.assertRaises(PermissionError, import_snapshot, self.f.s, self.f.zip, 'b')
        self.assertFalse(self.f.s.store.directory('b').exists())

import importlib.util
import pathlib
import tempfile
import unittest
import zipfile

spec=importlib.util.spec_from_file_location('release_assets',pathlib.Path(__file__).resolve().parents[1]/'packaging/release_assets.py')
assets=importlib.util.module_from_spec(spec)
spec.loader.exec_module(assets)

class ReleaseAssetTests(unittest.TestCase):
    def test_reproducibility_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);src=root/'assets';src.mkdir()
            (src/'candidate.tgz').write_bytes(b'fixture')
            a=root/'a.zip';b=root/'b.zip';commit='a'*40
            assets.build(src,a,commit);assets.build(src,b,commit)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            with self.assertRaises(ValueError): assets.verify(a,'b'*40)
            with zipfile.ZipFile(a,'a') as z:z.writestr('extra.txt',b'bad')
            with self.assertRaises(ValueError): assets.verify(a,commit)
            with self.assertRaises(FileExistsError): assets.build(src,b,commit)
    def test_unexpected_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);src=root/'assets';src.mkdir()
            (src/'private.pem').write_bytes(b'fixture')
            with self.assertRaises(ValueError):assets.build(src,root/'a.zip','a'*40)

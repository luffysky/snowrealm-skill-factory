import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.job_store import JobStore

class JobStoreTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a'); store.apply('a','start',expected_revision=0)
            self.assertEqual(JobStore(d).read('a')['revision'],1)
    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a')
            with self.assertRaises(FileExistsError): store.create('a')
    def test_lock(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a')
            with store.locked(store.directory('a')):
                with self.assertRaises(ValueError): store.apply('a','start',expected_revision=0)
            self.assertEqual(store.read('a')['revision'],0)
    def test_stale(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a'); store.apply('a','start',expected_revision=0)
            with self.assertRaises(ValueError): store.apply('a','pause',expected_revision=0)
            self.assertEqual(store.read('a')['status'],'RUNNING')
    def test_escape(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d)
            for name in ('../a','/a','a/b','a\\b',''):
                with self.assertRaises(ValueError): store.create(name)
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a'); store.create('b'); store.apply('a','start',expected_revision=0)
            self.assertEqual(store.read('b')['status'],'QUEUED')

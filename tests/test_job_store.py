import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.job_store import JobStore

class JobStoreTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a'); store._apply('a','start',expected_revision=0)
            self.assertEqual(JobStore(d).read('a')['revision'],1)
    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a')
            with self.assertRaises(FileExistsError): store.create('a')
    def test_lock(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a')
            with store.locked(store.directory('a')):
                with self.assertRaises(ValueError): store._apply('a','start',expected_revision=0)
            self.assertEqual(store.read('a')['revision'],0)
    def test_stale(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a'); store._apply('a','start',expected_revision=0)
            with self.assertRaises(ValueError): store.apply('a','pause',expected_revision=0)
            self.assertEqual(store.read('a')['status'],'RUNNING')
    def test_escape(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d)
            for name in ('../a','/a','a/b','a\\b',''):
                with self.assertRaises(ValueError): store.create(name)
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); store.create('a'); store.create('b'); store._apply('a','start',expected_revision=0)
            self.assertEqual(store.read('b')['status'],'QUEUED')

    def test_outside_directory_and_wrong_job_state(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d);store.create('a');store.create('b')
            with self.assertRaises(ValueError):
                with store.locked(Path(d)): pass
            with self.assertRaises(ValueError):store._write(store.directory('b'),store.read('a'))
            self.assertEqual(store.read('b')['job_id'],'b')

    def test_separate_process_lock(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d);store.create('a');store.create('b')
            code='from snowrealm_factory.job_store import JobStore;import sys;JobStore(sys.argv[1])._apply(sys.argv[2],"start",expected_revision=0)'
            with store.locked(store.directory('a')):
                bad=subprocess.run([sys.executable,'-c',code,d,'a'],capture_output=True,timeout=10)
                good=subprocess.run([sys.executable,'-c',code,d,'b'],capture_output=True,timeout=10)
                self.assertNotEqual(bad.returncode,0);self.assertIn(b'job busy',bad.stderr);self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(store.read('a')['status'],'QUEUED');self.assertEqual(store.read('b')['status'],'RUNNING')

    def test_replacement_lock_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d);store.create('a');folder=store.directory('a');lock=folder/'.state.lock'
            with store.locked(folder):
                lock.rename(folder/'old.lock');lock.write_text('replacement')
            self.assertEqual(lock.read_text(),'replacement')

    def test_symlink_job_directory(self):
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d);outside=Path(d)/'outside';outside.mkdir()
            link=store.root/'linked'
            try:link.symlink_to(outside,target_is_directory=True)
            except (OSError,NotImplementedError):self.skipTest('symlinks unavailable')
            with self.assertRaises(ValueError):
                with store.locked(link):pass
            self.assertEqual(list(outside.iterdir()),[])

    def test_atomic_state_failure_preserves_previous(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d);store.create('a');before=store.read('a')
            with patch('snowrealm_factory.job_store.os.replace',side_effect=OSError('fixture failure')):
                with self.assertRaises(OSError):store._apply('a','start',expected_revision=0)
            self.assertEqual(store.read('a'),before)
            self.assertEqual([p.name for p in store.directory('a').iterdir()],['lifecycle.json'])

    def test_new_job_atomic_publish_and_abort(self):
        from snowrealm_factory.intake_service import IntakeService
        from snowrealm_factory.navigation import inventory
        with tempfile.TemporaryDirectory() as d:
            service=IntakeService(d);store=service.store
            with store.new_job('a') as (stage,state):
                self.assertFalse(store.directory('a').exists())
                self.assertEqual(inventory(service),{'jobs':[],'invalid_jobs':[]})
                with self.assertRaises(ValueError):JobStore(d).create('a')
                (stage/'extra.txt').write_text('complete')
            self.assertEqual(store.read('a'),state)
            self.assertEqual((store.directory('a')/'extra.txt').read_text(),'complete')
            with self.assertRaises(RuntimeError):
                with store.new_job('b') as (stage,state):
                    (stage/'extra.txt').write_text('partial');raise RuntimeError('abort')
            self.assertFalse(store.directory('b').exists())
            self.assertEqual([p.name for p in store.root.iterdir()],['a'])

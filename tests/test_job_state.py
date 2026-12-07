import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.job_state import transition

class JobStateTests(unittest.TestCase):
    def test_lifecycle(self):
        s={'status':'QUEUED','revision':0}
        for action,status in [('start','RUNNING'),('pause','PAUSED'),('resume','RUNNING'),('block','BLOCKED'),('resume','RUNNING'),('review','REVIEW'),('revise','RUNNING'),('cancel','CANCELLED')]:
            s=transition(s,action,expected_revision=s['revision'],reason='test')
            self.assertEqual(s['status'],status)
        self.assertEqual(s['revision'],8)
    def test_stale(self):
        with self.assertRaises(ValueError): transition({'status':'RUNNING','revision':2},'pause',expected_revision=1)
    def test_cancel_terminal(self):
        with self.assertRaises(ValueError): transition({'status':'CANCELLED','revision':1},'resume',expected_revision=1)
    def test_reason(self):
        with self.assertRaises(ValueError): transition({'status':'RUNNING','revision':1},'block',expected_revision=1)
    def test_no_release_bypass(self):
        with self.assertRaises(ValueError): transition({'status':'REVIEW','revision':1},'release',expected_revision=1)

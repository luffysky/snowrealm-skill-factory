import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.tasks import validate, progress, evidence, invalidate, save, load

def task(n=1, **kw):
    return dict(id=f'S00-T{n:03}',title='task',acceptance='check output',depends_on=[],status='TODO') | kw

class Tasks(unittest.TestCase):
    def test_duplicate(self):
        with self.assertRaises(ValueError): validate([task(),task()])
    def test_cycle(self):
        with self.assertRaises(ValueError): validate([task(depends_on=['S00-T002']),task(2,depends_on=['S00-T001'])])
    def test_missing_dep(self):
        with self.assertRaises(ValueError): validate([task(depends_on=['S00-T002'])])
    def test_missing_evidence(self):
        with self.assertRaises(ValueError): validate([task(status='PASS')])
    def test_na_reason(self):
        with self.assertRaises(ValueError): validate([task(status='N/A')])
        self.assertEqual(progress([task(status='N/A',reason='not needed')])['total'],0)
    def test_persistence_and_invalidate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'report').write_text('pass'); e=evidence(p,'report','v1')
            ts=[task(status='PASS',evidence=e),task(2,status='PASS',evidence=e,depends_on=['S00-T001'])]
            save(p/'tasks.json',ts); self.assertEqual(load(p/'tasks.json'),ts); self.assertEqual(progress(ts)['done'],2)
            (p/'report').write_text('changed'); self.assertEqual([t['status'] for t in invalidate(ts,p,'v1')],['REVIEW','REVIEW'])
    def test_escape(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): evidence(d,'../outside','v1')
    def test_unfinished_dependency(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'report').write_text('pass'); e=evidence(p,'report','v1')
            with self.assertRaises(ValueError): validate([task(),task(2,status='PASS',evidence=e,depends_on=['S00-T001'])])
    def test_markdown(self):
        from snowrealm_factory.tasks import markdown
        self.assertIn('- [ ] S00-T001 task (TODO)',markdown([task()]))
    def test_version_change(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'report').write_text('pass'); e=evidence(p,'report','v1')
            self.assertEqual(invalidate([task(status='PASS',evidence=e)],p,'v2')[0]['status'],'REVIEW')

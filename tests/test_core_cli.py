import contextlib,io,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.core_cli import main
class CoreCLI(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def call(self,*args,**kw):
        out=io.StringIO()
        with contextlib.redirect_stdout(out): rc=main(['--workspace',str(self.root),*args],**kw)
        return rc,json.loads(out.getvalue())
    def test_lifecycle(self):
        self.assertEqual(self.call('init','a')[0],0)
        self.assertEqual(self.call('status','a')[1]['result']['status'],'QUEUED')
        self.assertEqual(self.call('cancel','a','--revision','0','--reason','stop')[0],0)
        self.assertEqual(self.call('status','a')[1]['result']['status'],'CANCELLED')
    def test_doctor(self): self.assertFalse(self.call('doctor')[1]['preferences']['github_opt_in'])

    def test_native_turn_no_idea_and_expert_market_shortcut(self):
        rc, beginner = self.call('native-turn', '--language', 'zh-TW', '--message', '我想做 Skill，但我不知道做什麼好')
        self.assertEqual(rc, 0)
        self.assertEqual(beginner['step'], 'DISCOVERY_INTERVIEW')
        self.assertEqual(beginner['discovery_interview']['first_question'], 'GOAL')
        self.assertFalse(beginner['discovery_interview']['research_allowed'])
        self.assertFalse(beginner['auto_execute'])

        rc, expert = self.call(
            'native-turn', '--language', 'zh-TW',
            '--message', '只研究小說創作類 Skill 的全球市場，不要做商品開發；請直接開始市場研究。',
        )
        self.assertEqual(rc, 0)
        self.assertEqual(expert['route']['module'], 'market-research')
        self.assertEqual(expert['step'], 'REVIEW_MODULE_SCOPE')
        self.assertFalse(expert['discovery_interview']['required'])
        self.assertTrue(expert['discovery_interview']['research_allowed'])
        self.assertFalse(expert['route']['production_authorized'])
        self.assertFalse(expert['auto_execute'])
    def test_intake_and_review(self):
        self.call('init','a');(self.root/'idea.md').write_text('Plan')
        self.assertEqual(self.call('intake','a',str(self.root),'idea.md')[0],0)
        data={'items':[dict(id='R001',kind='requirement',text='Plan',sources=[dict(source_id='D001',start_line=1,end_line=1)])],'tasks':[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')]}
        f=self.root/'review.json';f.write_text(json.dumps(data))
        rc,r=self.call('review','a',str(f),'--revision','0');self.assertEqual(rc,0)
        scope=r['scope_sha256']
        self.assertEqual(self.call('approve','a','--revision','1','--scope',scope,confirm=lambda _:False)[0],1)
        self.assertEqual(self.call('approve','a','--revision','1','--scope',scope,confirm=lambda _:True)[0],0)
        started=self.call('start','a','--revision','0','--scope',scope)
        self.assertEqual(started[0],0);self.assertEqual(started[1]['result']['status'],'RUNNING')
    def test_missing(self): self.assertEqual(self.call('status','missing')[0],1)
    def test_entitlements(self): self.assertEqual(self.call('entitlements')[1]['edition'],'community')

    def test_submit_review(self):
        from snowrealm_factory.intake_service import IntakeService
        service=IntakeService(self.root);service.store.create('a');service.store._apply('a','start',expected_revision=0)
        rc,result=self.call('submit-review','a','--revision','1','--reason','review')
        self.assertEqual(rc,0);self.assertEqual(result['result']['status'],'REVIEW')

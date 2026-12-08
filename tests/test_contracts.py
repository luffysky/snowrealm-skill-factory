import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.contracts import SCHEMAS, validate_record
from jsonschema import Draft202012Validator

class ContractTests(unittest.TestCase):
    def test_meta(self):
        for schema in SCHEMAS.values(): Draft202012Validator.check_schema(schema)
    def test_state(self):
        s=dict(schema_version=1,job_id='a',revision=0,status='QUEUED')
        self.assertEqual(validate_record('state',s),s)
        with self.assertRaises(ValueError): validate_record('state',dict(s,revision=True))
    def test_task(self):
        t=dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')
        validate_record('task',t)
        with self.assertRaises(ValueError): validate_record('task',dict(t,status='PASS'))
        with self.assertRaises(ValueError): validate_record('task',dict(t,status='N/A'))
    def test_request(self):
        r=dict(version=1,request_id='r',job_id='a',operation='job.status')
        validate_record('request',r)
        with self.assertRaises(ValueError): validate_record('request',dict(r,approved=True))
        with self.assertRaises(ValueError): validate_record('request',dict(r,operation='job.start'))
    def test_capabilities(self):
        validate_record('capabilities',{'network':'UNKNOWN'})
        with self.assertRaises(ValueError): validate_record('capabilities',{'network':True})
    def test_product(self):
        p=dict(schema_version=1,slug='test-skill',title='Test',goal='Test goal',languages=['en'],allow_paid_api=False)
        validate_record('product',p)
        with self.assertRaises(ValueError): validate_record('product',dict(p,allow_paid_api='false'))
    def test_response(self):
        r=dict(version=1,request_id='r',operation='job.status',ok=True,result=dict(job_id='a',revision=0,status='QUEUED'),error=None)
        validate_record('response',r)
        with self.assertRaises(ValueError): validate_record('response',dict(r,result=None))
        with self.assertRaises(ValueError): validate_record('response',dict(r,error={'code':'FORBIDDEN'}))
    def test_planning_response_no_production(self):
        r=dict(version=1,request_id='r',operation='planning.status',ok=True,result=dict(revision=0,scope_sha256='a'*64,scope_approved=True,production_authorized=True),error=None)
        with self.assertRaises(ValueError): validate_record('response',r)
    def test_error_response(self):
        r=dict(version=1,request_id=None,operation=None,ok=False,result=None,error={'code':'FORBIDDEN'})
        validate_record('response',r)
        with self.assertRaises(ValueError): validate_record('response',dict(r,result={}))
    def test_persisted_state_rejects_invalid(self):
        import tempfile, json
        from snowrealm_factory.job_store import JobStore
        with tempfile.TemporaryDirectory() as d:
            store=JobStore(d); state=store.create('a'); state['revision']=True
            (store.directory('a')/'lifecycle.json').write_text(json.dumps(state))
            with self.assertRaises(ValueError): store.read('a')
    def test_ledger_rejects_invalid_types(self):
        from snowrealm_factory.tasks import validate
        with self.assertRaises(ValueError): validate([{'id':1}])
    def test_ledger_rejects_extra_fields(self):
        from snowrealm_factory.tasks import validate
        t=dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO',approved=True)
        with self.assertRaises(ValueError): validate([t])

    def test_product_locale_catalog(self):
        from snowrealm_factory.locales import LANGUAGES
        p=dict(schema_version=1,slug='test-skill',title='Test',goal='Test goal',languages=list(LANGUAGES),allow_paid_api=False)
        validate_record('product',p)
        with self.assertRaises(ValueError): validate_record('product',dict(p,languages=['unknown']))

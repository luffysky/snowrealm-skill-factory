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

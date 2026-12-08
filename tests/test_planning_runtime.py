"""Cross-runtime contract fixtures; Node is optional for ordinary users."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from snowrealm_factory.browser_intake import read_plan

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / 'interfaces/browser/planning-runtime.js'
HTML = ROOT / 'interfaces/browser/SnowRealm-Factory.html'

class PlanningRuntimeTests(unittest.TestCase):
    def test_embedded_runtime_matches_source(self):
        self.assertIn('<script>\n'+JS.read_text(encoding='utf-8')+'</script>', HTML.read_text(encoding='utf-8'))

    @unittest.skipUnless(shutil.which('node'), 'Node unavailable; cross-runtime test not run')
    def test_contract_parity(self):
        base = dict(protocol='SRF-PLANNING/1',mode='DISCOVER',idea='',goal='sell',language='en',allow_paid_api=False,github_opt_in=False,documents=[],production_authorized=False,status='REVIEW_REQUIRED')
        def payload(**kw): return json.dumps(base|kw,ensure_ascii=True)
        def ref(*docs): return payload(mode='REFERENCE_INTAKE',documents=[dict(name=n,content=c) for n,c in docs])
        fixtures = [
            ('discover',payload(),True),('create',payload(mode='CREATE',idea='Idea'),True),
            ('reference',ref(('需求.md','內容')),True),('astral',payload(mode='CREATE',idea='🧪'*20000),True),
            ('unicode whitespace',payload(idea='\u0085'),True),('embedded punctuation',ref(('a.md','{"a": "a:b"}')),True),
            ('escaped duplicate',payload()[:-1]+',"\\u0069dea":"new"}',False),
            ('nested duplicate',ref(('a.md','x')).replace('"name": "a.md"','"name": "a.md", "name": "b.md"'),False),
            ('duplicate name',ref(('Straße.md','a'),('STRASSE.md','b')),False),
            ('invalid filename',ref(('../a.md','x')),False),('blank',ref(('a.md','\u0085')),False),
            ('invalid surrogate',payload(mode='CREATE',idea='\ud800'),False),('invalid doc surrogate',ref(('a.md','\udfff')),False),
            ('bad mode',payload(mode='CREATE'),False),('authority',payload(production_authorized=True),False),
            ('paid opt-in',payload(allow_paid_api=True),False),('extra field',payload(extra='x'),False),
            ('idea limit',payload(mode='CREATE',idea='x'*20001),False),('document limit',ref(('a.md','x'*1048577)),False),
            ('maximum document',ref(('a.md','x'*1048576)),True),('BOM','\ufeff'+payload(),False),
        ]
        command = "const r=require(process.argv[1]);const f=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(f.map(x=>{try{const p=r.parse(x);return [true,r.route(p).next]}catch(e){return [false,null]}})))"
        out=subprocess.run(['node','-e',command,str(JS)],input=json.dumps([x[1] for x in fixtures]),text=True,capture_output=True,check=True,timeout=25)
        results=json.loads(out.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'draft.json'
            for (name,raw,expected),js in zip(fixtures,results,strict=True):
                with self.subTest(name=name):
                    p.write_text(raw,encoding='utf-8')
                    try: data=read_plan(p); py=True
                    except ValueError: py=False
                    self.assertEqual(py,expected);self.assertEqual(js[0],expected)
                    if py:self.assertEqual(js[1],'OPPORTUNITY_LAB' if data['mode']=='DISCOVER' else 'REVIEW')

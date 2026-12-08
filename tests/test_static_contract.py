"""Structural rejection cases, never execute submitted scripts."""
import unittest
from snowrealm_factory.static_contract import metadata,checks
from snowrealm_factory.quality import inspect
import test_quality as fixture


class StaticContractTests(unittest.TestCase):
    def test_metadata_supported_subset(self):
        good=b'---\nname: demo-skill\ndescription: Use for demo\ncompatibility: Python 3.12\nmetadata:\n  author: Example\n  version: "1.0"\n---\nInstructions'
        self.assertEqual(metadata(good)['metadata']['version'],'1.0')
        for front in ('name: demo\nname: other\ndescription: Demo','name: BAD\ndescription: Demo',
                      'name: demo--other\ndescription: Demo','name: '+('a'*65)+'\ndescription: Demo',
                      'name: demo\ndescription: '+('a'*1025),'name: demo\ndescription: Demo\nallowed-tools: Bash',
                      'name: demo\ndescription: &alias demo','name: demo\ndescription: Workflow: demo','name: demo\ndescription: Demo\nunknown: thing',
                      'name: demo\ndescription: Demo\nmetadata:\n  a: one\n  a: two'):
            with self.subTest(front=front[:60]),self.assertRaises(ValueError):
                metadata(('---\n'+front+'\n---\nInstructions').encode())
        with self.assertRaises(ValueError):metadata(b'---\nname: demo\ndescription: Demo\n---\n')

    def test_python_compilation_dependency_and_json(self):
        payload={'SKILL.md':b'---\nname: demo\ndescription: Use for demo\n---\nInstructions',
                 'scripts/bad.py':b'return 1','scripts/import.py':b'import unlisted_dependency',
                 'references/dup.json':b'{"a":1,"a":2}',
                 'references/out.schema.json':b'{"$ref":"https://example.org/schema"}',
                 'README.md':b'[Missing](references/no.md)'}
        r={row['check']:row['status'] for row in checks({},payload)}
        self.assertEqual(r['skill_frontmatter'],'PASS')
        for name in ('python_compile:scripts/bad.py','dependency_declarations:scripts/import.py',
                     'strict_json:references/dup.json','schema:references/out.schema.json','local_references'):
            self.assertEqual(r[name],'FAIL',name)

    def test_quality_and_manifest_integrity(self):
        f=fixture.QualityTests('test_static');f.setUp();self.addCleanup(f.doCleanups)
        f.p['version']='0.2.0';f.p['files'][2]['content']='return 1'
        f.write()
        r=inspect(f.s,'a','0.2.0')
        self.assertEqual(r['static_status'],'FAIL')
        self.assertIn({'check':'python_compile:scripts/helper.py','status':'FAIL'},r['checks'])
        self.assertFalse(r['release_authorized'])
        path=f.job/'source/product-0.2.0/manifest.json'
        old=path.read_text(encoding='utf-8');path.write_text(old.replace('"schema_version": 1','"schema_version": 1, "schema_version": 1'),encoding='utf-8')
        with self.assertRaises(ValueError):inspect(f.s,'a','0.2.0')

"""Dated public-source engineering QA, not a fabricated market experiment.

Sources reviewed 2026-12-08 through web search/open in the development
conversation. This is a frozen report-input test, not live fetching in CI.
"""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from snowrealm_factory.discovery import report, ResearchLibrary, select_review
from test_discovery import fixture, claim, competitor, matrix

DATE='2026-12-08'

def public_dossier():
    d=fixture();record=d['research'];record['mode']='competitor'
    record['sources']=[
       {'id':'E001','url':'https://github.com/danjdewhurst/story-skills','observed_on':DATE,'metric':'qualitative',
        'observation':'Maintainer describes a free MIT-licensed Markdown fiction workflow with continuity checks and Codex/Claude Code plugins.'},
       {'id':'E002','url':'https://github.com/guantoubaozi/novel-writing','observed_on':DATE,'metric':'qualitative',
        'observation':'Repository describes a free author-controlled fiction workflow with structured canon, review, and visualizations; advanced batch automation is excluded.'},
       {'id':'E003','url':'https://sudowrite.com/blog/how-sudowrite-works/','observed_on':DATE,'metric':'qualitative',
        'observation':'Vendor describes a story-aware writing assistant, Story Bible and manuscript continuation.'},
       {'id':'E004','url':'https://feedback.sudowrite.com/en/help/articles/2690807-what-plans-are-available','observed_on':DATE,'metric':'price',
        'observation':'Vendor lists Hobby & Student at USD 19 per month when paid monthly, or USD 10 per month billed annually.'},
       {'id':'E005','url':'https://github.com/danjdewhurst/story-skills','observed_on':DATE,'metric':'qualitative',
        'observation':'Maintainer identifies continuity problems, such as unresolved setups and inconsistent character or object state, as a purpose of the tool.'}
    ]
    c=record['candidates'][0]
    c.update(name='Independent fiction continuity review concept (QA only)',audience='Authors with existing manuscripts',
       problem='Check continuity without changing author-approved text',alternatives=[
       {'name':'Story Skills','pricing':'free','source_id':'E001'},
       {'name':'Novel Writing','pricing':'free','source_id':'E002'},
       {'name':'Sudowrite','pricing':'paid','source_id':'E003'}],factors=dict.fromkeys(('demand','gap','feasibility','maintenance')))
    a=d['assessments'][0]
    a['claims']={
      'demand':claim('Actual buyer demand not established'),
      'pain':claim('Maintainers describe long-form continuity as a problem',['E005','E002']),
      'gap':claim('A small review-only portable workflow might be useful; compare actual free alternatives first',status='HYPOTHESIS'),
      'competition':claim('Free skills and a paid adjacent writing app already cover related workflows',['E001','E002','E003']),
      'saturation':claim('No representative market coverage or saturation measure'),
      'willingness':claim('Posted subscription price is not actual purchase or willingness evidence'),
      'audience':claim('Candidate audience is a hypothesis; no interview evidence',status='HYPOTHESIS'),
      'existing_product':claim('No existing user product was supplied'),
      'risks':claim('Strong free alternatives; verify differentiator, rights and user needs',status='HYPOTHESIS')}
    a['competitors']=[
      competitor('Story Skills','free','E001',None,0),
      competitor('Novel Writing','free','E002',None,0),
      competitor('Sudowrite','paid','E003','E004',1900)]
    for row,text in zip(a['competitors'],['Markdown project and continuity checker','Author-controlled review and state tracking','Story-aware writing and Story Bible']):
        row['features']=claim(text,[row['source_id']])
        row['difference']=claim('No measured comparison; proposed narrow review-only scope',status='HYPOTHESIS')
        row['limitations']=claim('Not independently function-tested')
    a['capabilities']=matrix()
    for row in a['capabilities']:
        row['requirement']='Evaluate required '+row['dimension']+' before any development'
        row['resolution']='UNKNOWN';row['plan']=None
    a['tools']=[{'name':'Free AI host','mandatory':True,'cost':'UNKNOWN','access':'UNKNOWN','source_ids':[],
                 'limitation':'No actual user account or plan tested'}]
    a['safety'].update(domain='GENERAL',qualification='UNKNOWN',review='UNKNOWN',jurisdiction='Target market not selected',
       responsibility='Human author retains review responsibility',restriction='No copyrighted text reuse without rights',
       alternative='Keep a research-only report; test on original short fiction before any development')
    a['economics']=None
    a['experiment_plan']={'method':'manual_demo','minimum_sample':5,'minimum_positive':3,'budget_minor':0,'currency':'USD'}
    a['experiment_observations']=None
    return d


class PublicResearchQA(unittest.TestCase):
    def test_actual_source_report_preserves_unknowns(self):
        d=public_dossier()
        with tempfile.TemporaryDirectory() as tmp, patch('snowrealm_factory.licensing.require'):
            result=report(d)
            row=result['candidates'][0]
            self.assertEqual(row['decision'],'BLOCKED')
            self.assertIsNone(row['score']);self.assertIsNone(row['economics'])
            self.assertEqual(row['experiment']['decision'],'NOT_RUN')
            self.assertIn('MISSING_WILLINGNESS',row['missing_evidence'])
            self.assertIn('MISSING_SATURATION',row['missing_evidence'])
            self.assertFalse(result['production_authorized'])
            self.assertEqual(result['assessments'][0]['competitors'][-1]['price']['minor'],1900)
            self.assertTrue(all(s['observed_on']==DATE for s in result['sources']))
            self.assertFalse(any(s['metric']=='sales' for s in result['sources']))
            lib=ResearchLibrary(tmp);saved=lib.save(d)
            self.assertEqual(lib.load(saved['dossier_sha256']),saved)
            self.assertEqual(list((Path(tmp)/'jobs').iterdir()),[])
            with self.assertRaises(PermissionError):select_review(d,'C001',expected_sha256=saved['dossier_sha256'],confirm=lambda _:True)

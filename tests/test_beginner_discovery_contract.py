import json
import unittest
from pathlib import Path

from snowrealm_factory.host_setup import first_run, negotiate
from snowrealm_factory.interaction import native_turn

ROOT = Path(__file__).resolve().parents[1]


class BeginnerDiscoveryContractTests(unittest.TestCase):
    def test_prompt_and_workflow_enforce_interview_gate(self):
        skill = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        first_run = (ROOT / 'docs/FIRST-RUN.md').read_text(encoding='utf-8')
        opportunity = (ROOT / 'docs/OPPORTUNITY-LAB.md').read_text(encoding='utf-8')
        for text in (skill, first_run, opportunity):
            with self.subTest(document=text[:40]):
                self.assertIn('interview', text.casefold())
                self.assertIn('research', text.casefold())
        self.assertIn('one adaptive question per turn', skill.casefold())
        self.assertIn('treat memory only as an unconfirmed lead', skill)
        self.assertIn('Do not treat an uploaded package, previous conversations, memory', opportunity)
        self.assertIn('do not generate a shortlist of product candidates', opportunity.casefold())
        self.assertIn('one main question per turn', opportunity)
        self.assertIn('也可以自由回答', opportunity)
        self.assertIn('never preselect choices', skill.casefold())
        self.assertIn('On every multiple-choice turn, show all options unselected', opportunity)
        self.assertIn('uncertainty is not consent to delegate', opportunity)
        self.assertIn('keep personal use and commercial sale as separate explicit choices', opportunity.casefold())
        self.assertIn('self-use branch', opportunity.casefold())
        self.assertIn('hypothesis pending confirmation', opportunity)
        self.assertIn('do not mark a paraphrase that adds meaning as confirmed', first_run.casefold())
        self.assertIn('do not route them into commercial-market research without a separate request', first_run.casefold())

    def test_no_idea_language_routes_to_interview_without_research(self):
        variants = (
            '我想做 Skill，但我不知道做什麼好',
            '我想做skill但我不知道做什么好',
            '我不知道做什麼好',
        )
        for prompt in variants:
            with self.subTest(prompt=prompt):
                result = native_turn(language='zh-TW', message=prompt)
                self.assertEqual(result['step'], 'DISCOVERY_INTERVIEW')
                self.assertTrue(result['discovery_interview']['required'])
                self.assertFalse(result['discovery_interview']['research_allowed'])
                self.assertEqual(result['discovery_interview']['stage'], 'GOAL_AND_CONSTRAINTS')
                self.assertEqual(result['discovery_interview']['first_question'],'GOAL')
                self.assertEqual(result['discovery_interview']['confirmed_conditions'],[])
                self.assertIn('goal',result['discovery_interview']['open_unknowns'])
                self.assertEqual(result['profile']['answers'],{})
                self.assertEqual(len(result['profile']['unanswered_fields']),6)
                self.assertIn('BACK', result['discovery_interview']['available_controls'])
                self.assertIn('DELEGATE_AI', result['discovery_interview']['available_controls'])
                self.assertEqual(result['operation_status'], 'NOT_RUN')
                self.assertFalse(result['auto_execute'])

    def test_explicit_expert_module_bypasses_interview(self):
        result = native_turn(language='zh-TW', module='market-research', interaction='expert')
        self.assertEqual(result['step'], 'REVIEW_MODULE_SCOPE')
        self.assertFalse(result['discovery_interview']['required'])
        self.assertTrue(result['discovery_interview']['research_allowed'])
        plan = first_run(negotiate(), requested_module='market-research')
        self.assertEqual(plan['step'], 'REVIEW_MODULE_SCOPE')
        self.assertFalse(plan['discovery_interview']['required'])
        direct = native_turn(language='zh-TW', message='只研究小說創作類 Skill 的全球市場，不做商品開發')
        self.assertEqual(direct['route']['module'], 'market-research')
        self.assertEqual(direct['step'], 'REVIEW_MODULE_SCOPE')
        self.assertFalse(direct['discovery_interview']['required'])

        expanded = native_turn(
            language='zh-TW',
            message='只研究小說創作類 Skill 的全球市場，不要做商品開發；請直接開始市場研究。',
        )
        self.assertEqual(expanded['route']['module'], 'market-research')
        self.assertEqual(expanded['step'], 'REVIEW_MODULE_SCOPE')
        self.assertFalse(expanded['discovery_interview']['required'])
        self.assertTrue(expanded['discovery_interview']['research_allowed'])
        self.assertFalse(expanded['route']['production_authorized'])

    def test_confirmed_answers_are_not_labeled_skipped_or_reasked(self):
        result = native_turn(language='zh-TW', message='我想做 Skill，但我不知道做什麼好',
                             profile={'skills': {'status': 'SELF_REPORTED', 'text': 'writing'},
                                      'interests': {'status': 'SKIPPED'}})
        self.assertEqual(result['profile']['answered_fields'], ['interests','skills'])
        self.assertNotIn('skills', result['profile']['unanswered_fields'])
        self.assertNotIn('interests', result['profile']['unanswered_fields'])
        self.assertEqual(result['profile']['answers']['skills']['text'], 'writing')
        self.assertEqual(result['discovery_interview']['confirmed_conditions'], ['interests','skills'])

    def test_memory_and_no_memory_regression_fixtures(self):
        cases = json.loads((ROOT / 'tests/fixtures/beginner-discovery-cases.json').read_text(encoding='utf-8'))
        self.assertEqual(cases['protocol'], 'SRF-BEGINNER-DISCOVERY/1')
        by_id = {case['id']: case for case in cases['cases']}
        self.assertEqual(by_id['no_memory']['prompt'], by_id['memory_present']['prompt'])
        self.assertIsNone(by_id['no_memory']['prior_context'])
        self.assertIsNotNone(by_id['memory_present']['prior_context'])
        self.assertEqual(by_id['memory_present']['expected']['memory_use'], 'UNCONFIRMED_UNTIL_USER_CONFIRMS')
        self.assertFalse(by_id['no_memory']['expected']['product_candidates_before_intake'])
        self.assertFalse(by_id['no_memory']['expected']['options_preselected'])
        self.assertFalse(by_id['memory_present']['expected']['product_candidates_before_intake'])
        self.assertFalse(by_id['expert_direct']['expected']['beginner_interview_required'])

    def test_personal_use_fixture_keeps_market_and_production_gates_closed(self):
        cases = json.loads((ROOT / 'tests/fixtures/beginner-discovery-cases.json').read_text(encoding='utf-8'))
        case = next(case for case in cases['cases'] if case['id'] == 'personal_use_beginner')
        expected = case['expected']
        self.assertEqual(expected['purpose'], 'PERSONAL_USE')
        self.assertTrue(expected['adaptive_interview'])
        self.assertTrue(expected['one_main_question_per_turn'])
        self.assertEqual(expected['confirmed_user'], 'SELF')
        self.assertFalse(expected['market_research_before_explicit_request'])
        self.assertFalse(expected['competitor_or_pricing_analysis'])
        self.assertFalse(expected['product_candidates_before_scope_approval'])
        self.assertFalse(expected['production_authorized'])


if __name__ == '__main__':
    unittest.main()

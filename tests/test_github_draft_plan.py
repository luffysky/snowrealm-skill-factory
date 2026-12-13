import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'packaging'))
import release_assets
import github_draft_plan

class GithubDraftPlanTests(unittest.TestCase):
    def test_only_draft_plan_and_exact_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);src=root/'assets';src.mkdir()
            (src/'candidate.tgz').write_bytes(b'synthetic')
            archive=root/'candidate.zip';commit='a'*40
            release_assets.build(src,archive,commit)
            result=github_draft_plan.plan(archive,commit,'example/project')
            self.assertFalse(result['published'])
            self.assertFalse(result['release_authorized'])
            self.assertTrue(result['owner_action_required'])
            self.assertIn('--draft',result['argv'])
            self.assertIn('--prerelease',result['argv'])
            self.assertEqual(result['argv'][result['argv'].index('--target')+1],commit)
            with self.assertRaises(ValueError):
                github_draft_plan.plan(archive,'b'*40,'example/project')
            with self.assertRaises(ValueError):
                github_draft_plan.plan(archive,commit,'--invalid')

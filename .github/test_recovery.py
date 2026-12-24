import unittest
from unittest.mock import patch

import recovery


class Recovery(unittest.TestCase):
    def setUp(self):
        self.run_data = dict(id=10, run_attempt=1, head_branch="main", head_sha="abc",
                             event="push", conclusion="failure", name="Build", html_url="url")
        self.job = dict(id=20, conclusion="cancelled", name="Build macos-aarch64",
                        steps=[], runner_name="")
        self.issue = dict(number=2, title="CI failure in Build",
                          user={"login": "github-actions[bot]"})
        self.jobs = [self.job, dict(conclusion="skipped"), dict(conclusion="success")]
        self.writes = []
        self.sha = "abc"
        self.message = "The job was not acquired by Runner of type hosted even after multiple attempts"

    def api(self, path, method="GET", **data):
        if method != "GET":
            self.writes.append((path, method, data))
        elif path == "actions/runs/10":
            return dict(status="completed", run_attempt=self.run_data["run_attempt"])
        elif path == "branches/main":
            return {"commit": {"sha": self.sha}}
        elif path.endswith("/annotations"):
            return [{"message": self.message}]
        elif path.startswith("issues?"):
            return [self.issue, dict(self.issue, number=3, user={"login": "person"}),
                    dict(self.issue, number=4, title="CI failure in Daily")]
        elif path.startswith("actions/runs/10/jobs"):
            return {"jobs": self.jobs}
        else:
            self.fail(path)

    def handle(self, **changes):
        self.run_data.update(changes)
        with patch.object(recovery, "api", self.api), patch.dict("os.environ", ISSUES="true"):
            recovery.handle(self.run_data)

    def test_capacity_retry(self):
        self.handle()
        self.assertEqual(self.writes, [("actions/jobs/20/rerun", "POST", {})])

    def test_exhausted(self):
        self.handle(run_attempt=2)
        self.assertEqual(self.writes[0][:2], ("issues/2", "PATCH"))
        self.assertIn("Retry limit", self.writes[0][2]["body"])

    def test_failed_test_blocks_retry(self):
        self.jobs.append(dict(conclusion="failure", name="Tests", runner_name="linux"))
        self.handle()
        self.assertEqual(self.writes[0][0], "issues/2")
        self.assertIn("Tests", self.writes[0][2]["body"])

    def test_manual_cancellation(self):
        self.handle(conclusion="cancelled")
        self.assertFalse(self.writes)

    def test_missing_evidence(self):
        self.message = "Cancelled"
        self.handle()
        self.assertEqual(self.writes[0][0], "issues/2")

    def test_stale(self):
        self.sha = "new"
        self.handle()
        self.handle(conclusion="success")
        self.assertFalse(self.writes)

    def test_close_only_matching_bot_issue(self):
        self.handle(conclusion="success")
        self.assertEqual(self.writes, [("issues/2", "PATCH",
                                        dict(state="closed", state_reason="completed"))])

    def test_pr_cannot_close_main_issue(self):
        self.handle(event="pull_request", conclusion="success")
        self.assertFalse(self.writes)

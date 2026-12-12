import contextlib
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "pr-reviewer-auto.yml"
SOURCE = WORKFLOW.read_text(encoding="utf-8").split("          python3 - <<'PY'\n", 1)[1]
SOURCE = "\n".join(line[10:] for line in SOURCE.split("\n          PY", 1)[0].splitlines())


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            "REPOSITORY": "teacher/festival",
            "PR_NUMBER": "1",
            "EVENT_HEAD": "head-sha",
            "EVENT_BASE": "base-sha",
            "CHECKOUT_OUTCOME": "success",
        }
        self.pr = {
            "state": "open",
            "head": {"sha": "head-sha", "repo": {"full_name": "teacher/festival"}},
            "base": {"sha": "base-sha", "ref": "main"},
            "changed_files": 1,
        }
        self.files = [{"filename": "index.html"}]
        self.diff = "diff --git a/index.html b/index.html\n+<p>안녕하세요</p>\n"
        self.review = "잘 작성하셨습니다.\n\nVERDICT: APPROVE"
        self.rules = []
        self.calls = []
        self.comments = []
        self.failed_command = None

    def run_workflow(self):
        def fake_run(args, **kwargs):
            self.calls.append(args)
            if self.failed_command and args[:len(self.failed_command)] == self.failed_command:
                return subprocess.CompletedProcess(args, 1, "", "error")
            if args[:3] == ["gh", "pr", "comment"]:
                self.comments.append(kwargs["input"])
                output = ""
            elif args[:3] == ["gh", "pr", "diff"]:
                output = self.diff
            elif args[:2] == ["gh", "api"]:
                path = args[-1]
                if "/rules/branches/" in path:
                    output = json.dumps([self.rules])
                elif "/files?" in path:
                    output = json.dumps([self.files])
                else:
                    output = json.dumps(self.pr)
            elif args[0] == "copilot":
                output = self.review
            else:
                output = ""
            return subprocess.CompletedProcess(args, 0, output, "")

        with patch.dict(os.environ, self.env), patch("os.path.isfile", return_value=True), \
                patch("subprocess.run", side_effect=fake_run), contextlib.redirect_stderr(io.StringIO()):
            try:
                exec(compile(SOURCE, str(WORKFLOW), "exec"), {})
            except SystemExit as exc:
                return exc.code
        return 0

    def merged(self):
        return any(call[:3] == ["gh", "pr", "merge"] for call in self.calls)

    def test_approved_review_merges_only_reviewed_head(self):
        self.assertEqual(self.run_workflow(), 0)
        self.assertTrue(self.comments[-1].endswith("VERDICT: APPROVE"))
        merge = next(call for call in self.calls if call[:3] == ["gh", "pr", "merge"])
        self.assertIn("--squash", merge)
        self.assertEqual(merge[merge.index("--match-head-commit") + 1], "head-sha")
        self.assertNotIn("--auto", merge)
        copilot = next(call for call in self.calls if call[0] == "copilot")
        self.assertIn("--available-tools=__no_tools__", copilot)
        self.assertIn(self.diff, copilot[copilot.index("-p") + 1])

    def test_empty_diff_is_not_reviewed_or_merged(self):
        self.diff = ""
        self.assertEqual(self.run_workflow(), 0)
        self.assertIn("비어 있어", self.comments[-1])
        self.assertFalse(any(call[0] == "copilot" for call in self.calls))
        self.assertFalse(self.merged())

    def test_sensitive_additions_are_not_sent_to_copilot(self):
        for value in ("010-1234-5678", "900101-1234567", "api_key = 'abcdefghijklmnop'", "API_KEY=abcdefghijklmnop"):
            with self.subTest(value=value):
                self.setUp()
                self.diff = f"+{value}\n"
                self.assertEqual(self.run_workflow(), 0)
                self.assertNotIn(value, self.comments[-1])
                self.assertFalse(any(call[0] == "copilot" for call in self.calls))
                self.assertFalse(self.merged())

    def test_large_diff_and_multibyte_limit_are_blocked(self):
        for diff in ("+a" * 30001, "+" + "한" * 40000):
            with self.subTest(length=len(diff)):
                self.setUp()
                self.diff = diff
                self.assertEqual(self.run_workflow(), 0)
                self.assertIn("일부만 검토함", self.comments[-1])
                self.assertTrue(self.comments[-1].endswith("VERDICT: BLOCK"))
                self.assertFalse(self.merged())

    def test_github_change_or_rename_is_blocked(self):
        for file in (
            {"filename": ".github/workflows/test.yml"},
            {"filename": "moved.yml", "previous_filename": ".github/workflows/test.yml"},
        ):
            with self.subTest(file=file):
                self.setUp()
                self.files = [file]
                self.assertEqual(self.run_workflow(), 0)
                self.assertIn(".github", self.comments[-1])
                self.assertFalse(self.merged())

    def test_missing_or_block_verdict_does_not_merge(self):
        for review in ("좋은 변경입니다.", "좋은 변경입니다.\nVERDICT: BLOCK"):
            with self.subTest(review=review):
                self.setUp()
                self.review = review
                self.assertEqual(self.run_workflow(), 0)
                self.assertFalse(self.merged())

    def test_changed_head_or_incomplete_file_list_blocks(self):
        self.pr["head"]["sha"] = "new-head"
        self.assertEqual(self.run_workflow(), 1)
        self.assertFalse(self.merged())
        self.assertTrue(self.comments[-1].endswith("VERDICT: BLOCK"))

        self.setUp()
        self.pr = copy.deepcopy(self.pr)
        self.pr["changed_files"] = 2
        self.assertEqual(self.run_workflow(), 1)
        self.assertFalse(self.merged())

    def test_merge_queue_and_cli_failure_are_reported(self):
        self.rules = [{"type": "merge_queue"}]
        self.assertEqual(self.run_workflow(), 1)
        self.assertIn("머지 대기열", self.comments[-1])
        self.assertFalse(self.merged())

        self.setUp()
        self.failed_command = ["copilot"]
        self.assertEqual(self.run_workflow(), 1)
        self.assertIn("Copilot 리뷰를 실행하지 못했습니다", self.comments[-1])
        self.assertFalse(self.merged())


if __name__ == "__main__":
    unittest.main()

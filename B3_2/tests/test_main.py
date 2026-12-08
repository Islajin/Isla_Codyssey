import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import main


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


class RepositoryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        (self.root / "sample.py").write_text("print('old')\n")
        git(self.root, "add", "sample.py")
        git(self.root, "commit", "-qm", "initial")

    def test_collects_staged_and_unstaged_diff(self):
        (self.root / "sample.py").write_text("print('new')\n")
        git(self.root, "add", "sample.py")
        (self.root / "sample.py").write_text("print('newer')\n")
        changes = main.collect_changes(self.root)
        self.assertEqual(changes.file_count, 1)
        self.assertIn("print('new')", changes.diff)
        self.assertIn("print('newer')", changes.diff)

    def test_clean_repository_exits_before_api_call(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.dict(os.environ, {}, clear=True), patch.object(main, "call_ai") as api:
            result = main.run(["commit"], cwd=self.root)
        self.assertEqual(result, 0)
        self.assertIn("변경 사항이 없습니다", output.getvalue())
        self.assertEqual(output.getvalue().count("AI API 요청 횟수: 0"), 1)
        api.assert_not_called()

    def test_missing_key_explains_setting(self):
        (self.root / "sample.py").write_text("print('new')\n")
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.dict(os.environ, {}, clear=True):
            result = main.run(["commit"], cwd=self.root)
        self.assertEqual(result, 1)
        self.assertIn("OPENROUTER_API_KEY", output.getvalue())
        self.assertIn("AI API 요청 횟수: 0", output.getvalue())

    def test_commit_and_pr_have_separate_headers_and_one_request(self):
        (self.root / "sample.py").write_text("print('new')\n")
        for command in ("commit", "pr"):
            output = io.StringIO()
            answer = {"title": "fix: 출력 변경", "body": "- sample.py 출력 수정"} if command == "commit" else {
                "title": "fix: 출력 변경", "why": ["출력 수정 필요"], "what": ["sample.py 수정"], "how_to_test": ["python sample.py 실행"]}
            with contextlib.redirect_stdout(output), patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}), patch.object(main, "call_ai", return_value=answer) as api:
                result = main.run([command, "--temperature", "0.3", "--max-tokens", "300"], cwd=self.root)
            self.assertEqual(result, 0)
            self.assertEqual(api.call_count, 1)
            self.assertEqual(api.call_args.args[1], "test-key")
            self.assertEqual(api.call_args.args[2], "openrouter/free")
            self.assertIn("AI API 요청 횟수: 1", output.getvalue())
            if command == "pr":
                self.assertIn("## Why\n- ", output.getvalue())
                self.assertIn("## What\n- ", output.getvalue())
                self.assertIn("## How to Test\n- ", output.getvalue())
            else:
                self.assertIn("--- Commit Message ---", output.getvalue())

    def test_change_summary_is_printed_from_ai_response(self):
        (self.root / "sample.py").write_text("print('new')\n")
        output = io.StringIO()
        answer = {"summary": "sample.py의 출력 문자열 변경", "title": "fix: 출력 변경", "body": ""}
        with contextlib.redirect_stdout(output), patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}), patch.object(main, "call_ai", return_value=answer):
            result = main.run(["commit"], cwd=self.root)
        self.assertEqual(result, 0)
        self.assertIn("--- Change Summary ---\nsample.py의 출력 문자열 변경", output.getvalue())

    def test_prompt_versions_keep_same_context_with_stronger_default_rules(self):
        changes = main.Changes(" M sample.py", "diff --git a/sample.py b/sample.py\n+print('new')", 1)
        baseline = main.build_prompt("pr", changes, safe_mode=False, reason="출력 변경", requirements="테스트 방법 포함", prompt_version="baseline")
        optimized = main.build_prompt("pr", changes, safe_mode=False, reason="출력 변경", requirements="테스트 방법 포함", prompt_version="optimized")
        for prompt in (baseline, optimized):
            self.assertIn("sample.py", prompt)
            self.assertIn("출력 변경", prompt)
            self.assertIn("테스트 방법 포함", prompt)
            self.assertIn("how_to_test", prompt)
        self.assertIn("실행하지 않은 테스트", optimized)
        self.assertIn("테스트 명령을 추측하지 마세요", optimized)
        self.assertIn("diff", optimized)
        self.assertNotIn("실행하지 않은 테스트", baseline)


class FormattingTest(unittest.TestCase):
    def test_titles_are_bounded_and_pr_bullets_are_supplied(self):
        answer = {"title": "가" * 90, "why": [], "what": ["수정"], "how_to_test": []}
        title, body = main.format_result("pr", answer)
        self.assertEqual(len(title), 80)
        self.assertIn("## Why\n- 확인 후 보완 필요", body)
        self.assertIn("## How to Test\n- 확인 후 보완 필요", body)
        title, _ = main.format_result("commit", {"title": "가" * 90, "body": ""})
        self.assertEqual(len(title), 72)

    def test_safe_mode_masks_and_limits_diff(self):
        raw = "diff --git a/x b/x\n" + "\n".join("+user@example.com sk-abcdefghijklmnopqrstuvwxyz" for _ in range(250))
        safe = main.safe_diff(raw)
        self.assertNotIn("user@example.com", safe)
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", safe)
        self.assertLessEqual(len(safe.splitlines()), 201)
        self.assertIn("[일부 생략]", safe)


class ApiTest(unittest.TestCase):
    def test_malformed_http_json_is_reported(self):
        with patch.object(main.request, "urlopen", return_value=io.BytesIO(b"not json")):
            with self.assertRaises(main.GenerationError) as caught:
                main.call_ai("prompt", "test-key", "openrouter/free", 0.2, 300)
        self.assertIn("응답", str(caught.exception))

    def test_auth_error_does_not_echo_key_fragment(self):
        response = io.BytesIO(b'{"error":{"message":"Invalid API key: d312...66e5"}}')
        failure = HTTPError("https://openrouter.ai/api/v1/chat/completions", 401, "Unauthorized", {}, response)
        with patch.object(main.request, "urlopen", side_effect=failure):
            with self.assertRaises(main.GenerationError) as caught:
                main.call_ai("prompt", "d312full66e5", "openrouter/free", 0.2, 300)
        self.assertIn("인증", str(caught.exception))
        self.assertNotIn("d312", str(caught.exception))

    def test_upstream_free_model_limit_explains_alternative(self):
        response = io.BytesIO(json.dumps({"error": {
            "message": "Provider returned error",
            "metadata": {"limit_source": "upstream_provider_shared_pool"},
        }}).encode())
        failure = HTTPError("https://openrouter.ai/api/v1/chat/completions", 429, "Too Many Requests", {}, response)
        with patch.object(main.request, "urlopen", side_effect=failure):
            with self.assertRaises(main.GenerationError) as caught:
                main.call_ai("prompt", "test-key", "openrouter/free", 0.2, 300)
        self.assertIn("일시적인 요청 제한", str(caught.exception))
        self.assertIn("다른 무료 모델", str(caught.exception))

    def test_rest_request_contains_parameters_and_parses_answer(self):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                seen["path"] = self.path
                seen["authorization"] = self.headers.get("Authorization")
                seen["payload"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                content = json.dumps({"title": "fix: test", "body": "- changed"})
                response = json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": content}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(response)))
                self.end_headers()
                self.wfile.write(response)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        result = main.call_ai("prompt", "test-key", "openrouter/free", 0.2, 300, url=f"http://127.0.0.1:{server.server_port}/v1/chat/completions")
        self.assertEqual(result["title"], "fix: test")
        self.assertEqual(seen["path"], "/v1/chat/completions")
        self.assertEqual(seen["authorization"], "Bearer test-key")
        self.assertEqual(seen["payload"]["model"], "openrouter/free")
        self.assertEqual(seen["payload"]["temperature"], 0.2)
        self.assertEqual(seen["payload"]["max_completion_tokens"], 300)
        self.assertEqual(seen["payload"]["reasoning"], {"enabled": False})


if __name__ == "__main__":
    unittest.main()

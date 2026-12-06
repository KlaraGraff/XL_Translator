from __future__ import annotations

import unittest

from core.task_runner import user_facing_reason
from core.user_facing_errors import (
    QUOTA_EXHAUSTED_SENTENCE,
    humanize_error,
    is_quota_problem,
    strip_error_noise,
)


class HumanizeErrorTests(unittest.TestCase):
    """Every case here is a message a real run put in front of a user."""

    def test_applescript_removed_verb_reads_as_unsupported_automation(self) -> None:
        raw = "407:413: syntax error: Expected end of line but found identifier. (-2741)"
        self.assertEqual(humanize_error(raw), "本机 Office 不支持这项自动化操作。")

    def test_office_automation_sentences_promise_no_fallback(self) -> None:
        # 只有真的会接手的调用方才能说「已改用内置方式处理」——.xls 转换不会接手，
        # 共用句子替它承诺就是说谎。
        for raw in (
            "407:413: syntax error (-2741)",
            "execution error: Microsoft Word got an error: Application isn’t running. (-600)",
            "Application can’t be found. (-10814)",
            "execution error: Not authorized to send Apple events. (-1743)",
        ):
            with self.subTest(raw=raw):
                self.assertNotIn("已改用内置方式", humanize_error(raw))

    def test_automation_permission_denied_points_at_system_settings(self) -> None:
        raw = "execution error: Not authorized to send Apple events to Microsoft Word. (-1743)"
        self.assertIn("系统设置", humanize_error(raw))

    def test_excel_launch_services_failure_points_at_installation(self) -> None:
        raw = "open failed: kLSNoExecutableErr (-10827)"
        sentence = humanize_error(raw)
        self.assertIn("macOS 找不到可启动的 Microsoft Excel", sentence)
        self.assertIn("修复或重新安装 Office", sentence)

    def test_apple_event_permission_denial_is_not_read_as_a_busy_file(self) -> None:
        # 这句里同时有 permission denied 和 Apple events，绝不能落到「关闭占用它的
        # 程序后重试」——那条路走不通，人会白折腾。
        raw = "osascript: permission denied while sending Apple events to Microsoft Word"
        sentence = humanize_error(raw)
        self.assertIn("系统设置", sentence)
        self.assertNotIn("占用", sentence)

    def test_apple_event_timeout_is_office_not_the_model(self) -> None:
        raw = "execution error: Microsoft PowerPoint got an error: AppleEvent timed out. (-1712)"
        sentence = humanize_error(raw)
        self.assertTrue(sentence.startswith("本机 Office 长时间没有响应"), sentence)
        self.assertNotIn("模型", sentence)

    def test_dns_failure_reads_as_no_network(self) -> None:
        raw = "[Errno 8] nodename nor servname provided, or not known"
        self.assertTrue(humanize_error(raw).startswith("无法连接网络"))

    def test_corrupt_docx_reads_as_broken_file(self) -> None:
        raw = "Package not found at '/tmp/fixtures/broken.docx'"
        self.assertEqual(humanize_error(raw), "无法打开此文件，可能已损坏，或扩展名与实际格式不符。")

    def test_openpyxl_zip_complaint_reads_as_broken_file(self) -> None:
        self.assertEqual(
            humanize_error("File is not a zip file"),
            "无法打开此文件，可能已损坏，或扩展名与实际格式不符。",
        )

    def test_service_unavailable_drops_status_line_and_mdn_link(self) -> None:
        raw = (
            "Server error '503 Service Unavailable' for url 'https://api.example.com/v1/images/edits'\n"
            "For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/503"
        )
        sentence = humanize_error(raw)
        self.assertEqual(sentence, "接口所在的服务暂时不可用，请稍后重试，或在设置里换一条连接。")
        self.assertNotIn("developer.mozilla.org", sentence)

    def test_unknown_message_survives_untouched(self) -> None:
        """An unrecognized failure keeps its text: a vague sentence would erase the only clue."""
        self.assertEqual(humanize_error("段落 18 的译文长度异常"), "段落 18 的译文长度异常")

    def test_unknown_message_uses_fallback_when_caller_supplies_one(self) -> None:
        self.assertEqual(humanize_error("weird internal state 0x1", "转换失败。"), "转换失败。")

    def test_empty_value_returns_fallback(self) -> None:
        self.assertEqual(humanize_error(None, "转换失败。"), "转换失败。")
        self.assertEqual(humanize_error(""), "")

    def test_exception_instances_are_accepted(self) -> None:
        self.assertTrue(humanize_error(FileNotFoundError("No such file or directory: 'a.docx'")).startswith("文件不存在"))

    def test_status_code_rules_do_not_fire_on_ordinary_numbers(self) -> None:
        """`\\b503\\b` must not match a paragraph count or a byte size."""
        self.assertEqual(humanize_error("已处理 1503 段"), "已处理 1503 段")
        self.assertEqual(humanize_error("写出 5030 字节"), "写出 5030 字节")

    def test_strip_error_noise_collapses_whitespace(self) -> None:
        self.assertEqual(strip_error_noise("  a\n  b \t c "), "a b c")


class QuotaBeforeKeyAndPermissionTests(unittest.TestCase):
    """new-api 这类中转站额度用完时回 401/403，不能被说成密钥错或没权限。"""

    TOKEN_EXHAUSTED_401 = (
        'HTTP 401: {"error":{"message":"该令牌额度已用尽 TokenStatusExhausted[sk-abc***xyz]",'
        '"type":"new_api_error"}}'
    )
    USER_QUOTA_403 = (
        'HTTP 403: {"error":{"message":"user quota is not enough","type":"new_api_error",'
        '"code":"insufficient_user_quota"}}'
    )
    SDK_401 = (
        "Error code: 401 - {'error': {'message': '该令牌额度已用尽 TokenStatusExhausted[sk-abc***xyz]', "
        "'type': 'new_api_error'}}"
    )
    SDK_403 = (
        "Error code: 403 - {'error': {'message': 'user quota is not enough', "
        "'type': 'new_api_error', 'code': 'insufficient_user_quota'}}"
    )

    def test_relay_quota_messages_get_the_quota_sentence(self) -> None:
        for raw in (self.TOKEN_EXHAUSTED_401, self.USER_QUOTA_403, self.SDK_401, self.SDK_403):
            with self.subTest(raw=raw):
                self.assertEqual(humanize_error(raw), QUOTA_EXHAUSTED_SENTENCE)
                self.assertTrue(is_quota_problem(raw))

    def test_plain_401_and_403_keep_their_own_sentences(self) -> None:
        self.assertIn("密钥", humanize_error("HTTP 401: invalid api key"))
        self.assertIn("访问权限", humanize_error("Error code: 403 - {'error': {'message': 'forbidden'}}"))
        self.assertFalse(is_quota_problem("HTTP 401: invalid api key"))

    def test_openai_insufficient_quota_on_429_is_quota_not_rate(self) -> None:
        raw = (
            "Error code: 429 - {'error': {'message': 'You exceeded your current quota, please check your "
            "plan and billing details.', 'type': 'insufficient_quota'}}"
        )
        self.assertEqual(humanize_error(raw), QUOTA_EXHAUSTED_SENTENCE)

    def test_per_minute_quota_is_still_a_rate_limit(self) -> None:
        raw = "HTTP 429: Quota exceeded for metric: generate_content_requests, limit: 15 per minute"
        self.assertIn("过于频繁", humanize_error(raw))
        self.assertFalse(is_quota_problem(raw))

    def test_load_balance_wording_is_not_a_quota_problem(self) -> None:
        raw = "HTTP 503: load balance failed, no available upstream"
        self.assertNotEqual(humanize_error(raw), QUOTA_EXHAUSTED_SENTENCE)
        self.assertFalse(is_quota_problem(raw))


class QuotaInResponseBodyTests(unittest.TestCase):
    """httpx 的异常文字只有「Client error '401 Unauthorized'」，原因在响应正文里。"""

    @staticmethod
    def _http_error(status: int, body: dict):
        import json

        import httpx

        from core.text_transport import TextTransportHTTPError

        request = httpx.Request("POST", "https://relay.example/v1/chat/completions")
        response = httpx.Response(
            status, request=request, text=json.dumps(body, ensure_ascii=False),
            headers={"Content-Type": "application/json"},
        )
        return TextTransportHTTPError(
            f"Client error '{status} Unauthorized' for url 'https://relay.example/v1/chat/completions'",
            request=request, response=response, kind="http_status",
        )

    def test_body_only_quota_reasons_are_recognised_everywhere(self) -> None:
        from core.api_concurrency_control import credential_rejection
        from core.connectivity_check import _user_error

        cases = (
            (401, {"error": {"message": "该令牌额度已用尽 TokenStatusExhausted[sk-abc***]", "type": "new_api_error"}}),
            (403, {"error": {"message": "user quota is not enough", "code": "insufficient_user_quota"}}),
        )
        for status, body in cases:
            with self.subTest(status=status):
                exc = self._http_error(status, body)
                self.assertNotIn("额度", str(exc))  # 异常文字里确实没有原因
                self.assertEqual(humanize_error(exc), QUOTA_EXHAUSTED_SENTENCE)
                self.assertTrue(is_quota_problem(exc))
                self.assertEqual(_user_error(exc), QUOTA_EXHAUSTED_SENTENCE)
                rejected = credential_rejection(exc)
                self.assertIsNotNone(rejected)
                self.assertIn("余额或额度不足", str(rejected))

    def test_a_plain_bad_key_body_still_says_key(self) -> None:
        from core.api_concurrency_control import credential_rejection

        exc = self._http_error(401, {"error": {"message": "Incorrect API key provided", "type": "invalid_request_error"}})
        self.assertIn("密钥", humanize_error(exc))
        self.assertFalse(is_quota_problem(exc))
        self.assertNotIn("额度", str(credential_rejection(exc)))


class UserFacingReasonTests(unittest.TestCase):
    """The gate all three runners pass a raw cause through before showing it."""

    def test_upstream_503_blob_becomes_one_chinese_sentence(self) -> None:
        raw = (
            "Server error '503 Service Unavailable' for url "
            "'https://api.ai-pixel.online/v1/images/edits'\n"
            "For more information check: "
            "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/503\n"
            '接口返回：{"error":{"message":"Service temporarily unavailable"}}'
        )
        reason = user_facing_reason(RuntimeError(raw), fallback="接口没有返回结果。")
        self.assertIn("暂时不可用", reason)
        self.assertNotIn("http", reason)
        self.assertNotIn('{"error"', reason)
        self.assertNotIn("Server error", reason)

    def test_missing_package_error_drops_the_absolute_path(self) -> None:
        raw = "Package not found at '/Users/somebody/工程量清单.xlsx'"
        reason = user_facing_reason(ValueError(raw), fallback="文件打不开。")
        self.assertNotIn("/Users/", reason)
        self.assertNotIn("Package not found", reason)

    def test_a_message_we_wrote_ourselves_survives_untouched(self) -> None:
        """Our own Chinese sentences are better than any fallback — keep them."""
        ours = "第 3 页的译文比原文短很多，已标记待复核。"
        self.assertEqual(user_facing_reason(RuntimeError(ours), fallback="出错了。"), ours)

    def test_unrecognized_english_is_replaced_by_the_caller_fallback(self) -> None:
        reason = user_facing_reason(
            RuntimeError("weird internal state 0x1"),
            fallback="出现了未预期的问题。",
        )
        self.assertEqual(reason, "出现了未预期的问题。")

    def test_a_chinese_sentence_carrying_a_url_is_still_replaced(self) -> None:
        reason = user_facing_reason(
            RuntimeError("请求失败：https://api.example/v1/chat"),
            fallback="接口没有响应。",
        )
        self.assertEqual(reason, "接口没有响应。")


if __name__ == "__main__":
    unittest.main()

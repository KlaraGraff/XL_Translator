"""Word 翻到一半额度用完：已付费的译文先存进记忆库，再翻同一份不重复计费。

与 Excel 的 keep_paid_results（core/task_runner.py，审计 高-6）同一个做法。以前 Word 遇到
ApiCredentialRejectedError（401/402/403、额度用尽）直接抛出，已拿到的译文全部丢掉。
"""

from __future__ import annotations

from contextlib import ExitStack
from unittest.mock import patch

from docx import Document

from core.task_runner import DoneMsg, ErrorMsg, LogMsg
from core.word_document import WordFileItem
from core.word_task_runner import WordTaskRunner
from settings import AppSettings
from tests.rate_pins import pinned_surface_rate
from tests import test_word_resume

PARAGRAPHS = [f"第 {index} 段说明文字，用于测试。" for index in range(1, 9)]


def _english(text: str) -> str:
    return "Paragraph " + "".join(ch for ch in text if ch.isdigit()) + " is an explanation for the test."


class _QuotaRunsOut(Exception):
    status_code = 401


class _PaysThenRunsOut:
    """前两批正常翻译，之后回 new-api 的令牌额度用尽。"""

    engine_name = "fake/relay"

    def __init__(self, good_batches: int) -> None:
        self.good_batches = good_batches
        self.sent: list[str] = []

    def translate_batch(self, texts, target_lang, system_prompt, source_lang="zh"):
        self.sent.extend(texts)
        if self.good_batches <= 0:
            raise _QuotaRunsOut(
                'HTTP 401: {"error":{"message":"该令牌额度已用尽 TokenStatusExhausted[sk-abc***]",'
                '"type":"new_api_error"}}'
            )
        self.good_batches -= 1
        return {text: _english(text) for text in texts}


def _run(tmp_path, engine, memory: dict[str, str]):
    path = tmp_path / "plan.docx"
    if not path.exists():
        doc = Document()
        for text in PARAGRAPHS:
            doc.add_paragraph(text)
        doc.save(path)
    settings = AppSettings(source_lang="zh", target_lang="en")
    settings.rate.word.request_retry = 0
    runner = WordTaskRunner(
        [WordFileItem(path=path, name=path.name, size_kb=1.0)], settings, source_root=tmp_path, source_lang="zh"
    )

    def insert_batch(entries, pair, max_len, engine_name, **_kwargs):
        for source, target in entries:
            memory[source] = target
        return len(list(entries))

    def lookup_batch(texts, pair, *args, **kwargs):
        return {text: memory[text] for text in texts if text in memory}

    with ExitStack() as stack:
        test_word_resume.WordResumeTests._runner_patches(None, stack, root=tmp_path)  # pyright: ignore[reportArgumentType]
        stack.enter_context(patch("core.word_task_runner.build_engine", return_value=engine))
        stack.enter_context(patch("core.tm_manager.insert_batch", side_effect=insert_batch))
        stack.enter_context(patch("core.tm_manager.lookup_batch", side_effect=lookup_batch))
        stack.enter_context(
            patch(
                "core.word_task_runner.resolve_surface_rate",
                side_effect=pinned_surface_rate(concurrency=1, batch_items=2),
            )
        )
        runner._run()
    return list(runner._queue.queue)


def test_quota_running_out_keeps_paid_paragraphs_in_memory(tmp_path):
    memory: dict[str, str] = {}
    first = _PaysThenRunsOut(good_batches=2)
    messages = _run(tmp_path, first, memory)

    errors = [m for m in messages if isinstance(m, ErrorMsg)]
    assert errors and not any(isinstance(m, DoneMsg) for m in messages)
    assert "额度" in errors[0].message
    paid = [text for text in first.sent if text in memory]
    assert paid, "已付费的段落应当存进记忆库"
    logs = [m.message for m in messages if isinstance(m, LogMsg)]
    assert any("已保存到记忆库" in line and "不会重复计费" in line for line in logs), logs

    # 充值后再翻同一份：已存的段落直接命中记忆库，不再发给模型。
    second = _PaysThenRunsOut(good_batches=10**6)
    messages = _run(tmp_path, second, memory)
    assert any(isinstance(m, DoneMsg) for m in messages)
    assert not set(paid) & set(second.sent)

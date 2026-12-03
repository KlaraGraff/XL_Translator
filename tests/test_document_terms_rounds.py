"""长文档的统一用词按规模加量（细则第十一节 Q3）：每 3 万折算字多定一轮，最多 6 轮，
后一轮带上前几轮已定的词；不到 3 万折算字、或开关关着时和以前完全一样。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core import document_terms as dt
from core import internal_switches, tm_manager
from core.document_terms import (
    MAX_CANDIDATES,
    MAX_TWO_CHAR_CANDIDATES,
    TermCandidate,
    TermPicker,
    build_pick_request,
    find_recurring_term_rounds,
    find_recurring_terms,
    term_rounds,
)
from core.term_session import TaskTermSession
from engines.base_engine import TranslationEngine

SWITCH = internal_switches.env_name(internal_switches.DOCUMENT_TERMS_ROUNDS)

TM_SETTINGS = SimpleNamespace(
    apply_in_sentences=True,
    term_retry_attempts=2,
    term_batch_budget=20,
    auto_save_short_scene=False,
    local_scene_candidates=False,
)

# 拼词用的字：都不在 document_terms 的虚词表里。
_CHARS = "钢梁柱板墙桩基槽缝泵阀管罐池塔架索锚栓螺焊铆盖闸井渠堤坝涵隧拱桁檩椽瓦砖砌浆砂碎"


def _many_terms_document(count: int = 420) -> tuple[list[str], list[str]]:
    """``count`` 个编出来的四字词，每个出现在 3 到 5 段里、两头接的都是标点。"""
    size = len(_CHARS)
    terms: list[str] = []
    step = 0
    while len(terms) < count:
        # 每个词的四个字都不同，前两个字的组合也各不相同（免得两个字的片段也反复出现）。
        a, b = divmod(step, size)
        step += 1
        if a == b or a >= size:
            continue
        c, d = (a + b + 1) % size, (a * 3 + b * 5 + 2) % size
        if len({a, b, c, d}) < 4:
            continue
        terms.append(_CHARS[a] + _CHARS[b] + _CHARS[c] + _CHARS[d])
    paragraphs: dict[int, list[str]] = {}
    for index, word in enumerate(terms):
        for k in range(3 + index % 3):
            paragraphs.setdefault((index * 5 + k * 37) % 300, []).append(word)
    texts = [f"第{number}项：" + "，".join(words) + "。" for number, words in sorted(paragraphs.items())]
    return texts, terms


class RoundCountTests(unittest.TestCase):
    def test_on_by_default_and_off_is_one_round(self) -> None:
        with patch.dict("os.environ", {SWITCH: ""}):
            self.assertTrue(internal_switches.is_enabled(internal_switches.DOCUMENT_TERMS_ROUNDS))
            self.assertEqual(term_rounds(["字" * 200_000]), 6)
        with patch.dict("os.environ", {SWITCH: "0"}):
            self.assertEqual(term_rounds(["字" * 200_000]), 1)

    def test_one_round_per_30000_folded_chars_up_to_six(self) -> None:
        with patch.dict("os.environ", {SWITCH: "1"}):
            self.assertEqual(term_rounds([]), 1)
            self.assertEqual(term_rounds(["字" * 30_000]), 1)
            self.assertEqual(term_rounds(["字" * 15_000, "字" * 15_001]), 2)
            self.assertEqual(term_rounds(["字" * 90_001]), 4)
            self.assertEqual(term_rounds(["字" * 1_000_000]), 6)
            # 拉丁文字每 3 个字符折 1 个字：9 万个字母才 3 万折算字。
            self.assertEqual(term_rounds(["a" * 90_000]), 1)
            self.assertEqual(term_rounds(["a" * 90_003]), 2)

    def test_bench_can_shrink_the_round_size(self) -> None:
        with patch.dict("os.environ", {SWITCH: "1", dt.ROUND_CHARS_ENV: "5000"}):
            self.assertEqual(term_rounds(["字" * 12_000]), 3)
        for bad in ("0", "-5", "abc"):
            with patch.dict("os.environ", {SWITCH: "1", dt.ROUND_CHARS_ENV: bad}):
                self.assertEqual(term_rounds(["字" * 12_000]), 1)


def _first_segment(texts: list[str], term: str, rounds: int) -> int:
    distinct = [dt._clean(text) for text in dict.fromkeys(texts)]
    segments = dt._segments(distinct, rounds)
    return next(segments[i] for i, text in enumerate(distinct) if term in text)


def _two_part_document() -> tuple[list[str], list[str], list[str]]:
    """前半篇和后半篇各有一批只在自己那半出现的词。"""
    texts, terms = _many_terms_document(120)
    front, back = terms[:60], terms[60:]
    first = [f"甲{n}：" + "，".join(front[(n * 7 + k) % 60] for k in range(6)) + "。" for n in range(60)]
    second = [f"乙{n}：" + "，".join(back[(n * 7 + k) % 60] for k in range(6)) + "。" for n in range(60)]
    return first + second, front, back


class CandidateRoundTests(unittest.TestCase):
    def setUp(self) -> None:
        self.texts, self.terms = _many_terms_document()

    def test_one_round_is_exactly_the_old_candidates(self) -> None:
        old = find_recurring_terms(self.texts)
        self.assertEqual(find_recurring_term_rounds(self.texts, rounds=1), [old])
        self.assertEqual(len(old), MAX_CANDIDATES)

    def test_each_round_holds_the_words_first_seen_in_its_part(self) -> None:
        texts, front, back = _two_part_document()
        rounds = find_recurring_term_rounds(texts, rounds=2)
        self.assertEqual(len(rounds), 2)
        self.assertEqual({item.source for item in rounds[0]}, set(front))
        self.assertEqual({item.source for item in rounds[1]}, set(back))

    def test_rounds_are_disjoint_within_caps_and_follow_the_text(self) -> None:
        rounds = find_recurring_term_rounds(self.texts, rounds=6)
        sources = [item.source for chunk in rounds for item in chunk]
        self.assertEqual(len(sources), len(set(sources)))
        for number, chunk in enumerate(rounds):
            self.assertLessEqual(len(chunk), MAX_CANDIDATES)
            self.assertLessEqual(sum(1 for item in chunk if len(item.source) <= 2), MAX_TWO_CHAR_CANDIDATES)
            for item in chunk:
                self.assertEqual(_first_segment(self.texts, item.source, 6), number)

    def test_empty_document_has_no_rounds(self) -> None:
        self.assertEqual(find_recurring_term_rounds([], rounds=3), [])

    def test_excluded_terms_stay_out_of_every_round(self) -> None:
        banned = set(self.terms[::4])
        rounds = find_recurring_term_rounds(self.texts, rounds=6, exclude=lambda term: term in banned)
        sources = {item.source for chunk in rounds for item in chunk}
        self.assertEqual(sources & banned, set())


class _ScriptedEngine(TranslationEngine):
    """按顺序给出几轮的回答，记下每轮收到的提示词。"""

    engine_name = ""

    def __init__(self, name: str, replies: list[object]) -> None:
        self.engine_name = name
        self.replies = list(replies)
        self.requests: list[tuple[str, str]] = []

    def translate_batch(self, texts, target_lang, system_prompt, source_lang="zh"):
        raise AssertionError("not used")

    def chat(self, system, user):
        self.requests.append((system, user))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def _reply(**terms: str) -> str:
    return json.dumps({source: {"译法": target, "场景": "建筑施工"} for source, target in terms.items()}, ensure_ascii=False)


ROUNDS = [
    [TermCandidate("伸缩缝", 9, "池壁设一道伸缩缝"), TermCandidate("预埋件", 8, "预埋件应固定牢靠")],
    [TermCandidate("伸缩缝止水带", 4, "伸缩缝止水带居中"), TermCandidate("检修孔", 4, "池顶设检修孔")],
    [TermCandidate("沉降观测", 3, "沉降观测点")],
]


class PickRoundsTests(unittest.TestCase):
    def _picker(self, primary, fallback):
        logs: list[tuple[str, str]] = []
        picker = TermPicker(
            primary=(lambda: primary) if primary is not None else None,
            fallback=fallback,
            target_language="英语",
            target_is_cjk=False,
            log=lambda level, message: logs.append((level, message)),
        )
        return picker, logs

    def test_later_rounds_carry_the_decided_terms(self) -> None:
        cleaner = _ScriptedEngine("cleaner", [
            _reply(伸缩缝="expansion joint", 预埋件="embedded part"),
            _reply(伸缩缝止水带="expansion joint waterstop", 预埋件="cast-in item"),  # 重复定的不收
            _reply(沉降观测="settlement monitoring"),
        ])
        translator = _ScriptedEngine("translator", [])
        picker, logs = self._picker(cleaner, translator)
        terms = picker.pick_rounds(ROUNDS, profile="水池结构说明")
        self.assertEqual(
            [(term.source, term.target) for term in terms],
            [("伸缩缝", "expansion joint"), ("预埋件", "embedded part"),
             ("伸缩缝止水带", "expansion joint waterstop"), ("沉降观测", "settlement monitoring")],
        )
        self.assertEqual(len(cleaner.requests), 3)
        self.assertEqual(translator.requests, [])
        # 第一轮的请求和一轮定完时的请求一字不差。
        self.assertEqual(cleaner.requests[0], build_pick_request(ROUNDS[0], profile="水池结构说明", target_language="英语"))
        system2, user2 = cleaner.requests[1]
        self.assertIn("前几轮已经定下的词", system2)
        self.assertIn("- 伸缩缝 → expansion joint", user2)
        self.assertIn("- 预埋件 → embedded part", user2)
        self.assertIn("伸缩缝止水带 ｜ 4 段", user2)
        self.assertNotIn("伸缩缝 ｜ 9 段", user2)
        _system3, user3 = cleaner.requests[2]
        self.assertIn("- 伸缩缝止水带 → expansion joint waterstop", user3)
        self.assertEqual(logs[-1][0], "INFO")
        self.assertIn("4 个词", logs[-1][1])
        self.assertIn("分 3 轮", logs[-1][1])

    def test_a_failed_round_keeps_what_earlier_rounds_decided(self) -> None:
        cleaner = _ScriptedEngine("cleaner", [_reply(伸缩缝="expansion joint"), RuntimeError("down")])
        translator = _ScriptedEngine("translator", ["not json"])
        picker, logs = self._picker(cleaner, translator)
        terms = picker.pick_rounds(ROUNDS, profile="")
        self.assertEqual([term.source for term in terms], ["伸缩缝"])
        self.assertEqual(len(cleaner.requests), 2)
        self.assertEqual(len(translator.requests), 1)
        self.assertTrue(any(level == "WARN" and "第 2 轮未能确定译法" in message for level, message in logs))
        self.assertIn("分 2 轮", logs[-1][1])

    def test_cleaner_failing_once_is_not_asked_again(self) -> None:
        cleaner = _ScriptedEngine("cleaner", [RuntimeError("401")])
        translator = _ScriptedEngine("translator", [_reply(伸缩缝="expansion joint"), _reply(检修孔="manhole"), "{}"])
        picker, logs = self._picker(cleaner, translator)
        terms = picker.pick_rounds(ROUNDS, profile="")
        self.assertEqual([term.source for term in terms], ["伸缩缝", "检修孔"])
        self.assertEqual((len(cleaner.requests), len(translator.requests)), (1, 3))
        self.assertEqual(picker.engine_name, "translator")
        self.assertIn("文本翻译模型", logs[-1][1])

    def test_nothing_decided_when_the_first_round_fails(self) -> None:
        picker, logs = self._picker(None, _ScriptedEngine("translator", [RuntimeError("down")]))
        self.assertEqual(picker.pick_rounds(ROUNDS, profile=""), [])
        self.assertEqual(logs[-1][0], "WARN")
        self.assertIn("按常规方式继续翻译", logs[-1][1])

    def test_stop_between_rounds(self) -> None:
        translator = _ScriptedEngine("translator", [_reply(伸缩缝="expansion joint")])
        picker, _logs = self._picker(None, translator)
        asked: list[int] = []

        def should_stop() -> bool:
            asked.append(1)
            return len(asked) > 1

        terms = picker.pick_rounds(ROUNDS, profile="", should_stop=should_stop)
        self.assertEqual([term.source for term in terms], ["伸缩缝"])
        self.assertEqual(len(translator.requests), 1)

    def test_single_round_is_the_old_call(self) -> None:
        translator = _ScriptedEngine("translator", [_reply(伸缩缝="expansion joint")])
        picker, logs = self._picker(None, translator)
        terms = picker.pick_rounds(ROUNDS[:1], profile="说明")
        self.assertEqual([term.source for term in terms], ["伸缩缝"])
        self.assertEqual(translator.requests, [build_pick_request(ROUNDS[0], profile="说明", target_language="英语")])
        self.assertNotIn("轮", logs[-1][1])


class _CountingPicker(TermPicker):
    def __init__(self) -> None:
        super().__init__(primary=None, fallback=None, target_language="英语", target_is_cjk=False)
        self.calls: list[int] = []

    def __call__(self, candidates, *, profile, log=None):
        self.calls.append(1)
        return [dt.DocumentTerm(source=candidates[0].source, target="first")]

    def pick_rounds(self, rounds, *, profile, log=None, should_stop=lambda: False, on_round=None):
        self.calls.append(len(rounds))
        decided = []
        for number, chunk in enumerate(rounds):
            fresh = [dt.DocumentTerm(source=chunk[0].source, target=f"round {number + 1}")] if chunk else []
            decided.extend(fresh)
            if on_round is not None:
                on_round(number, fresh)
        return decided


class SessionRoundTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for patcher in (
            patch.object(tm_manager, "DB_PATH", root / "tm.db"),
            patch.object(tm_manager, "BACKUPS_DIR", root / "backups"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        tm_manager.init_db()
        self.texts, _terms = _many_terms_document()

    def _add(self, texts=None) -> tuple[int, _CountingPicker]:
        added, picker, _session = self._session(texts)
        return added, picker

    def _session(self, texts=None, picker=None):
        texts = self.texts if texts is None else texts
        session = TaskTermSession(TM_SETTINGS, target_lang="en", smart_mode=True)
        session.resolve({text: {"zh-en"} for text in texts}, profile="说明")
        picker = picker or _CountingPicker()
        added = session.add_document_terms(texts, picker)
        return added, picker, session

    def test_short_document_or_switch_off_asks_once(self) -> None:
        with patch.dict("os.environ", {SWITCH: "1"}):
            added, picker = self._add()  # 这份文档不到 3 万折算字
        self.assertEqual((added, picker.calls), (1, [1]))
        with patch.dict("os.environ", {SWITCH: "0"}), patch.object(dt, "ROUND_FOLDED_CHARS", 1000):
            added, picker = self._add()
        self.assertEqual((added, picker.calls), (1, [1]))

    def test_long_document_asks_in_rounds(self) -> None:
        texts, _front, _back = _two_part_document()
        with patch.dict("os.environ", {SWITCH: "1"}), patch.object(dt, "ROUND_FOLDED_CHARS", 2500):
            self.assertEqual(term_rounds(texts), 2)
            _added, picker, session = self._session(texts)
            session.wait_document_terms()
        self.assertEqual(picker.calls, [2])
        self.assertEqual(session.document_terms, 2)  # 两半各定一个词

    def test_translation_starts_after_round_one_and_waits_only_where_needed(self) -> None:
        """maple 12-03：第一轮定完就开始翻译；用到后几轮词的批次等那一轮，别的批次不等。"""
        import threading

        texts, front, back = _two_part_document()
        hold = threading.Event()

        class SlowSecondRound(_CountingPicker):
            def pick_rounds(self, rounds, *, profile, log=None, should_stop=lambda: False, on_round=None):
                self.calls.append(len(rounds))
                on_round(0, [dt.DocumentTerm(source=item.source, target=f"F{i}") for i, item in enumerate(rounds[0])])
                hold.wait(5)
                on_round(1, [dt.DocumentTerm(source=item.source, target=f"B{i}") for i, item in enumerate(rounds[1])])
                return []

        class Inner(TranslationEngine):
            engine_name = "inner"

            def __init__(self) -> None:
                self.prompts: list[str] = []

            def translate_batch(self, batch, target_lang, system_prompt, source_lang="zh"):
                self.prompts.append(system_prompt)
                return {text: "x" for text in batch}

        with patch.dict("os.environ", {SWITCH: "1"}), patch.object(dt, "ROUND_FOLDED_CHARS", 2500):
            added, _picker, session = self._session(texts, SlowSecondRound())
        self.assertEqual(added, len(front))
        inner = Inner()
        engine = session.wrap(inner)
        # 前半篇的批次马上送出，带着第一轮的词。
        engine.translate_batch(texts[:3], "en", "SYS")
        self.assertIn("F", inner.prompts[-1])
        # 后半篇的批次要等第二轮。
        done = threading.Event()
        worker = threading.Thread(target=lambda: (engine.translate_batch(texts[-3:], "en", "SYS"), done.set()))
        worker.start()
        self.assertFalse(done.wait(0.5))
        hold.set()
        self.assertTrue(done.wait(5))
        worker.join()
        self.assertIn("B", inner.prompts[-1])
        session.wait_document_terms()
        self.assertEqual(session.document_terms, len(front) + len(back))

    def test_a_failed_later_round_lets_the_batches_go(self) -> None:
        texts, _front, _back = _two_part_document()

        class Broken(_CountingPicker):
            def pick_rounds(self, rounds, *, profile, log=None, should_stop=lambda: False, on_round=None):
                on_round(0, [dt.DocumentTerm(source=rounds[0][0].source, target="F")])
                raise RuntimeError("down")

        with patch.dict("os.environ", {SWITCH: "1"}), patch.object(dt, "ROUND_FOLDED_CHARS", 2500):
            added, _picker, session = self._session(texts, Broken())
        self.assertEqual(added, 1)
        session.wait_document_terms()  # 不会卡住
        session._wait_terms_for(texts[-3:])


class TermIndexConcurrencyTests(unittest.TestCase):
    def test_scanning_while_terms_are_added(self) -> None:
        import threading

        from core.tm_terms import TermIndex

        index = TermIndex((), apply_in_sentences=True)
        words = [a + b + c for a in "钢梁柱板墙" for b in "桩基槽缝泵" for c in "阀管罐池塔"]
        text = "，".join(words)
        errors: list[BaseException] = []
        stop = threading.Event()

        def scan() -> None:
            while not stop.is_set():
                try:
                    index.scan(text)
                except BaseException as exc:  # noqa: BLE001
                    errors.append(exc)
                    return

        readers = [threading.Thread(target=scan) for _ in range(4)]
        for reader in readers:
            reader.start()
        for word in words:
            index.add_document_terms([dt.DocumentTerm(source=word, target="t")])
        stop.set()
        for reader in readers:
            reader.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(index.scan(text)), len(words))


if __name__ == "__main__":
    unittest.main()

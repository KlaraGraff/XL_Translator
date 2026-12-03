"""统一翻译核心：每张图纸去重的走法（工作包 5.5，CAD）。

CAD 一张图纸一张图纸走：格式（``core.cad_translation``）读出图纸、取出文字、逐条定下翻不翻、去重成
``texts`` 交到这里；这里从上到下走一遍，结果写在 :class:`DrawingJob` 上，格式再按它写回图纸、缩字、
出译文对照表。没有登记成规则的几步是骨架（S 编号），写在流程里：

    文档说明(S6) → 记忆库整段套用(S7) → 术语表整段套用(S8) → ③前后文 → 分语种两路(S5)
    → 分批送模型(S9) → ⑤收下（含请模型确认语种的那一路） → 数一下拿到几条(S9)
    → ⑥修复 → ⑤定稿检查 → ⑨进记忆库

每到一个位置就把本次工序单里登记在那里的规则按登记表的顺序跑一遍。先后和旧流程
（``CadTranslationPipeline._translate_drawing``）一字不差：内部开关 ``unified_core_cad`` 开着走这里，
关着走旧的，假模型下写出的图纸、译文对照表逐字节相同（``tests/test_drawing_core_cad.py``）。
"""

from __future__ import annotations

from loguru import logger

from core.translation_core.drawing_job import DrawingJob
from core.translation_core.hooks import DRAWING_POSITION_ORDER, DedupScope, Position
from core.translation_core.registry import StepSheet, TaskFacts, step_sheet


class DrawingCoreFlow:
    """一张图纸（每张图纸去重）的统一核心。"""

    dedup_scope = DedupScope.DRAWING
    label = "CAD"

    def sheet(self, job: DrawingJob) -> StepSheet:
        """本次工序单：条件看语言方向、输出方式和内部开关。"""
        options = job.options
        facts = TaskFacts(
            target_lang=options.target_lang,
            source_lang=options.source_lang,
            mode=options.display_mode,
            smart=job.shell.profile_requester is not None,
            fmt="cad",
        )
        sheet = step_sheet(facts, scope=DedupScope.DRAWING)
        logger.debug(f"[{self.label}] 本次工序单（{len(sheet.rules)} 道）：{'、'.join(sheet.ids())}")
        return sheet

    @staticmethod
    def _run(sheet: StepSheet, position: Position, job: DrawingJob) -> None:
        assert position in DRAWING_POSITION_ORDER, position
        for rule in sheet.at(position):
            rule.run(job)

    def translate(self, job: DrawingJob) -> None:
        shell = job.shell
        sheet = self.sheet(job)
        shell._drawing_profile(job)  # S6
        shell._drawing_memory(job)  # S7
        shell._drawing_glossary(job)  # S8
        shell._check_stop()
        shell._review_contexts = {}
        self._run(sheet, Position.CONTEXT, job)
        shell._drawing_route(job)  # S5
        if job.plain and shell.translator is not None:
            shell._drawing_send(job)  # S9
        self._run(sheet, Position.RECEIVE, job)
        shell._drawing_translated(job)  # S9 收尾
        shell._drawing_quality_scope(job)
        self._run(sheet, Position.FIX, job)
        self._run(sheet, Position.FINAL_CHECK, job)
        self._run(sheet, Position.MEMORY, job)
        shell._drawing_done(job)

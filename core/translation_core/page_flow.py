"""统一翻译核心：每页去重的走法（工作包 5.4，PDF 原位替换）。

PDF 原位替换一页一页走：格式（``core.pdf_vector``）读出这一页的文字行、逐行定下翻不翻、把只差大小写
和空格的几行并成一条，交到这里；这里从上到下走一遍，结果写在每一行上，格式再按它擦字、写回。没有
登记成规则的几步是骨架（S 编号），写在流程里：

    基本提示词 → ④附加要求 → 文档说明(S6) → ③相邻文字 → 去重(S4) → 记忆库整段套用(S7)
    → 分批送模型(S9，含页面自己的数字、比较符号检查交给模型复查，原样还回的再问一次)
    → ⑤收下、核对 → ⑥修复 → ⑨进记忆库

每到一个位置就把本次工序单里登记在那里的规则按登记表的顺序跑一遍。顺序和旧流程（``classify.py``
里 ``_translate_rows`` 那一段）一字不差：内部开关 ``unified_core_pdf_inplace`` 开着走这里，关着走旧的，
假模型下两边每一行、写出的 PDF 逐字节相同（``tests/test_page_core_pdf.py``）。
"""

from __future__ import annotations

from loguru import logger

from core.translation_core.hooks import PAGE_POSITION_ORDER, DedupScope, Position
from core.translation_core.page_job import PageJob
from core.translation_core.registry import StepSheet, TaskFacts, step_sheet


class PageCoreFlow:
    """一页（每页去重）的统一核心。"""

    dedup_scope = DedupScope.PAGE
    label = "PDF 原位替换"

    def sheet(self, job: PageJob) -> StepSheet:
        """本次工序单：条件看语言方向和内部开关（这一页没有输出方式、类型标签之分）。"""
        facts = TaskFacts(
            target_lang=job.target_lang,
            source_lang=job.source_lang,
            mode="",
            smart=job.profile_fn is not None,
            fmt="pdf_inplace",
        )
        sheet = step_sheet(facts, scope=DedupScope.PAGE)
        logger.debug(f"[{self.label}] 本次工序单（{len(sheet.rules)} 道）：{'、'.join(sheet.ids())}")
        return sheet

    @staticmethod
    def _run(sheet: StepSheet, position: Position, job: PageJob) -> None:
        assert position in PAGE_POSITION_ORDER, position
        for rule in sheet.at(position):
            rule.run(job)

    def translate(self, job: PageJob) -> None:
        """记忆库 + 模型翻译 + 收下 + 修复 + 存记忆库，结果写在 ``job.to_model`` 的每一行上。"""
        from core.pdf_vector import classify as C

        sheet = self.sheet(job)
        if job.to_model and job.translate is not None:
            job.prompt = C.PROMPT.format(
                src=C.SOURCE_LANG_NAMES.get(job.source_lang, "外文"), dst=C.target_language_name(job.target_lang)
            )
            self._run(sheet, Position.PROMPT, job)
            # S6：「自动识别场景」时请模型读一遍这一页，写一段文档说明
            if job.profile_fn is not None:
                try:
                    job.scene = job.profile_fn(
                        [r["source_text"] for r in job.rows if any(ch.isalpha() for ch in r["source_text"])]
                    ) or ""
                except Exception as exc:  # noqa: BLE001 - the description is optional
                    job.errors.append(C._reason(exc))
                if job.scene:
                    from core.document_profile import append_profile

                    job.prompt = append_profile(job.prompt, job.scene)
            self._run(sheet, Position.CONTEXT, job)
            # S4：去重
            inputs = sorted({r["model_input"] for r in job.to_model})
            # S7：记忆库整段套用
            if job.memory is not None:
                try:
                    job.session = job.memory.open(
                        inputs, profile=job.scene, file_path=job.memory_file, location=job.memory_location,
                        lang_pairs=[f"{job.source_lang}-{job.memory.target_lang}"], log=job.log,
                    )
                    job.from_memory = {k: v for k, v in job.session.hits.items() if v}
                except Exception as exc:  # noqa: BLE001 - the memory is optional, the page still translates
                    job.errors.append(C._reason(exc))
                    job.session = None
            # S9：分批送模型
            ask = [text for text in inputs if text not in job.from_memory]
            if ask:
                translate = job.translate
                extra = {"term_session": job.session} if job.session is not None else {}
                if job.source_lang in C.SOURCE_LANG_NAMES and C.takes_source_lang(translate):
                    extra["source_lang"] = job.source_lang
                if C.takes_extra_check(translate):
                    # 这一页的数字、比较符号、残留原文（R5.9）：和公共规则一起只放行，没过的交给模型复查。
                    target_lang = job.target_lang
                    extra["extra_check"] = lambda src, dst: C.page_rule_problem(src, dst, target_lang)
                job.res, job.retried = C._translate_with_retry(
                    ask, job.prompt, translate, job.errors,
                    accepted=job.review_accepted, rejected=job.review_rejected, drafts=job.review_drafts, **extra,
                )
            job.res.update(job.from_memory)
        self._run(sheet, Position.RECEIVE, job)
        self._run(sheet, Position.FIX, job)
        self._run(sheet, Position.MEMORY, job)

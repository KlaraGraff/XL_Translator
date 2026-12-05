"""统一翻译核心：整个任务去重的走法（工作包 5.2 起 Excel 用，5.3 起 Word）。

Word 和 Excel 走同一份主流程、同一张登记表：两边共有的工序是同一行，只有一边有的（Word 的短句统一
用词、标题用词复查、页码统一、表格一格对行）按类型标签或例外清单挑出来。页眉页脚专用通道要按文件
里的行和位置拼回去，属于格式那边（细则 10.7），在 ``translate`` 交回之后由 Word 执行器自己做。

按文件走的那份在 ``pipeline.py``（``CoreFlow``）。这一份管 Excel、Word 原来的「阶段 2」：格式先取完全部
文件的文字（S2、S3、S5、S6 在执行器里），相同内容整个任务只翻一次，这里从上到下走一遍，再交回
格式逐个写回（S12）。没有登记成规则的几步是骨架（S 编号），写在流程里：

    格式给先后和分块(S2) → ①分专门通道 → 记忆库整段套用(S7) → ③上下文 → ④提示词
    → ⑦翻译前看全文 → 分批送模型(S9) → ⑤收下 → ⑥修复 → ⑦全文级 → ⑤定稿后检查
    → ⑨记忆库 → ②补段内格式标记

每到一个位置就把本次工序单里登记在那里的规则按登记表的顺序跑一遍。顺序和接入前 ``TaskRunner._run`` /
``WordTaskRunner._run`` 里原来那一段一字不差（当时假模型下输出逐字节相同）；那两段在工作包 5.6 删掉了。
"""

from __future__ import annotations

from loguru import logger

from core.review_edit import record as review_record
from core.review_edit import replay as review_replay
from core.translation_core.hooks import TASK_POSITION_ORDER, DedupScope, Position
from core.translation_core.registry import StepSheet, TaskFacts, step_sheet
from core.translation_core.task_job import TaskJob, TaskScopeShell


class TaskCoreFlow:
    """一个任务（整个任务去重）的统一核心。执行器管取文字、写回、文件循环和结束消息。"""

    dedup_scope = DedupScope.TASK

    def __init__(self, shell: TaskScopeShell, *, mode: str = "") -> None:
        self.shell = shell
        self.mode = mode

    def sheet(self, job: TaskJob) -> StepSheet:
        """本次工序单。条件看语言方向、输出方式、场景、内部开关和格式报的类型标签（整个任务有哪些）；
        例外清单里的几条按格式的名字挑（``registry.FORMAT_EXCEPTIONS``）。"""
        shell = self.shell
        facts = TaskFacts(
            target_lang=shell.target_lang,
            source_lang=shell.source_lang,
            mode=self.mode,
            smart=bool(shell.smart_mode),
            labels=shell.labels(job),
            fmt=shell.fmt,
        )
        sheet = step_sheet(facts, scope=DedupScope.TASK)
        logger.info(f"[{shell.label}] 本次工序单（{len(sheet.rules)} 道）：{'、'.join(sheet.ids())}")
        return sheet

    @staticmethod
    def _run(sheet: StepSheet, position: Position, job: TaskJob) -> None:
        assert position in TASK_POSITION_ORDER, position
        for rule in sheet.at(position):
            rule.run(job)

    def translate(self, job: TaskJob) -> None:
        """记忆库 + 模型翻译 + 修复 + 检查 + 存记忆库，最终译文在 ``job.translations``。

        「复核译文」写回时（``core.review_edit.replay``）不翻译：定稿状态从记录里取，改过的换成改后的。
        正常翻译时把定稿状态记下来（``core.review_edit.record``），不改变这里的任何结果。
        """
        plan = review_replay.current()
        if plan is not None:
            plan.apply_task(job)
            return
        recorder = review_record.current()
        if recorder is not None:
            recorder.task_core_begin(job)
        try:
            self._translate(job)
        except BaseException:
            if recorder is not None:
                recorder.task_core_failed()
            raise
        if recorder is not None:
            recorder.task_core_end(job)

    def _translate(self, job: TaskJob) -> None:
        shell = self.shell
        sheet = self.sheet(job)

        # S2：格式给原文的先后和分块（有序组批的先后表、上下文包的位置和表头）
        shell.build_order(job)

        self._run(sheet, Position.TEXT_ROUTE, job)

        # S7：记忆库整段套用。整段与词条相同的直接套用；按场景选用的、两个语言对说法不一的
        # 交给模型（随批附上候选译法），不替模型猜（core/tm_terms.py）。
        job.memory_pairs = shell.memory_pairs(job)
        job.term_session = shell.open_term_session(job)
        job.hits = job.term_session.resolve(job.memory_pairs, profile=job.profile)
        hits = job.hits
        job.misses = [text for text in job.normal if text not in hits]
        job.tm_hit_count = len(hits)
        job.api_call_count = len(job.misses) + len(job.mixed)

        self._run(sheet, Position.CONTEXT, job)
        self._run(sheet, Position.PROMPT, job)
        shell.report_memory(job)
        self._run(sheet, Position.PREPARE, job)

        # S9：分批送模型（含规则检查、复查、改稿、拆半重发、限流降并发，R5.1–R5.4、R5.14、R6.3、R6.4）
        shell.translate(job)

        # 定下每段的译文：记忆库命中优先于模型。
        job.translations = {**job.api_translations, **hits}
        self._run(sheet, Position.RECEIVE, job)

        self._run(sheet, Position.FIX, job)
        self._run(sheet, Position.WHOLE, job)
        self._run(sheet, Position.FINAL_CHECK, job)
        self._run(sheet, Position.MEMORY, job)
        self._run(sheet, Position.UNIT_MARKS, job)

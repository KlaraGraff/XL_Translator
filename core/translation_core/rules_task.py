"""整个任务去重的走法里登记的规则（工作包 5.2，Excel）。

每个函数收一个 :class:`~core.translation_core.task_job.TaskJob`，读写它的字段。只要翻译单元的
几步写在这里；残留修复、标题归一、存记忆库、补标记这几步的实现暂时还在 Excel、Word
执行器里（``core/task_runner.py``、``core/word_task_runner.py`` 的 ``_ExcelCoreShell`` / ``_WordCoreShell``），
经 ``job.shell`` 调到，顺序由登记表定。代码结构审查（2026-12-04）之后一道一道搬进核心、和别的走法
合成一份：判断写在核心里只此一份，执行器只留「怎么写进需复核清单」这类格式自己的事。已搬：R5.12
关键信息核对（判断在 ``key_info_check.find_key_info_issues``）。
"""

from __future__ import annotations

from config import REVIEW_MARK_TERM_NOT_APPLIED
from core.context_pack import with_context_note
from core.document_terms import make_term_picker
from core.mixed_language import MIXED_MARK_UNRESOLVED, split_mixed_language_sources
from core.translation_core.task_job import TaskJob
from core.unit_order import with_order_note

# ── ① 去重后的原文：走不走专门通道 ─────────────────────────────────────────


def route_mixed(job: TaskJob) -> None:
    """R1.4：按原文先后排好，夹杂多种语言的分出来单独翻、不用记忆库（免得旧词条污染）。"""
    shell = job.shell
    job.ordered = job.unit_order.sort(job.texts) if job.unit_order is not None else list(job.texts)
    job.normal, job.mixed = split_mixed_language_sources(
        job.ordered,
        target_lang=shell.target_lang,
        source_lang=shell.source_lang,
    )
    if job.mixed:
        shell.log("INFO", f"有 {len(job.mixed)} 处内容夹杂多种语言，会单独翻译，不使用记忆库。")


# ── ③ 上下文 ─────────────────────────────────────────────────────────────


def context_learns_memory(job: TaskJob) -> None:
    """R3.5：前后文和表头里碰到记忆库已有的，附上它的既定译法（细则 6.2）。"""
    if job.context_pack is not None:
        job.context_pack.learn(job.hits)


# ── ④ 提示词 ─────────────────────────────────────────────────────────────


def order_note(job: TaskJob) -> None:
    """R4.9：按原文先后组批时，告诉模型批里的条目是连着的（2a）。"""
    if job.unit_order is not None:
        job.prompt = with_order_note(job.prompt)


def context_note(job: TaskJob) -> None:
    """R4.10：带前后文时，告诉模型前后文只供参考、不要翻（3a）。"""
    if job.context_pack is not None and job.context_pack.level > 0:
        job.prompt = with_context_note(job.prompt)


# ── ⑦ 翻译前看全文 ─────────────────────────────────────────────────────────


def document_terms(job: TaskJob) -> None:
    """R7.1：「自动识别场景」时，文中反复出现的词先请模型定统一译法，随批附上。

    免得同一个词在并发的各批里译成几种说法（core/document_terms.py）。中途停止时不再请求。
    """
    shell = job.shell
    if not (shell.smart_mode and job.misses) or shell.stop_event.is_set():
        return
    job.term_session.add_document_terms(
        job.misses,
        make_term_picker(shell.settings, shell.engine, target_lang=shell.target_lang),
        should_stop=shell.stop_event.is_set,
        on_request=lambda: shell.status("正在为反复出现的词确定统一译法…"),
    )


# ── ⑤ 收下模型译文 ─────────────────────────────────────────────────────────


def terms_not_applied(job: TaskJob) -> None:
    """R5.11：「始终采用」的词条重译后仍没采用的，标需复核（底色同「需复核」），不进记忆库。"""
    for text in job.term_session.not_applied_texts():
        job.shell.mark(text, REVIEW_MARK_TERM_NOT_APPLIED)
    job.term_session.log_not_applied()


def mark_echoes(job: TaskJob) -> None:
    """R5.8：定下来的译文和原文一样（不分大小写）的，标需复核。"""
    for source, translation in job.translations.items():
        if str(source or "").strip().lower() == str(translation or "").strip().lower():
            job.shell.mark(source, MIXED_MARK_UNRESOLVED)


# ── ⑥ 修复、⑦ 全文级、⑤ 定稿后检查、⑨ 记忆库、② 补标记：实现还在执行器里 ──────────


def repair_residuals(job: TaskJob) -> None:
    """R6.2（含 R6.1）：残留体检，能确定改的直接改，其余带着残留片段请模型补译，补不上的标需复核。"""
    job.residual = job.shell.repair_residuals(job)


def full_review(job: TaskJob) -> None:
    """R7.7：全文审校（工作包 4）。按窗口通读成句的格子，只改窗口里看得出的问题；短标签不进窗口；
    改动过了把关才采用。已标需复核的、记忆库命中的不改。限流时不做。"""
    if not job.rate_limited:
        job.shell.full_review(job)


def heading_style(job: TaskJob) -> None:
    """R7.5：章节标题写法全篇按多数派归一。"""
    job.heading_majority = job.shell.heading_style(job)


def typography(job: TaskJob) -> None:
    """Q7：按目标语言把标点和空格归一；记忆库命中的不碰，段内格式版本跟着改。"""
    job.shell.typography(job)


def key_info(job: TaskJob) -> None:
    """R5.12：放在所有改写之后、存记忆库之前；对不上的只标需复核，不改译文、不进记忆库。

    判断只有一份（``key_info_check.find_key_info_issues``，经记忆库会话带上设定过译法的人名）；
    怎么写进需复核清单是格式的事（Excel 按格汇总成一行，Word 逐个位置列出）。
    """
    found = job.term_session.check_key_info(job.translations, source_lang=job.shell.source_lang)
    if found:
        job.shell.record_key_info(job, found)


def store_sentences(job: TaskJob) -> None:
    """R9.1：存「文件最终译文」。停止信号不拦：译文已经付费拿到，带残留的由入库口拦下（R9.2）。"""
    job.shell.store_sentences(job)


def short_words(job: TaskJob) -> None:
    """R9.5：「自动识别场景」下短词在本文档场景里的译法，存成带备注的新词条。"""
    job.shell.short_words(job)


def place_marks(job: TaskJob) -> None:
    """R2.2：限流时不再为补标记发请求，这些格的译文写成一个片段，原文格式照样保留。"""
    if not job.rate_limited:
        job.shell.place_marks(job)


# ── Word 先有的几步（工作包 5.3）：实现还在 Word 执行器里，经 ``job.shell`` 调到 ──────────


def unify_short_terms(job: TaskJob) -> None:
    """R7.2：同一句短文字（标题、表头）在别的段落里译法不一的，按同一译法重译那几段。"""
    job.shell.unify_short_terms(job)


def review_title_terms(job: TaskJob) -> None:
    """R7.3：标题、页眉页脚里含同一个词的几句，请模型复查译法是否一致；改动过了把关才采用。"""
    job.shell.review_title_terms(job)


def unify_page_numbers(job: TaskJob) -> None:
    """R7.4：页眉页脚里只差页码的几行（各页页码），按第一页的写法统一，不调模型。"""
    job.shell.unify_page_numbers(job)


def realign_cell_lines(job: TaskJob) -> None:
    """R6.8：仅译文时表格一格的译文行数和原文段数对不上，写回只能保留原文、追加译文（成了双语）。
    写回前先单独重译、要求逐行对应；仍对不上的请模型复查意思，一致的整格写译文。"""
    job.shell.realign_cell_lines(job)

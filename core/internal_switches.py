"""Internal on/off switches for the translation upgrade (design doc §13.1).

These are not user settings.  Each new behaviour of the upgrade ships behind
one switch so it can be turned back off without a code change if it misbehaves
in the field.  The default is what ships; the environment variable
``TRANSLATOR_SWITCH_<NAME>`` (``1/0``, ``on/off``, ``true/false``) overrides it
for tests, measurements and emergency rollback.
"""

from __future__ import annotations

import os

# 并发回升（工作包 1.1）：maple 2026-12-02 定为默认开。
CONCURRENCY_RECOVERY = "concurrency_recovery"
# 常驻连接、线路记录用着就续期、首个请求不再独占线路（工作包 1.5，core.http_pool）。
PERSISTENT_TRANSPORT = "persistent_transport"
# 有序组批：待译文字按原文先后、按章节 / 表格区分批（工作包 2a，core.unit_order）。
# 尺子证明不变差后默认开（2026-12-02，细则 4.4 执行记录）。
ORDERED_BATCHING = "ordered_batching"
# 有序组批里，放不进一批的把握「高」的表按列排（关掉就一律按行；实验 E3 定）。
ORDERED_COLUMNS = "ordered_columns"
# 带编号返回：请求每条带编号、返回编号到译文的对照，缺哪条只补哪条（工作包 2b，core.numbered_batch）。
# 尺子留出的一半判定不变差后默认开（2026-12-02，细则 5.5 后的执行记录）。
NUMBERED_RETURN = "numbered_return"
# 上下文包（工作包 3a，core.context_pack）：每批附上位置和表头（档位 1）。
# 尺子量过（档位 2，留出的一半判定不变差、调参的一半盲评变好）后默认开（2026-12-03，细则 6.5 后的执行记录）。
CONTEXT_PACK = "context_pack"
# 上下文包再加前后几条原文（档位 2，要 context_pack 也开着）。
CONTEXT_NEIGHBOURS = "context_neighbours"
# 先翻骨架（细则 6.4）：标题、表头、表名先翻一轮，正文批里附上它们的已定译文。
# 实验 E6 没证明有用（表头离开了正文批，D 组反而掉分），保持关。
SKELETON_FIRST = "skeleton_first"
# 带编号返回时，兼容 OpenAI 的接口加「只返回 JSON」参数（细则 5.4）。E1 量过没有帮助，保持关。
JSON_OUTPUT = "json_output"
# 批的大小按模型自适应（工作包 3b，core.batch_tiers）。2026-12-02 尺子 E1 量过两轮
# （tests/quality_bench/results，e1raw / e1raw-r2）：gpt-6-luna 到第 3 档不变差，默认开；
# 没量过的模型照旧第 1 档。
ADAPTIVE_BATCH = "adaptive_batch"
# 翻译请求固定较低的采样温度（细则 Q6，实验 E5，core.sampling）。2026-12-03 量过 0.2 和 0：
# gpt-6-luna 几遍之间没更一致、盲评变差，保持关（细则 7.7）。
SAMPLING_TEMPERATURE = "sampling_temperature"
# 全文审校（工作包 4，core.full_review）：翻译和各道检查都做完后，按窗口通读译文、只改窗口里看得出的问题。
# maple 2026-12-02 定为默认开（细则 0.3 第 4 条）。
FULL_REVIEW = "full_review"
# 全文审校的窗口没审成（读超时、服务端出错、答案读不出）时隔一会再问（core.full_review.WINDOW_RETRY_DELAYS）。
# 限流本来就按共享退避重发，不在此列。会让中转站忙时多审几个窗口、改动译文，所以先关着等批测
# （docs/VERIFICATION_BATCHES.md，2026-12-03 中转站忙时尺子里一份文档 7 个窗口读超时没审）。
FULL_REVIEW_RETRY = "full_review_retry"
# 流式接收和空闲超时（工作包 3c，细则第八节，core.text_transport）：chat 路线也流式接收，
# 超时改成「多久没收到新内容」，总时长上限随批的大小放宽，中途断了完整的几条先收下。
# 不改译文内容（假模型下输出逐字节相同），默认开。
STREAMING_RECEIVE = "streaming_receive"

# 本机提速（2026-12-03，maple 选第 1、2、4 项）：结果和原写法完全相同，只是快。默认开，出问题时关掉回到原写法。
#: Word 读段落文字、往一段里写字换成一遍遍历的写法（core.docx_fast_text）。进程启动时读一次开关。
DOCX_FAST_TEXT = "docx_fast_text"
#: 找反复出现的词时判断词两头的字（core.document_terms._free_edges）。
DOCUMENT_TERMS_FAST = "document_terms_fast"

# 长文档的统一用词按规模加量（细则第十一节 Q3，core.document_terms.term_rounds）：每 3 万折算字多定一轮词，
# 最多 6 轮，后一轮带上前几轮已定的词。不到 3 万折算字的文档不受影响。2026-12-03 用 7.2 万折算字的长样本 zh-x2
# 量过（细则 Q3 执行记录）：术语前后不一三对都少了一截，盲评三对平均在波动内，默认开。
DOCUMENT_TERMS_ROUNDS = "document_terms_rounds"

# 拉齐扩展格式（PPT、文本、字幕）、CAD、Excel 缺的质量工序（工作包 5.0 之后，maple 2026-12-02
# 选「现在开拉齐工作包」）。编号对应 docs/UNIFIED_CORE_STEP_INVENTORY_2026-12-02.md。
# 每项先关着做，尺子量过不变差再改成默认开：2026-12-02 量过（tests/quality_bench/results，align-off / align-on），
# 全部默认开。
#: R9.1 / R9.2：扩展格式、CAD 把整句最终译文存进记忆库（入库口同样拦带残留的）。
ALIGN_STORE_SENTENCES = "align_store_sentences"
#: R3.2：扩展格式、CAD 复查时带前后各 3 条原文。
ALIGN_REVIEW_CONTEXT = "align_review_context"
#: R5.12：CAD 核对证件号、日期、人名，对不上的标需复核。
ALIGN_CAD_KEY_INFO = "align_cad_key_info"
#: R7.1：扩展格式「自动识别场景」时先为反复出现的词定统一译法。
ALIGN_DOCUMENT_TERMS = "align_document_terms"
#: R6.2：扩展格式、CAD 译文里残留原文时带着残留片段请模型补译（修复阶梯）。
ALIGN_RESIDUAL_REPAIR = "align_residual_repair"
#: R1.1：扩展格式不送单独成段的型号代码、标准号、网址路径。
ALIGN_SKIP_LITERALS = "align_skip_literals"
#: R5.15：Excel、扩展格式写完后读一遍成品，查还有没有未译原文、译文有没有写丢。
ALIGN_POST_WRITE_CHECK = "align_post_write_check"

# 统一翻译核心（工作包 5.1，core.translation_core）：按格式切到新流程，哪种出问题就把哪种切回旧流程
# （细则 10.3）。内置的 PPT、文本、字幕各一个，别人做的扩展格式共用一个。
# 假模型下新旧输出逐字节相同（tests/test_translation_core.py）；2026-12-03 尺子 formats 样本量过
# （tests/quality_bench/results/runs/51-off、51-on）：PPT、文本检查点和术语新旧完全一样，默认开。
UNIFIED_CORE_PPTX = "unified_core_pptx"
UNIFIED_CORE_TEXT = "unified_core_text"
UNIFIED_CORE_SUBTITLE = "unified_core_subtitle"
UNIFIED_CORE_EXTENSIONS = "unified_core_extensions"
# 工作包 5.2：Excel 的翻译阶段（原来的「阶段 2」）由核心「整个任务去重」的走法驱动
# （core/translation_core/task_flow.py）。假模型下新旧输出逐字节相同（tests/test_task_core_excel.py）；
# 2026-12-03 尺子 52-off / 52-on（gpt-6-luna，271 题）：留出的一半各方向都「没变差」，默认开。
UNIFIED_CORE_EXCEL = "unified_core_excel"
# 工作包 5.3：Word 的翻译阶段（原来的「阶段 2」）也由这条走法驱动，和 Excel 同一份主流程、同一张登记表。
# 假模型下新旧输出逐字节相同（tests/test_task_core_word.py）；2026-12-03 尺子 53-off / 53-on（同一分支同时段，
# gpt-6-luna，271 题）：留出的一半和全部各方向都「没变差」，默认开。
UNIFIED_CORE_WORD = "unified_core_word"
# 工作包 5.4：PDF 原位替换每一页的翻译（拼提示词、记忆库、送模型、收下、修复、存记忆库）由核心「每页去重」的
# 走法驱动（core/translation_core/page_flow.py）。假模型下新旧每一行、写出的 PDF 逐字节相同（tests/test_page_core_pdf.py）；
# 2026-12-03 尺子 PDF 样本开、关各两遍（tests/quality_bench/results/runs/54pdf-*，gpt-6-luna）：各方向都「没变差」，默认开。
UNIFIED_CORE_PDF_INPLACE = "unified_core_pdf_inplace"
# 工作包 5.5：CAD 每张图纸的翻译（文档说明、记忆库、术语表、送模型、收下、修复、定稿检查、存记忆库）由核心
# 「每张图纸去重」的走法驱动（core/translation_core/drawing_flow.py）。取文字和写回图纸仍在 core/cad_translation.py。
# 假模型下新旧写出的图纸、译文对照表逐字节相同（tests/test_drawing_core_cad.py）；2026-12-03 尺子 CAD 样本开、关各两遍
# （tests/quality_bench/results/runs/55cad-*，gpt-6-luna，37 个检查点）：开 37、34，关 34、32，没变差，默认开。
UNIFIED_CORE_CAD = "unified_core_cad"

# 排印规则（细则第十一节 Q7，core.typography_rules / core.typography_step）：定稿前按目标语言把标点和空格
# 归一（法文问号前的不换行空格、中文里的半角标点……），不调模型。统一核心、Excel、Word、PDF 原位替换、
# CAD 共用这一个开关。2026-12-03 尺子量过（tests/quality_bench/results/runs/q7-on、q7-on-formats，
# 另把规则套到 main-1203r2 三遍和 51-on 存下的译文上重新计分：检查点、术语 0 变化），默认开。
TYPOGRAPHY_RULES = "typography_rules"

# 最后一轮重译换更强的模型（细则第十一节 Q4，core.strong_retry）：规则没过、重译到最后一轮的条目，
# 用户配了另一个清洗模型时交给它。2026-12-03 量过（尺子 q4-on、定向实验 results/q4/q4-r1）：
# 尺子上一次都没走到最后一轮、译文和没这个功能时一样，定向实验 luna 第一轮就全改对；不变差，默认开（细则 Q4 执行记录）。
STRONG_LAST_RETRY = "strong_last_retry"

# 段落重排（BabelDOC）的提示词多一句（core.babeldoc_component.reflow_rules）：PDF 里读出来的字有时词间少了空格
# （「modelpredicted」「3.2days」「at3.0」），照「数字、单位、编号原样抄」的规则，模型把它们当成编号原样留下，
# 译文里出现「出现在at3.0 days」；「Fig. 1」也被当成引用标记没翻。告诉模型这是读 PDF 丢了空格、按分开的词翻，
# days 这类单位词和 Fig. 1、Table 2 这类图表号照常翻，只有 mm、°C 这类单位符号原样。README 样本论文第 2 页，
# 2026-12-03。会改译文：默认关，等批测（docs/VERIFICATION_BATCHES.md）。
PDF_REFLOW_GLUED_WORDS = "pdf_reflow_glued_words"
# 图纸短格子认行和列（core.grid_context）：PDF 原位替换、CAD 给「合」「分」这类短文字附上同一行左右、
# 同一列往上（表头）的文字。以前只看紧挨着的文字，表格一格宽、一行高，常常什么都找不到。
GRID_CONTEXT = "grid_context"
# 上下文包：整批都在同一列才说「本批所在的列」，否则逐条说（core.context_pack）。会改 Excel/Word 的
# 提示词，按攒批验证规则先默认关，跟下一批全样本尺子一起量。
CONTEXT_COLUMN_STRICT = "context_column_strict"
# PDF 原位替换：句中公式（λ_n、h_eq、Q̇ 这类小公式）在译文里照抄的，把原文那一小块原样贴过去，下标、斜体、
# 字母上的点都留着；以前用译文字体重写成「heqH/k」「λn」（core.pdf_vector.inline_math，README 样本论文，
# 2026-12-04）。只改怎么画，送去翻译的文字和译文都不变。
PDF_INLINE_MATH = "pdf_inline_math"

_DEFAULTS: dict[str, bool] = {
    CONCURRENCY_RECOVERY: True,
    PERSISTENT_TRANSPORT: True,
    ORDERED_BATCHING: True,
    ORDERED_COLUMNS: True,
    ALIGN_STORE_SENTENCES: True,
    ALIGN_REVIEW_CONTEXT: True,
    ALIGN_CAD_KEY_INFO: True,
    ALIGN_DOCUMENT_TERMS: True,
    ALIGN_RESIDUAL_REPAIR: True,
    ALIGN_SKIP_LITERALS: True,
    ALIGN_POST_WRITE_CHECK: True,
    NUMBERED_RETURN: True,
    JSON_OUTPUT: False,
    ADAPTIVE_BATCH: True,
    SAMPLING_TEMPERATURE: False,
    CONTEXT_PACK: True,
    CONTEXT_NEIGHBOURS: True,
    SKELETON_FIRST: False,
    STREAMING_RECEIVE: True,
    UNIFIED_CORE_PPTX: True,
    UNIFIED_CORE_TEXT: True,
    UNIFIED_CORE_SUBTITLE: True,
    UNIFIED_CORE_EXTENSIONS: True,
    UNIFIED_CORE_EXCEL: True,
    UNIFIED_CORE_WORD: True,
    UNIFIED_CORE_PDF_INPLACE: True,
    UNIFIED_CORE_CAD: True,
    DOCX_FAST_TEXT: True,
    DOCUMENT_TERMS_FAST: True,
    TYPOGRAPHY_RULES: True,
    FULL_REVIEW: True,
    FULL_REVIEW_RETRY: True,
    STRONG_LAST_RETRY: True,
    DOCUMENT_TERMS_ROUNDS: True,
    PDF_REFLOW_GLUED_WORDS: True,
    GRID_CONTEXT: True,
    CONTEXT_COLUMN_STRICT: True,
    PDF_INLINE_MATH: True,
}

_TRUE = {"1", "true", "on", "yes"}
_FALSE = {"0", "false", "off", "no"}


def env_name(name: str) -> str:
    return f"TRANSLATOR_SWITCH_{name.upper()}"


def is_enabled(name: str) -> bool:
    """Return whether the internal switch ``name`` is on right now."""
    raw = str(os.environ.get(env_name(name), "") or "").strip().casefold()
    if raw in _TRUE:
        return True
    if raw in _FALSE:
        return False
    return _DEFAULTS.get(name, False)

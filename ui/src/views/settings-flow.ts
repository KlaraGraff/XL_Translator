// 设置 · 翻译流程：给用户看的「一份文件翻译时经过哪些步骤、各格式有没有这一步」。
//
// 这是 docs/UNIFIED_CORE_STEP_INVENTORY_2026-12-02.md（工序清单，97 道）的用户版：
// 只留用户关心的步骤，用界面的说法写。每行末尾注释里的编号对应清单的工序编号。
// 改了某种格式的翻译流程（比如给扩展格式或 CAD 补上一道工序），要同时改这里那一格，
// 并把工序清单里那一行一起改掉。

import { t, localized } from "../i18n";
import { sec, secNote } from "./settings";
import "./settings-flow.css";

/** true：有这一步；false：没有；字符串：有，但做法不同（写在格子里）。 */
type Cell = boolean | string;

interface FlowStep {
  name: string;
  /** Excel、Word、PPT 和文本字幕、CAD */
  cells: [Cell, Cell, Cell, Cell];
}

interface FlowStage {
  title: string;
  desc: string;
  steps: FlowStep[];
}

const STAGES: FlowStage[] = localized(() => ([
  {
    title: t("读取文件"),
    desc: t("读出要翻译的文字，先排除不需要翻译的内容。"),
    steps: [
      { name: t("旧格式（.xls、.doc、.ppt、DWG）先转换为新格式"), cells: [true, true, true, true] }, // S3
      { name: t("自动识别原文语言"), cells: [true, true, true, true] }, // S5
      { name: t("跳过数字、型号代码、标准号、网址等不需要翻译的内容"), cells: [true, true, true, true] }, // R1.1
      { name: t("跳过已经是目标语言的内容"), cells: [true, true, false, true] }, // R1.2
      { name: t("相同的句子只翻译一次，各处译法相同"), cells: [t("整批文件"), t("整批文件"), t("单个文件内"), t("单张图纸内")] }, // S4
      { name: t("记忆库中已有的整句直接采用"), cells: [true, true, true, true] }, // S7
    ],
  },
  {
    title: t("准备上下文"),
    desc: t("把有助于译准的信息随每批内容一起发给模型。"),
    steps: [
      { name: t("开启「自动识别场景」时先通读全文，写一段文档说明"), cells: [true, true, true, true] }, // S6 R3.1
      { name: t("反复出现的词先确定统一译法"), cells: [true, true, true, true] }, // R7.1
      { name: t("附上本批涉及的记忆库词条和您的补充要求"), cells: [true, true, true, true] }, // R4.1 R4.6
      { name: t("加粗、链接等段内格式随文字发出，译后放回原位"), cells: [true, true, true, false] }, // R2.1 R2.2
    ],
  },
  {
    title: t("翻译"),
    desc: t("分批发给模型翻译。"),
    steps: [
      { name: t("请求失败时自动重发，内容过长时拆小再试"), cells: [true, true, true, true] }, // S9 S10
      { name: t("超长段落按句子切开分别翻译"), cells: [false, true, false, false] }, // R2.6
    ],
  },
  {
    title: t("逐条检查"),
    desc: t("每条译文都先过规则检查，规则拿不准的交给模型复查。"),
    steps: [
      { name: t("规则检查：译文为空、与原文相同、数字对不上、出现乱码"), cells: [true, true, true, true] }, // R5.2 R5.9
      { name: t("规则未通过的交给模型复查，意思一致即采用"), cells: [true, true, true, true] }, // R5.3
      { name: t("复查时附上前后文"), cells: [true, true, true, true] }, // R3.2（Excel：工作包 3a）
      { name: t("核对证件号、日期、人名等关键信息"), cells: [true, true, true, true] }, // R5.12
      { name: t("「始终采用」的词条未被采用时重新翻译"), cells: [true, true, true, true] }, // R5.11
    ],
  },
  {
    title: t("修复"),
    desc: t("把检查出的问题改好；改不好的标为需复核。"),
    steps: [
      { name: t("带着复查意见重新翻译；多轮仍未通过的保留最后一版并标为需复核"), cells: [true, true, true, true] }, // R6.3 R6.4
      { name: t("译文中残留的原文自动补译"), cells: [true, true, true, true] }, // R6.2
      { name: t("目标为繁体中文时，把简体字改为繁体"), cells: [true, true, true, true] }, // R6.5
      { name: t("按目标语言整理标点和空格，例如法文问号、冒号前的空格"), cells: [true, true, true, true] }, // Q7
    ],
  },
  {
    title: t("全文统一"),
    desc: t("整份文件译完后，再统一前后不一致的地方。"),
    steps: [
      { name: t("章节标题的写法全篇统一"), cells: [true, true, false, false] }, // R7.5
      { name: t("同一个标题、表头在各处的译法统一"), cells: [false, true, false, false] }, // R7.2 R7.3
    ],
  },
  {
    title: t("写回与收尾"),
    desc: t("按原来的排版写回文件，并记下这次的结果。"),
    steps: [
      { name: t("按原排版写回，可选双语对照或仅译文"), cells: [true, true, true, true] }, // S12 R8.1
      { name: t("需复核的位置在文件中标出底色"), cells: [true, true, false, false] }, // R8.2
      { name: t("列出需复核的位置"), cells: [true, true, true, true] }, // S14
      { name: t("写完后检查成品中是否还有未翻译的原文"), cells: [true, true, true, true] }, // R5.15
      { name: t("整句译文存入记忆库，供以后复用"), cells: [true, true, true, true] }, // R9.1
      { name: t("中途停止后可以继续，只翻译未完成的部分"), cells: [true, true, false, true] }, // S16
    ],
  },
]));

const COLUMNS = localized(() => ["Excel", "Word", t("PPT、文本、字幕"), "CAD"]);

function cellEl(value: Cell): HTMLTableCellElement {
  const td = document.createElement("td");
  td.className = "flow-cell";
  if (value === true) {
    td.classList.add("yes");
    td.textContent = "✓";
    td.setAttribute("aria-label", t("有"));
  } else if (value === false) {
    td.classList.add("no");
    td.textContent = "—";
    td.setAttribute("aria-label", t("没有"));
  } else {
    td.classList.add("part");
    td.textContent = value;
  }
  return td;
}

function stageTable(stage: FlowStage): HTMLTableElement {
  const table = document.createElement("table");
  table.className = "flow-table";
  const head = table.createTHead().insertRow();
  const first = document.createElement("th");
  first.textContent = t("步骤");
  head.append(first);
  for (const name of COLUMNS) {
    const th = document.createElement("th");
    th.textContent = name;
    head.append(th);
  }
  const body = table.createTBody();
  for (const step of stage.steps) {
    const row = body.insertRow();
    const name = document.createElement("td");
    name.className = "flow-name";
    name.textContent = step.name;
    row.append(name, ...step.cells.map(cellEl));
  }
  return table;
}

export function renderFlowPage(host: HTMLElement): void {
  const intro = sec({
    title: t("翻译流程"),
    desc: t("每份文件翻译时依次经过下面七个阶段。各格式的处理大体相同，个别步骤只用于部分格式。"),
    className: "flow-intro",
  });
  intro.body.append(secNote(t("PDF 的文字页用 Word 或 LibreOffice 重新排版时，按 Word 的流程处理；其他页面的处理方式见 PDF 页「翻译方式」旁的图文说明。")));
  host.append(intro.root);

  STAGES.forEach((stage, index) => {
    const part = sec({ title: t("{0}. {1}", index + 1, stage.title), desc: stage.desc, className: "flow-stage" });
    part.body.append(stageTable(stage));
    host.append(part.root);
  });
}

/** 测试用：表里的格子（按阶段、步骤顺序）。 */
export function flowStagesForTest(): FlowStage[] {
  return STAGES;
}

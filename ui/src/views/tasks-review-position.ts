// 复核表「位置」列的章节写法（后端 core/word_positions.py 给结构化的 position，这里按界面语言拼）。
// 第一行「3.2 节 · 第 4 段」：编号优先，节内只数有字的段；第二行灰字是完整章节路径，
// 太长时从前面截（保留最有用的尾部），悬停看全文。旧任务记录没有 position，返回 null，
// 调用方照旧显示原来的「正文段落 N」。复核行的合并键不受影响（只用于显示）。

import { flashCopied, reserveCopied, showToast } from "../components";
import { t } from "../i18n";

type JsonObject = Record<string, unknown>;

export interface PositionLines {
  main: string;
  /** 灰字第二行；空串不显示。 */
  sub: string;
  /** 第二行要不要从前面截（章节路径是从前截，其余从后截）。 */
  subFromStart: boolean;
}

const TITLE_CLIP = 28;

function str(value: unknown): string {
  return typeof value === "string" ? value.trim() : typeof value === "number" ? String(value) : "";
}

function num(value: unknown): number {
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) && parsed > 0 ? Math.floor(parsed) : 0;
}

function clip(value: string, size = TITLE_CLIP): string {
  return value.length > size ? `${value.slice(0, size - 1)}…` : value;
}

/** 节的短称呼：有编号写「3.2 节」，没有就用标题文字（文档里的原文，不翻）。 */
function sectionShort(position: JsonObject): string {
  const number = str(position.section_number);
  if (number) return t("{0} 节", number);
  return clip(str(position.section_title));
}

function sectionPath(position: JsonObject): string {
  const path = Array.isArray(position.section_path) ? position.section_path.map(str).filter(Boolean) : [];
  return path.join(" › ");
}

function joinDot(...parts: string[]): string {
  return parts.filter(Boolean).join(" · ");
}

export function positionLines(raw: unknown): PositionLines | null {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
  const position = raw as JsonObject;
  const kind = str(position.kind);
  if (!kind) return null;
  const path = sectionPath(position);
  const coverMain = Boolean(position.before_first_heading);
  const section = coverMain ? t("封面") : sectionShort(position);
  // 封面的第二行说清「封面」是怎么算的：第一个标题之前。
  const sub = coverMain ? t("第一个标题之前") : path;
  const lines = (main: string, second = sub, fromStart = !coverMain && Boolean(path)): PositionLines => ({
    main,
    sub: second === main ? "" : second,
    subFromStart: fromStart,
  });

  if (kind === "header" || kind === "footer") {
    const area = kind === "header" ? t("页眉") : t("页脚");
    return lines(position.textbox ? joinDot(area, t("文本框")) : area, "", false);
  }
  if (kind === "footnote" || kind === "endnote") {
    const note = str(position.note);
    const label = kind === "footnote" ? t("脚注 {0}", note) : t("尾注 {0}", note);
    const number = str(position.section_number);
    const where = coverMain ? t("在 {0}", t("封面")) : number ? t("在 {0} 节", number) : section ? t("在 {0}", section) : "";
    return lines(label, where, false);
  }
  if (kind === "textbox") {
    return lines(section ? joinDot(section, t("文本框")) : t("文本框"));
  }
  if (kind === "table_cell") {
    const table = num(position.table);
    const row = num(position.row);
    const column = num(position.column);
    const where = table && row ? t("表 {0} 第 {1} 行", table, row) : table ? t("表 {0}", table) : row ? t("第 {0} 行", row) : "";
    const columnText = column ? t("第 {0} 列", column) : "";
    if (!section) return lines(joinDot(where, columnText) || t("表格位置"), "", false);
    return lines(joinDot(section, where), joinDot(sub, columnText));
  }
  // 正文段落、内容控件、含修订的段落：同一种写法。
  if (position.heading) return lines(joinDot(section, t("本节标题")));
  const paragraph = num(position.paragraph);
  const total = num(position.paragraph_total);
  if (paragraph && total) return lines(t("第 {0} 段（共 {1} 段）", paragraph, total), "", false);
  if (paragraph) return lines(section ? joinDot(section, t("第 {0} 段", paragraph)) : t("第 {0} 段", paragraph));
  return section ? lines(section) : null;
}

/** 复核表上方的一行提示：怎么拿「复制」的原文去 Word / PDF 里找到这一处。 */
export function reviewFindHint(): HTMLElement {
  const hint = document.createElement("p");
  hint.className = "tk-note review-find-hint";
  hint.textContent = t("找原文：点「复制」，在 Word 或 PDF 里按 ⌘F / Ctrl+F 粘贴即可找到；Word 也可以打开「导航窗格」按章节跳过去。");
  return hint;
}

/** 「复制」复制什么：短段落的摘录就是整段原文；长段落的摘录是「开头……结尾」，整段复制
 *  进 Word 查找框搜不到，只复制开头那一截（十几个字，足够在文档里找到）。任务记录按设计
 *  不存整段原文（api/task_manager.py 的 _SENSITIVE_VALUE_KEYS），所以只能从摘录里取。 */
export function copyableSource(excerpt: string): string {
  const head = excerpt.split(/…+|\.\.\.\.+/)[0]?.trim() ?? "";
  return head || excerpt.trim();
}

export function createCopySourceButton(textToCopy: string): HTMLButtonElement {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "rv-copy";
  button.textContent = t("复制");
  button.title = t("复制这段原文（长段只复制开头），去 Word 或 PDF 里查找");
  reserveCopied(button);
  button.addEventListener("click", async (event) => {
    event.stopPropagation();
    try {
      if (!navigator.clipboard?.writeText) throw new Error(t("当前环境不支持写入剪贴板"));
      await navigator.clipboard.writeText(textToCopy);
      flashCopied(button);
    } catch {
      showToast({ message: t("复制失败，请手动复制：{0}", textToCopy), error: true });
    }
  });
  return button;
}

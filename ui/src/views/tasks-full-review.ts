// 任务详情里的「全文审校改动」一节（翻译升级工作包 4，细则 9.10）。
// 后端把审校采用的改动放在任务结果的 full_review.changes（core/full_review_step.report），
// 不算需复核：原译文本来就过了检查，这里只是让人看得到审校改了哪里、为什么改。
import type { TaskStatus } from "../api-client";
import { isChineseLocale, t, tx } from "../i18n";

type JsonObject = Record<string, unknown>;

interface FullReviewChange {
  location: string;
  source: string;
  kind: string;
  reason: string;
  before: string;
  after: string;
}

const SHOWN = 50;

function obj(value: unknown): JsonObject {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as JsonObject) : {};
}

function str(value: unknown): string {
  return typeof value === "string" ? value : "";
}

/** 全文审校因为审校前的小测验没跑完（模型服务繁忙）而没做：任务详情里要说一句，不能静默少一步。 */
export function fullReviewSkippedBusy(task: TaskStatus): boolean {
  return str(obj(obj(task.result).full_review).skipped_reason) === "quiz_unfinished";
}

export function fullReviewChanges(task: TaskStatus): { changes: FullReviewChange[]; tooMany: boolean } {
  const section = obj(obj(task.result).full_review);
  const raw = Array.isArray(section.changes) ? section.changes : [];
  const changes = raw.map((item) => {
    const entry = obj(item);
    return {
      location: str(entry.location),
      source: str(entry.source),
      kind: str(entry.kind),
      reason: str(entry.reason),
      before: str(entry.before),
      after: str(entry.after),
    };
  });
  return { changes, tooMany: section.too_many_changes === true };
}

/** 有改动时在 ``root`` 末尾加一节：小标题、一句说明、位置 / 改前 / 改后 / 理由的表。 */
export function renderFullReviewSection(task: TaskStatus, root: HTMLElement): void {
  const { changes, tooMany } = fullReviewChanges(task);
  if (!changes.length) {
    if (fullReviewSkippedBusy(task)) {
      const note = document.createElement("p");
      note.className = "tk-note";
      note.textContent = t("全文审校这次没有做：模型服务繁忙，审校前的小测验没能完成。译文已照常完成其他检查。");
      root.append(note);
    }
    return;
  }
  const title = document.createElement("div");
  title.className = "sub-h";
  title.textContent = t("全文审校改动") + " ";
  const hint = document.createElement("span");
  hint.className = "muted";
  hint.textContent = t("通读全文后改了 {0} 处译文，已写进文件", changes.length);
  title.append(hint);
  root.append(title);
  if (tooMany) {
    const warn = document.createElement("p");
    warn.className = "tk-note";
    warn.textContent = t("审校改动偏多，建议抽查下面的改动。");
    root.append(warn);
  }

  const table = document.createElement("table");
  table.className = "tbl review-tbl";
  const cols = document.createElement("colgroup");
  for (const width of isChineseLocale() ? ["16%", "28%", "28%", "28%"] : ["14%", "29%", "29%", "28%"]) {
    const col = document.createElement("col");
    col.style.width = width;
    cols.append(col);
  }
  table.append(cols);
  const head = document.createElement("tr");
  for (const label of [t("位置"), t("改前"), t("改后"), t("理由")]) {
    const th = document.createElement("th");
    th.textContent = label;
    head.append(th);
  }
  table.append(head);
  for (const change of changes.slice(0, SHOWN)) {
    const tr = document.createElement("tr");
    const where = document.createElement("td");
    where.textContent = change.location ? tx(change.location) : "—";
    if (change.source) where.title = change.source;
    tr.append(where);
    for (const value of [change.before, change.after]) {
      const td = document.createElement("td");
      td.textContent = value || "—";
      tr.append(td);
    }
    const why = document.createElement("td");
    why.textContent = [change.kind ? tx(change.kind) : "", change.reason].filter(Boolean).join("：") || "—";
    tr.append(why);
    table.append(tr);
  }
  root.append(table);
  if (changes.length > SHOWN) {
    const note = document.createElement("p");
    note.className = "tk-note";
    note.textContent = t("仅显示前 50 处，共 {0} 处。完整清单见运行日志与诊断包。", changes.length);
    root.append(note);
  }
}

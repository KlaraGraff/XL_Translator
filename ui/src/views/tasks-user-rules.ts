// 任务详情「我的规则」一节：这次任务用到的每条规则命中几次、怎么处理的（result.user_rules，
// 由 core/user_rules/session.RuleSession.report 写入）。没用规则的任务不显示。

import type { TaskStatus } from "../api-client";
import { t, tx, fmtNum } from "../i18n";
import { kindChip } from "./rules";
import type { RuleKind } from "../user-rules";
import "./rules.css";

interface RuleRow {
  name: string;
  kind: RuleKind;
  hits: number;
  flagged: number;
  disabled: string;
}

function rowsOf(task: TaskStatus): RuleRow[] {
  const raw = (task.result as Record<string, unknown> | undefined)?.user_rules;
  if (!Array.isArray(raw)) return [];
  return raw.map((item) => {
    const entry = (item ?? {}) as Record<string, unknown>;
    return {
      name: String(entry.name ?? ""),
      kind: String(entry.kind ?? "keep") as RuleKind,
      hits: Number(entry.hits ?? 0) || 0,
      flagged: Number(entry.flagged ?? 0) || 0,
      disabled: String(entry.disabled ?? ""),
    };
  });
}

function outcome(row: RuleRow): { text: string; warn: boolean } {
  if (row.disabled) return { text: t("{0}，本次任务已停用该规则", tx(row.disabled)), warn: true };
  if (!row.hits) return { text: t("未命中"), warn: false };
  switch (row.kind) {
    case "keep": return { text: t("均已保留原文"), warn: false };
    case "protect":
      return row.flagged
        ? { text: t("{0} 处未保持不变，已标记需复核", fmtNum(row.flagged)), warn: true }
        : { text: t("均保持不变"), warn: false };
    case "require": return { text: t("已附加到提示词"), warn: false };
    case "check":
      return row.flagged
        ? { text: t("{0} 处不符合，已标记需复核", fmtNum(row.flagged)), warn: true }
        : { text: t("均已通过"), warn: false };
    default: return { text: t("未因此标记需复核"), warn: false };
  }
}

export function renderUserRulesSection(task: TaskStatus, root: HTMLElement): void {
  const rows = rowsOf(task);
  if (!rows.length) return;
  const box = document.createElement("div");
  box.className = "mr-td";
  const title = document.createElement("h4");
  title.textContent = t("我的规则");
  const sub = document.createElement("div");
  sub.className = "s";
  sub.textContent = t("本次使用 {0} 条规则。未启用的规则包不在此列出。", fmtNum(rows.length));
  const table = document.createElement("table");
  const head = document.createElement("tr");
  for (const label of [t("规则"), t("类型"), t("命中"), t("结果")]) {
    const th = document.createElement("th");
    th.textContent = label;
    head.append(th);
  }
  table.append(head);
  for (const row of rows) {
    const tr = document.createElement("tr");
    const name = document.createElement("td");
    name.textContent = row.name;
    const kind = document.createElement("td");
    kind.append(kindChip(row.kind));
    const hits = document.createElement("td");
    hits.className = "num";
    hits.textContent = row.disabled && !row.hits ? "—" : row.kind === "require" ? t("{0} 批", fmtNum(row.hits)) : t("{0} 处", fmtNum(row.hits));
    const result = outcome(row);
    const res = document.createElement("td");
    if (result.warn) res.className = "warn";
    res.textContent = result.text;
    tr.append(name, kind, hits, res);
    table.append(tr);
  }
  box.append(title, sub, table);
  root.append(box);
}

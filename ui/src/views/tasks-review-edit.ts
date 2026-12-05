// 任务详情 ·「复核译文」：逐条看译文、直接改，改完「按修改写回」。
//
// 从任务详情「需要复核的位置」标题行打开，盖住整个任务中心（列表 + 详情），Esc 收回。
// 左边是全部译文：需复核的排最上，其余按文档顺序；搜索原文或译文，筛选 全部 / 需复核 / 已改。
// 右边编辑一条：位置、前文、原文、模型译文、「改成」、后文、复核原因。
// 每改一条马上存盘（关掉软件也不丢）；写回在后台进行，不调用模型。
// Word、Excel、扩展格式和 CAD 图纸共用一套，接口见 api/review_edit_service.py。

import {
  ApiError,
  type ApiClient,
  type ReviewEditFile,
  type ReviewEditPage,
  type ReviewEditRow,
} from "../api-client";
import { createButton, createChip, openModal, showToast } from "../components";
import { fmtNum, isChineseLocale, t, tx } from "../i18n";
import { icon } from "../icons";
import { isModKey, shortcutLabel } from "../platform";
import { FIT_CLIP, fitPlaceholder } from "../text-fit";
import { createCopySourceButton } from "./tasks-review-position";
import "./tasks-review-edit.css";
import { NOT_LEAVING, leaveAndRemove } from "../motion";

/** 列表只放需复核的（maple 12-05：全部译文会很多，整体往下翻不现实还会卡）。
 *  待复核 = 还没处理的；已处理 = 改过、保留原文、点了「没问题」的。别的译文用搜索找。 */
type Filter = "todo" | "done";

/** 列表一次最多画这么多条，其余点「显示更多」：上千段的文档一次铺开会卡。 */
const PAGE_ITEMS = 300;
/** 搜索全部译文时最多列这么多条：要找的那句往往输几个字就出来了，列太多反而翻不到。 */
const SEARCH_LIMIT = 50;
const POLL_MS = 1000;

export interface ReviewEditTarget {
  /** 复核表那一行的文件名（多文件任务）；空字符串表示不限。 */
  file: string;
  /** 复核表那一行用来找对应译文的线索：原文开头、摘录、内部位置。 */
  copyText: string;
  excerpt: string;
  location: string;
}

export interface ReviewEditOptions {
  client: () => Promise<ApiClient>;
  taskId: string;
  /** 任务名，显示在标题旁。 */
  title: string;
  /** 把一条译文的位置写成「3.2 节 · 第 4 段」+ 灰字章节（#508 的写法）；给不出时返回 null。 */
  describe: (row: ReviewEditRow, file: ReviewEditFile) => { main: string; sub: string } | null;
  /** 打开时选中复核表里点的那一行。 */
  target?: ReviewEditTarget | null;
  /** 改过、撤销、写回之后：任务详情标题行的计数跟着刷新。 */
  onChange: () => void;
  onClose: () => void;
}

export interface ReviewEditHandle {
  close(): void;
  taskId: string;
}

interface Item {
  file: ReviewEditFile;
  row: ReviewEditRow;
  id: string;
}

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  props: { className?: string; text?: string } = {},
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (props.className) node.className = props.className;
  if (props.text !== undefined) node.textContent = props.text;
  return node;
}

function errorText(error: unknown, fallback: string): string {
  if (error instanceof ApiError || error instanceof Error) return tx(error.message) || fallback;
  return fallback;
}

function readBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).replace(/^data:[^,]*,/, ""));
    reader.onerror = () => reject(reader.error ?? new Error("read failed"));
    reader.readAsDataURL(file);
  });
}

function pickWorkbook(onFile: (file: File) => void): void {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = ".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
  input.onchange = () => {
    const file = input.files?.[0];
    if (file) onFile(file);
  };
  input.click();
}

/** 导出 Excel：两张表，「需复核」和「全部译文」（api/review_edit_service.py export）。
 *  小窗里和任务详情标题行都用这一个。 */
export async function exportReviewWorkbook(getClient: () => Promise<ApiClient>, taskId: string): Promise<void> {
  try {
    const client = await getClient();
    const saved = await client.saveBinaryDownload(
      `/api/tasks/${taskId}/review-edit/export`,
      `${t("复核译文")}.xlsx`, // i18n-ignore
    );
    if (saved) showToast({ message: t("已导出到 {0}", saved) });
  } catch (error) {
    showToast({ message: errorText(error, t("导出失败。")), error: true });
  }
}

async function importReviewWorkbookFile(getClient: () => Promise<ApiClient>, taskId: string, file: File): Promise<void> {
  try {
    const client = await getClient();
    const result = await client.importReviewEdits(taskId, await readBase64(file));
    showToast({
      message: result.rows
        ? t("已导入 {0} 处修改。", result.rows)
        : t("表格里的译文和现在的一样，没有需要导入的修改。"),
    });
  } catch (error) {
    showToast({ message: errorText(error, t("导入失败。")), error: true });
  }
}

/** 导入 Excel：选文件 → 读进来存成待写回的修改，完了调 onDone 刷新。 */
export function importReviewWorkbook(getClient: () => Promise<ApiClient>, taskId: string, onDone: () => void): void {
  pickWorkbook(async (file) => {
    await importReviewWorkbookFile(getClient, taskId, file);
    onDone();
  });
}

/** WKWebView（macOS）还不认 CSS field-sizing，输入框高度按内容手动撑开。 */
function autosize(input: HTMLTextAreaElement): void {
  input.style.height = "auto";
  input.style.height = `${Math.max(64, input.scrollHeight + 2)}px`;
}

function itemId(file: ReviewEditFile, row: ReviewEditRow): string {
  return `${file.key}\u0000${row.key}`;
}

/** 已处理：改过、保留原文、「没问题」（还没写回或已写回）。 */
function handled(row: ReviewEditRow): boolean {
  return row.pending || row.applied;
}

/** 复核页列表里放哪些：翻译时标成需复核的，加上搜出来改过的。 */
function listed(row: ReviewEditRow): boolean {
  return row.flagged || handled(row);
}

/** 复核表里的一行对应哪条译文：先比内部位置，再比原文开头，最后比摘录的几截。 */
export function findTargetItem(items: Item[], target: ReviewEditTarget): Item | null {
  const scoped = target.file ? items.filter((item) => (item.file.name || "") === target.file) : items;
  const pool = scoped.length ? scoped : items;
  const location = target.location.trim();
  const issueLocation = (item: Item): string => {
    const issue = item.row.issue;
    const value = issue && typeof issue === "object" ? (issue as Record<string, unknown>).location : "";
    return typeof value === "string" ? value.trim() : "";
  };
  if (location) {
    const hit = pool.find((item) => issueLocation(item) === location) ?? pool.find((item) => item.row.location === location);
    if (hit) return hit;
  }
  const head = target.copyText.replace(/…+$/u, "").trim();
  if (head) {
    const hit = pool.find((item) => item.row.source.startsWith(head)) ?? pool.find((item) => item.row.source.includes(head));
    if (hit) return hit;
  }
  const parts = target.excerpt
    .split(/…+|\.{3,}/u)
    .map((part) => part.trim())
    .filter((part) => part.length >= 2);
  if (parts.length) {
    const hit = pool.find((item) => parts.every((part) => item.row.source.includes(part)));
    if (hit) return hit;
  }
  return null;
}

export function openReviewEditor(options: ReviewEditOptions): ReviewEditHandle {
  const { taskId } = options;
  let page: ReviewEditPage | null = null;
  let items: Item[] = [];
  let selected: string | null = null;
  let filter: Filter = "todo";
  let query = "";
  let limit = PAGE_ITEMS;
  let busy = false;
  let awaitingRewrite = false;
  let pollTimer: number | null = null;
  let closed = false;
  let targetPending = options.target ?? null;
  let dirtyValue: string | null = null;
  let firstLoad = true;

  const root = el("div", { className: "rve" });
  root.setAttribute("aria-label", t("复核译文"));

  // ── 顶栏 ───────────────────────────────────────────
  const head = el("div", { className: "rve-head" });
  const back = createButton({
    icon: "close",
    size: "mini",
    variant: "ghost",
    title: t("关闭（Esc）"),
    onClick: () => close(),
  });
  back.classList.add("rve-close");
  back.setAttribute("aria-label", t("关闭（Esc）"));
  const titleWrap = el("div", { className: "rve-title" });
  const h2 = el("h2", { text: t("复核译文") });
  const sub = el("span", { className: `muted ${FIT_CLIP}`, text: options.title });
  sub.title = options.title;
  titleWrap.append(h2, sub);
  const counts = el("span", { className: "rve-counts" });
  const exportBtn = createButton({ label: t("导出 Excel"), icon: "down", size: "mini", onClick: () => void exportWorkbook() });
  const importBtn = createButton({ label: t("导入 Excel"), icon: "upload", size: "mini", onClick: () => importWorkbook() });
  const undoAllBtn = createButton({ label: t("撤销全部"), size: "mini", onClick: () => confirmUndoAll() });
  const rewriteBtn = createButton({ label: t("按修改更新译文"), size: "mini", variant: "primary", onClick: () => void startRewrite() });
  const tools = el("div", { className: "rve-tools" });
  tools.append(exportBtn, importBtn, undoAllBtn, rewriteBtn);
  head.append(titleWrap, counts, tools, back);

  const notice = el("div", { className: "rve-notice" });
  notice.hidden = true;

  // ── 左：列表 ───────────────────────────────────────
  const listPane = el("div", { className: "rve-list" });
  const searchWrap = el("label", { className: "rve-search" });
  const search = document.createElement("input");
  search.type = "search";
  // 法文在窄窗口放不下全称时换成「搜索…」，全称进悬停提示（docs/UI_TEXT_FIT.md）。
  requestAnimationFrame(() => fitPlaceholder(search, t("搜索原文或译文"), t("搜索…")));
  search.setAttribute("aria-label", t("搜索原文或译文"));
  search.addEventListener("input", () => {
    query = search.value.trim().toLocaleLowerCase();
    limit = PAGE_ITEMS;
    renderList();
  });
  search.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && search.value) {
      event.stopPropagation();
      search.value = "";
      query = "";
      renderList();
    }
  });
  searchWrap.append(icon("search", { size: "sm" }), search);
  const filters = el("div", { className: "rve-filters" });
  const filterButtons = new Map<Filter, HTMLButtonElement>();
  for (const key of ["todo", "done"] as Filter[]) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "f";
    button.addEventListener("click", () => {
      filter = key;
      limit = PAGE_ITEMS;
      renderList();
    });
    filterButtons.set(key, button);
    filters.append(button);
  }
  const listEl = el("div", { className: "rve-items" });
  listEl.setAttribute("role", "listbox");
  listPane.append(searchWrap, filters, listEl);

  // ── 右：编辑一条 ───────────────────────────────────
  const editPane = el("div", { className: "rve-edit" });

  const body = el("div", { className: "rve-body" });
  body.append(listPane, editPane);
  root.append(head, notice, body);
  // 像 Claude 桌面版点开一个对话那样：页面上叠一个小一圈的窗口，后面压暗，Esc 或点窗口外面收起。
  const backdrop = el("div", { className: "rve-backdrop" });
  backdrop.addEventListener("mousedown", (event) => {
    if (event.target === backdrop) close();
  });
  root.setAttribute("role", "dialog");
  root.setAttribute("aria-modal", "true");
  backdrop.append(root);
  document.body.append(backdrop);
  document.addEventListener("keydown", onKey, true);

  // ── 数据 ───────────────────────────────────────────

  function buildItems(): void {
    items = [];
    for (const file of page?.files ?? []) {
      for (const row of file.rows) items.push({ file, row, id: itemId(file, row) });
    }
  }

  function inFilter(item: Item, key: Filter): boolean {
    if (!listed(item.row)) return false;
    return key === "todo" ? !handled(item.row) : handled(item.row);
  }

  function matches(item: Item): boolean {
    return (
      item.row.source.toLocaleLowerCase().includes(query) ||
      item.row.current.toLocaleLowerCase().includes(query) ||
      item.row.model.toLocaleLowerCase().includes(query)
    );
  }

  /** 平时：待复核 / 已处理，按文档顺序。搜索时：在全部译文里找（需复核的排前面），最多 SEARCH_LIMIT 条。 */
  function visibleItems(): Item[] {
    if (query) {
      const hits = items.filter(matches);
      return [...hits.filter((item) => listed(item.row)), ...hits.filter((item) => !listed(item.row))];
    }
    return items.filter((item) => inFilter(item, filter));
  }

  async function load(opts: { quiet?: boolean } = {}): Promise<void> {
    try {
      const client = await options.client();
      page = await client.getReviewEdit(taskId);
    } catch (error) {
      if (!opts.quiet) {
        page = null;
        items = [];
        renderAll();
        showNotice(errorText(error, t("读不到这次任务的译文。")), "error");
      }
      return;
    }
    if (closed) return;
    buildItems();
    if (targetPending) {
      const hit = findTargetItem(items, targetPending);
      if (hit) {
        selected = hit.id;
        if (handled(hit.row)) filter = "done";
      }
      targetPending = null;
    } else if (firstLoad && !items.some((item) => inFilter(item, "todo"))) {
      filter = "done";
    }
    firstLoad = false;
    if (!selected || !items.some((item) => item.id === selected)) selected = visibleItems()[0]?.id ?? null;
    renderAll();
    watchRewrite();
  }

  function watchRewrite(): void {
    const state = page?.rewrite;
    if (state?.active) {
      awaitingRewrite = true;
      if (pollTimer === null) pollTimer = window.setInterval(() => void load({ quiet: true }), POLL_MS);
      return;
    }
    if (pollTimer !== null) {
      window.clearInterval(pollTimer);
      pollTimer = null;
    }
    if (!awaitingRewrite || !state) return;
    awaitingRewrite = false;
    options.onChange();
    if (state.results) {
      const failed = state.results.filter((result) => !result.ok);
      if (failed.length) showToast({ message: tx(failed[0].message) || t("更新译文失败，译文文件没有改动。"), error: true });
      else showToast({ message: t("已更新 {0} 个译文文件。", state.results.length) });
      return;
    }
    if (state.ok) {
      showToast({ message: t("已把 {0} 条修改更新到译文文件，日志里记下了改了哪些。", state.count ?? 0) });
    } else if (state.message) {
      showToast({ message: tx(state.message), error: true });
    }
  }

  // ── 画面 ───────────────────────────────────────────

  function showNotice(message: string, tone: "warn" | "error" | "busy" = "warn"): void {
    notice.hidden = !message;
    notice.className = `rve-notice ${tone}`;
    notice.replaceChildren();
    if (!message) return;
    notice.append(icon(tone === "busy" ? "restart" : "warn", { size: "sm" }), el("span", { text: message }));
  }

  function renderAll(): void {
    renderHead();
    renderList();
    renderEdit();
  }

  function renderHead(): void {
    const totals = page?.totals;
    const rewriting = Boolean(page?.rewrite?.active);
    const pending = totals?.pending ?? 0;
    counts.textContent = totals
      ? [
          t("待复核 {0}", items.filter((item) => inFilter(item, "todo")).length),
          pending ? t("待更新 {0}", pending) : "",
          totals.applied ? t("已更新 {0}", totals.applied) : "",
        ]
          .filter(Boolean)
          .join(" · ")
      : "";
    undoAllBtn.disabled = busy || rewriting || !pending;
    rewriteBtn.disabled = busy || rewriting || !pending || !page?.rewritable;
    rewriteBtn.title = page && !page.rewritable ? tx(page.reason) : "";
    exportBtn.disabled = !page;
    importBtn.disabled = busy || rewriting || !page;
    if (rewriting) {
      const state = page?.rewrite;
      const progress = state && "done" in state && typeof (state as { done?: number }).done === "number"
        ? ` ${(state as { done?: number }).done}/${(state as { total?: number }).total ?? "?"}`
        : "";
      showNotice(t("正在按修改更新译文文件，不调用模型……") + progress, "busy");
    } else if (page && !page.rewritable && page.reason) {
      showNotice(tx(page.reason), "warn");
    } else if (page) {
      showNotice("");
    }
  }

  function chipFor(row: ReviewEditRow): HTMLElement | null {
    if (row.confirmed) return createChip({ label: t("没问题"), tone: "ok" });
    if (row.pending) return createChip({ label: row.kept ? t("已保留原文") : t("已改"), tone: "tint" });
    if (row.applied) return createChip({ label: t("已更新"), tone: "ok" });
    if (row.review) return createChip({ label: t("待复核"), tone: "warn" });
    return null;
  }

  function renderList(): void {
    for (const [key, button] of filterButtons) {
      const on = !query && key === filter;
      button.classList.toggle("on", on);
      button.setAttribute("aria-pressed", String(on));
      const total = items.filter((item) => inFilter(item, key)).length;
      const label = key === "todo" ? t("待复核") : t("已处理");
      button.textContent = `${label} ${fmtNum(total)}`; // i18n-ignore 名称已 t()，后面只是数字
    }
    listEl.replaceChildren();
    if (!page) {
      listEl.append(el("div", { className: "rve-empty", text: t("正在读取译文……") }));
      return;
    }
    const visible = visibleItems();
    if (query) {
      const label = visible.length > SEARCH_LIMIT
        ? t("在全部译文里找到 {0} 条，只列前 {1} 条，多输几个字", visible.length, SEARCH_LIMIT)
        : t("在全部译文里找到 {0} 条", visible.length);
      if (visible.length) listEl.append(el("div", { className: "rve-group", text: label }));
    }
    if (!visible.length) {
      const empty = query
        ? t("没有找到包含「{0}」的译文。", search.value.trim())
        : filter === "todo"
          ? t("需复核的都处理完了。要改别的译文，在上面搜索。")
          : t("还没有处理过的。");
      listEl.append(el("div", { className: "rve-empty", text: empty }));
      return;
    }
    const multiFile = (page.files.length ?? 0) > 1;
    const shownItems = query ? visible.slice(0, SEARCH_LIMIT) : visible.slice(0, limit);
    for (const item of shownItems) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "rve-item";
      button.setAttribute("role", "option");
      button.dataset.id = item.id;
      const on = item.id === selected;
      button.classList.toggle("on", on);
      button.setAttribute("aria-selected", String(on));
      const chip = chipFor(item.row);
      if (chip) button.append(chip);
      const textEl = el("span", { className: "rve-item-text" });
      const sourceEl = el("span", { className: `rve-src ${FIT_CLIP}`, text: item.row.source });
      textEl.append(sourceEl);
      const shown = item.row.kept ? "" : item.row.current;
      if (shown && shown !== item.row.source) textEl.append(el("span", { className: `rve-dst ${FIT_CLIP}`, text: shown }));
      if (multiFile && item.file.name) textEl.append(el("span", { className: `rve-file ${FIT_CLIP}`, text: item.file.name }));
      button.append(textEl);
      button.addEventListener("click", () => void select(item.id));
      listEl.append(button);
    }
    if (!query && visible.length > limit) {
      const more = createButton({
        label: t("显示更多（还有 {0} 条）", visible.length - limit),
        size: "mini",
        variant: "ghost",
        onClick: () => {
          limit += PAGE_ITEMS;
          renderList();
        },
      });
      more.classList.add("rve-more");
      listEl.append(more);
    }
    listEl.querySelector<HTMLElement>(".rve-item.on")?.scrollIntoView({ block: "nearest" });
  }

  function current(): Item | null {
    return items.find((item) => item.id === selected) ?? null;
  }

  function field(label: string, content: HTMLElement | string, className = ""): HTMLElement {
    const wrap = el("div", { className: `rve-field ${className}`.trim() });
    wrap.append(el("div", { className: "rve-label", text: label }));
    if (typeof content === "string") wrap.append(el("div", { className: "rve-text", text: content }));
    else wrap.append(content);
    return wrap;
  }

  function renderEdit(): void {
    editPane.replaceChildren();
    dirtyValue = null;
    const item = current();
    if (!item) {
      editPane.append(el("div", { className: "rve-empty", text: page ? t("在左边选一条译文。") : "" }));
      return;
    }
    const { row, file } = item;
    const locked = busy || Boolean(page?.rewrite?.active);

    // 位置：#508 的写法，第二行灰字章节；CAD 和读不出位置的写文件名。
    const where = options.describe(row, file);
    const pos = el("div", { className: "rve-pos" });
    pos.append(el("b", { text: where?.main || file.name || t("译文") }));
    if (where?.sub) {
      const subEl = el("span", { className: `muted ${FIT_CLIP}`, text: where.sub });
      subEl.title = where.sub;
      pos.append(subEl);
    }
    if (where && file.name && (page?.files.length ?? 0) > 1) pos.append(el("span", { className: "muted", text: file.name }));
    editPane.append(pos);

    const scroll = el("div", { className: "rve-scroll" });
    if (row.before.length) scroll.append(field(t("前文"), row.before.join("  |  "), "ctx"));
    const source = el("div", { className: row.flagged ? "rve-source flagged has-copy" : "rve-source has-copy", text: row.source });
    // 原文框右上角的复制图标：复制整句原文（maple 12-05）。
    source.prepend(createCopySourceButton(row.source, t("复制原文")));
    scroll.append(field(t("原文"), source));
    // 模型没给出译文（空，或原样返回、需复核）时写清楚输出里是原文，不把原文再抄一遍。
    const noTranslation = !row.model.trim() || (row.review && row.model.trim() === row.source.trim());
    const modelText = noTranslation ? t("（没有拿到有效译文，输出里是原文）") : row.model;
    scroll.append(field(t("模型译文"), modelText, noTranslation ? "model muted" : "model"));

    const input = document.createElement("textarea");
    input.className = "rve-input";
    input.value = row.kept ? row.source : row.current;
    input.disabled = locked;
    input.setAttribute("aria-label", t("改成"));
    input.addEventListener("input", () => {
      dirtyValue = input.value;
      autosize(input);
    });
    const inputField = field(t("改成"), input, "input");
    if ((row.count ?? 1) > 1) {
      inputField.append(el("div", { className: "rve-hint", text: t("这句在文中出现 {0} 处，改了一起生效。", row.count ?? 0) }));
    }
    scroll.append(inputField);
    if (row.after.length) scroll.append(field(t("后文"), row.after.join("  |  "), "ctx"));
    if (row.reason) scroll.append(field(t("复核原因"), tx(row.reason), "reason"));
    const maxLen = page?.max_len ?? 25;
    const memory = row.source.trim().length <= maxLen
      ? t("改后的译法会存进记忆库，以后翻到这个词始终这样译。")
      : t("长句不存成词条，只在一模一样的整句再出现时直接用。");
    scroll.append(el("div", { className: "rve-memory", text: memory }));
    editPane.append(scroll);

    const actions = el("div", { className: "rve-actions" });
    // 「保留原文」这个词条的英法文是状态说法（Kept as is），按钮要动作说法，所以外文另用一条。
    const keepLabel = isChineseLocale() ? "保留原文" : t("改为保留原文"); // i18n-ignore 中文按钮就叫「保留原文」（maple 定）
    const keep = createButton({ label: keepLabel, size: "mini", disabled: locked, onClick: () => void save(item, { keepSource: true }, true) });
    const undo = createButton({
      label: t("撤销这条"),
      size: "mini",
      disabled: locked || !row.pending,
      onClick: () => void save(item, { undo: true }, false),
    });
    const next = createButton({
      label: t("确定，下一条"),
      size: "mini",
      variant: "primary",
      disabled: locked,
      onClick: () => void confirmAndNext(),
    });
    next.append(el("kbd", { text: shortcutLabel("↵") }));
    // 「没问题」：这条复核是误报，译文不用改（maple 12-05）。CAD 图纸的对照表还没有这一项。
    // 排第二个（maple 12-05）：保留原文、没问题、撤销这条、确定下一条。
    actions.append(keep);
    if (page?.kind !== "cad" && row.flagged) {
      const fine = createButton({
        label: t("没问题"),
        icon: "check",
        size: "mini",
        title: t("这条复核是误报，译文不用改。更新译文后不再算需复核。"),
        disabled: locked || row.confirmed,
        onClick: () => void save(item, { confirm: true }, true),
      });
      actions.append(fine);
    }
    actions.append(undo, next);
    editPane.append(actions);
    requestAnimationFrame(() => {
      autosize(input);
      if (!locked && document.activeElement !== search) input.focus({ preventScroll: true });
    });
  }

  // ── 操作 ───────────────────────────────────────────

  async function select(id: string): Promise<void> {
    if (id === selected) return;
    await flushDirty();
    selected = id;
    renderList();
    renderEdit();
  }

  /** 切到别的条目前，把输入框里没按「确定」的改动也存上（改的内容马上存盘）。 */
  async function flushDirty(): Promise<void> {
    const item = current();
    if (dirtyValue === null || !item) return;
    const value = dirtyValue;
    dirtyValue = null;
    const baseline = item.row.kept ? item.row.source : item.row.current;
    if (value.trim() === baseline.trim()) return;
    await save(item, value.trim() ? { value } : { undo: true }, false, { quietRender: true });
  }

  async function save(
    item: Item,
    change: { value?: string; undo?: boolean; keepSource?: boolean; confirm?: boolean },
    advance: boolean,
    opts: { quietRender?: boolean } = {},
  ): Promise<void> {
    if (busy) return;
    busy = true;
    try {
      const client = await options.client();
      await client.saveReviewEdit(taskId, item.file.key, item.row.key, change);
    } catch (error) {
      showToast({ message: errorText(error, t("没有存上，请重试。")), error: true });
      busy = false;
      renderHead();
      return;
    }
    busy = false;
    if (advance) {
      // 处理完的这条会从「待复核」里拿掉：选它后面那条，后面没有了就选前面那条。
      const visible = visibleItems();
      const index = visible.findIndex((entry) => entry.id === item.id);
      const following = visible[index + 1] ?? visible[index - 1];
      if (following) selected = following.id;
    }
    await load({ quiet: true });
    if (!opts.quietRender) renderAll();
    options.onChange();
  }

  async function confirmAndNext(): Promise<void> {
    const item = current();
    if (!item) return;
    const value = dirtyValue;
    dirtyValue = null;
    const baseline = item.row.kept ? item.row.source : item.row.current;
    if (value === null || value.trim() === baseline.trim()) {
      // 没改：这条确认无误，直接到下一条。
      const visible = visibleItems();
      const index = visible.findIndex((entry) => entry.id === item.id);
      const following = visible[index + 1];
      if (following) {
        selected = following.id;
        renderList();
        renderEdit();
      }
      return;
    }
    if (!value.trim()) {
      await save(item, { undo: true }, true);
      return;
    }
    if (value.trim() === item.row.source.trim()) {
      await save(item, { keepSource: true }, true);
      return;
    }
    await save(item, { value }, true);
  }

  function confirmUndoAll(): void {
    const pending = page?.totals.pending ?? 0;
    if (!pending) return;
    openModal({
      tone: "warn",
      icon: "warn",
      title: t("撤销全部 {0} 处修改？", pending),
      body: [t("还没更新到译文文件的修改都会丢掉，译文回到模型给的（或上次更新后的）样子。")],
      actions: [
        { label: t("取消") },
        {
          label: t("撤销全部"),
          variant: "danger",
          onClick: async () => {
            try {
              const client = await options.client();
              await client.undoAllReviewEdits(taskId);
            } catch (error) {
              showToast({ message: errorText(error, t("撤销失败。")), error: true });
            }
            await load({ quiet: true });
            options.onChange();
          },
        },
      ],
    });
  }

  async function startRewrite(): Promise<void> {
    await flushDirty();
    busy = true;
    renderHead();
    try {
      const client = await options.client();
      await client.rewriteReviewEdits(taskId);
      awaitingRewrite = true;
    } catch (error) {
      showToast({ message: errorText(error, t("更新译文失败，译文文件没有改动。")), error: true });
    } finally {
      busy = false;
    }
    await load({ quiet: true });
    renderAll();
  }

  async function exportWorkbook(): Promise<void> {
    await flushDirty();
    await exportReviewWorkbook(options.client, taskId);
  }

  function importWorkbook(): void {
    pickWorkbook(async (file) => {
      await flushDirty();
      busy = true;
      renderHead();
      await importReviewWorkbookFile(options.client, taskId, file);
      busy = false;
      await load({ quiet: true });
      options.onChange();
    });
  }

  function onKey(event: KeyboardEvent): void {
    if (closed) return;
    // 叠在上面的弹窗（撤销全部确认）自己处理按键。
    if (document.querySelector(`.overlay${NOT_LEAVING}`)) return;
    if (event.key === "Escape") {
      if (event.target === search && search.value) return;
      event.preventDefault();
      event.stopPropagation();
      close();
      return;
    }
    if (event.key === "Enter" && isModKey(event)) {
      event.preventDefault();
      void confirmAndNext();
    }
  }

  function close(): void {
    if (closed) return;
    void flushDirty().finally(() => options.onChange());
    closed = true;
    if (pollTimer !== null) window.clearInterval(pollTimer);
    document.removeEventListener("keydown", onKey, true);
    leaveAndRemove(backdrop, "modal", { inner: root });
    options.onClose();
  }

  renderAll();
  void load();
  return { close, taskId };
}

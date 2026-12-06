// PDF 页对比弹窗里「编号待确认」那一块：两张页图上的红框编号、每处一张卡片（放大的原图小块、几种读法、都不对自己填）、底部计数和「全部确认后重新生成这一页」。
//
// 扫描页上的编号、数字由模型读了几遍还对不上，才会出现在这里（后端 core/pdf_page_reread.py）。
// 规则（maple 12-06）：
//   - 每点一个读法就保存（POST /pdf-pages/reading-spot），关掉窗口也不丢；
//   - 不按一处重画一次：一页的几处都确认完，才能点「重新生成这一页」，一页只调一次图像模型；
//   - 选的和图上已经画的一样，这一处就不用重画；一页全是这样时不重画、不花钱，直接算确认完。

import type { PdfPage, PdfReadingSpot } from "../api-client";
import { createButton } from "../components";
import { t } from "../i18n";
import { el } from "./workspace-util";

/** 没确认的一处。 */
export function spotOpen(spot: PdfReadingSpot): boolean {
  return !spot.choice.trim();
}

function normReading(text: string): string {
  return text.normalize("NFKC").replace(/[–—−·]/g, "-").replace(/\s+/g, "");
}

/** 改了读法、还没重画（或重画后再读，图上还不对）。 */
export function spotWaitsRedraw(spot: PdfReadingSpot): boolean {
  if (spotOpen(spot) || normReading(spot.choice) === normReading(spot.drawn)) return false;
  return !spot.redrawn || spot.redraw_ok === false;
}

/** 这一页还要用户管的处数：没确认的 + 改了还没重画的。 */
export function spotsUnsettled(page: PdfPage): number {
  return (page.reading_spots ?? []).filter((spot) => spotOpen(spot) || spotWaitsRedraw(spot)).length;
}

/** 一页的几处都确认了、有改过的要重画：「重新生成已确认的 N 页」算这种页。 */
export function pageReadyToRedraw(page: PdfPage): boolean {
  const spots = page.reading_spots ?? [];
  return spots.length > 0 && !spots.some(spotOpen) && spots.some(spotWaitsRedraw);
}

const CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳";

function spotLabel(id: number): string {
  return CIRCLED[id - 1] ?? `(${id})`;
}

/** 页图上的红框编号。图是 object-fit: contain 缩进框里的，框要按图实际画出来的位置摆，
 *  窗口大小一变就重摆。 */
export function addSpotBoxes(imgWrap: HTMLElement, img: HTMLImageElement, spots: PdfReadingSpot[]): void {
  imgWrap.querySelector(".pdf-spot-layer")?.remove();
  if (!spots.length) return;
  imgWrap.classList.add("has-spots");
  const layer = el("div", "pdf-spot-layer");
  const boxes = spots.map((spot) => {
    const box = el("div", "pdf-spot-box");
    box.dataset.spot = String(spot.id);
    const tag = el("span", "pdf-spot-tag");
    tag.textContent = spotLabel(spot.id);
    box.append(tag);
    layer.append(box);
    return { spot, box };
  });
  imgWrap.append(layer);
  const place = () => {
    const natW = img.naturalWidth;
    const natH = img.naturalHeight;
    const wrapW = img.clientWidth;
    const wrapH = img.clientHeight;
    if (!natW || !natH || !wrapW || !wrapH) return;
    const scale = Math.min(wrapW / natW, wrapH / natH);
    const shownW = natW * scale;
    const shownH = natH * scale;
    layer.style.left = `${img.offsetLeft + (wrapW - shownW) / 2}px`;
    layer.style.top = `${img.offsetTop + (wrapH - shownH) / 2}px`;
    layer.style.width = `${shownW}px`;
    layer.style.height = `${shownH}px`;
    for (const { spot, box } of boxes) {
      const [x0, y0, x1, y1] = spot.box;
      // 框比读字的行框稍大一点，红线不压在字上
      box.style.left = `calc(${(x0 * 100).toFixed(3)}% - 3px)`;
      box.style.top = `calc(${(y0 * 100).toFixed(3)}% - 3px)`;
      box.style.width = `calc(${((x1 - x0) * 100).toFixed(3)}% + 6px)`;
      box.style.height = `calc(${((y1 - y0) * 100).toFixed(3)}% + 6px)`;
    }
  };
  if (img.complete) place();
  img.addEventListener("load", place);
  const observer = new ResizeObserver(() => {
    if (!imgWrap.isConnected) {
      observer.disconnect();
      return;
    }
    place();
  });
  observer.observe(imgWrap);
}

/** 两张图上同一处的框一起高亮（点卡片、悬停卡片时）。 */
function highlightSpot(root: ParentNode, id: number | null): void {
  for (const box of root.querySelectorAll<HTMLElement>(".pdf-spot-box")) {
    box.classList.toggle("on", id !== null && box.dataset.spot === String(id));
  }
}

/** 从原图上裁下这一处放大画出来（和后端再读时一样左右多留一点）。 */
function drawCrop(canvas: HTMLCanvasElement, image: HTMLImageElement, spot: PdfReadingSpot): void {
  const [x0, y0, x1, y1] = spot.box;
  const w = image.naturalWidth;
  const h = image.naturalHeight;
  const boxH = Math.max(4, (y1 - y0) * h);
  const left = Math.max(0, x0 * w - 1.2 * boxH);
  const top = Math.max(0, y0 * h - 0.6 * boxH);
  const right = Math.min(w, x1 * w + 1.2 * boxH);
  const bottom = Math.min(h, y1 * h + 0.6 * boxH);
  const cropW = Math.max(1, right - left);
  const cropH = Math.max(1, bottom - top);
  const height = 60;
  const width = Math.min(218, Math.round((cropW / cropH) * height));
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const context = canvas.getContext("2d");
  if (!context) return;
  context.imageSmoothingQuality = "high";
  context.drawImage(image, left, top, cropW, cropH, 0, 0, canvas.width, canvas.height);
}

export interface SpotPanelOptions {
  spots: PdfReadingSpot[];
  /** 能不能改（重启前结束的历史任务只能看）。 */
  editable: boolean;
  /** 「重新生成这一页」现在点不了的原因；空串 = 能点。 */
  regenerateBlocked: string;
  /** 保存一处的选择，返回保存后这一页的几处。 */
  save(spotId: number, choice: string): Promise<PdfReadingSpot[]>;
  regenerate(): void;
  /** 对比弹窗：两栏页图所在的节点（高亮红框用）。 */
  compareRoot: HTMLElement;
}

export interface SpotPanelHandle {
  root: HTMLElement;
  /** 放进弹窗底部按钮行：左边计数，右边主按钮。 */
  mountFooter(acts: HTMLElement): void;
  /** 原图加载好了：画放大的小块。 */
  setSourceImage(image: HTMLImageElement): void;
}

export function buildSpotPanel(options: SpotPanelOptions): SpotPanelHandle {
  let spots = options.spots.map((spot) => ({ ...spot }));
  let sourceImage: HTMLImageElement | null = null;
  let saving = false;
  const root = el("div", "pdf-spots");
  const status = el("span", "pdf-spots-status");
  const primary = createButton({ label: "", variant: "primary", onClick: () => options.regenerate() });

  const paintFooter = () => {
    const decided = spots.filter((spot) => !spotOpen(spot)).length;
    const waiting = spots.filter(spotWaitsRedraw);
    primary.style.display = "";
    primary.title = "";
    if (decided < spots.length) {
      status.textContent = options.editable
        ? t("已确认 {0} / {1} 处。选择后自动保存，关闭窗口不会丢失。", decided, spots.length)
        : t("已确认 {0} / {1} 处。", decided, spots.length);
      primary.textContent = t("全部确认后重新生成这一页");
      primary.disabled = true;
      primary.title = t("还有 {0} 处未确认。", spots.length - decided);
    } else if (waiting.length) {
      const again = waiting.some((spot) => spot.redrawn && spot.redraw_ok === false);
      status.textContent = again
        ? t("重新生成后，有 {0} 处与确认结果仍不一致。", waiting.length)
        : t("已全部确认，其中 {0} 处与图上不同，需要重新生成这一页。", waiting.length);
      primary.textContent = again ? t("再重新生成一次") : t("重新生成这一页");
      primary.disabled = !options.editable || Boolean(options.regenerateBlocked);
      if (options.regenerateBlocked) primary.title = options.regenerateBlocked;
    } else {
      status.textContent = t("已全部确认，与图上一致，无须重新生成。");
      primary.style.display = "none";
    }
    if (!options.editable && primary.style.display !== "none") {
      primary.disabled = true;
      primary.title = t("该任务的逐页记录已清理，只能查看。");
    }
  };

  const choose = async (spot: PdfReadingSpot, choice: string) => {
    if (saving || !options.editable) return;
    const value = choice.trim();
    if (normReading(value) === normReading(spot.choice)) return;
    saving = true;
    root.classList.add("busy");
    try {
      spots = (await options.save(spot.id, value)).map((item) => ({ ...item }));
    } catch (error) {
      // save 已经弹过提示；这里只是不改界面上的选择
      console.debug("[reading-spot] save failed", error);
    } finally {
      saving = false;
      root.classList.remove("busy");
    }
    render();
  };

  const render = () => {
    root.replaceChildren();
    for (const spot of spots) root.append(buildCard(spot));
    paintFooter();
  };

  const buildCard = (spot: PdfReadingSpot): HTMLElement => {
    const open = spotOpen(spot);
    const waits = spotWaitsRedraw(spot);
    // 选过的卡片退成灰底：要不要重新生成看底部那一行，不再一张张标黄（重新生成后仍不对的除外）
    const card = el("div", open || (spot.redrawn && spot.redraw_ok === false) ? "pdf-spot-card" : "pdf-spot-card done");
    card.addEventListener("mouseenter", () => highlightSpot(options.compareRoot, spot.id));
    card.addEventListener("mouseleave", () => highlightSpot(options.compareRoot, null));
    const cropBox = el("div", "pdf-spot-cropbox");
    const canvas = el("canvas", "pdf-spot-crop");
    if (sourceImage) drawCrop(canvas, sourceImage, spot);
    cropBox.append(canvas);
    card.append(cropBox);

    const body = el("div", "pdf-spot-body");
    const head = el("div", "pdf-spot-head");
    const title = el("b");
    title.textContent = `${spotLabel(spot.id)} ` + (spot.reason === "unsure" ? t("模型无法看清") : t("多次识别不一致"));
    const state = el("span", "pdf-spot-state");
    if (open) {
      state.textContent = t("未确认");
    } else if (spot.redrawn && spot.redraw_ok === false) {
      state.textContent = t("重新生成后仍不是「{0}」", spot.choice);
      state.classList.add("bad");
    } else if (waits) {
      state.textContent = t("已选「{0}」，待重新生成", spot.choice);
    } else if (spot.redrawn) {
      state.textContent = t("✓ 已按「{0}」重新生成", spot.choice);
      state.classList.add("ok");
    } else {
      state.textContent = t("✓ 已选「{0}」", spot.choice);
      state.classList.add("ok");
    }
    head.append(title, state);
    body.append(head);
    if (open) {
      const hint = el("div", "pdf-spot-hint");
      hint.textContent = t("译图上现为「{0}」。与原件一致请直接选择，这一处无须重新生成。", spot.drawn);
      body.append(hint);
    }

    const row = el("div", "pdf-spot-choices");
    const chosen = normReading(spot.choice);
    const known = new Set(spot.readings.map(normReading));
    for (const reading of spot.readings) {
      const button = createButton({
        label: reading,
        size: "mini",
        disabled: !options.editable,
        onClick: () => void choose(spot, reading),
      });
      button.classList.add("pdf-spot-read");
      if (chosen && normReading(reading) === chosen) button.classList.add("sel");
      row.append(button);
    }
    const otherLabel = el("span", "pdf-spot-other");
    otherLabel.textContent = t("都不对：");
    const input = el("input", "pdf-spot-input");
    input.type = "text";
    input.maxLength = 200;
    input.placeholder = t("按原件填写");
    input.disabled = !options.editable;
    if (chosen && !known.has(chosen)) {
      input.value = spot.choice;
      input.classList.add("sel");
    }
    const commit = () => {
      const value = input.value.trim();
      if (value) void choose(spot, value);
    };
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        commit();
      }
    });
    input.addEventListener("change", commit);
    row.append(otherLabel, input);
    body.append(row);
    card.append(body);
    return card;
  };

  render();
  return {
    root,
    mountFooter: (acts) => {
      acts.prepend(status);
      acts.append(primary);
      paintFooter();
    },
    setSourceImage: (image) => {
      sourceImage = image;
      const draw = () => render();
      if (image.complete && image.naturalWidth) draw();
      else image.addEventListener("load", draw, { once: true });
    },
  };
}

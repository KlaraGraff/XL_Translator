// 各页「使用说明」第一屏的示意图（maple 2026-12-05）：代码画的小窗口，跟随深浅色，字很少。
// 示意图里的界面文字（按钮名、类型名）跟随界面语言；示例内容固定为「中文 → 法文」，和 PDF / CAD 的插图一致。

import { escapeAttr, svg } from "./guide-methods";

const VB = "0 0 240 136";
const box = (label: string, inner: string): string =>
  `<svg class="g-ill g-step-ill" viewBox="${VB}" role="img" aria-label="${escapeAttr(label)}">${inner}</svg>`;

/** 粗估一段文字的宽度（汉字约 1 个字号宽，其余约 0.55 个），用来定按钮宽度。 */
export function textWidth(text: string, size: number): number {
  return [...text].reduce((sum, ch) => sum + (/[⺀-￿]/.test(ch) ? size : size * 0.56), 0);
}

/** 放得下就原样写，放不下就压窄到 max 宽。 */
export function fitText(x: number, y: number, text: string, size: number, max: number, cls: string, anchor = "start"): string {
  const squeeze = textWidth(text, size) > max ? ` textLength="${max}" lengthAdjust="spacingAndGlyphs"` : "";
  return `<text class="${cls}" x="${x}" y="${y}" font-size="${size}" text-anchor="${anchor}"${squeeze}>${escapeAttr(text)}</text>`;
}

function fileIcon(x: number, y: number, ext: string, scale = 1): string {
  const w = 30 * scale;
  const h = 38 * scale;
  const c = 8 * scale;
  return `<g>
    <path class="gi-paper" d="M${x} ${y}h${w - c}l${c} ${c}v${h - c}h${-w}z"/>
    <path class="gi-thin" d="M${x + w - c} ${y}v${c}h${c}"/>
    <rect class="gi-extbg" x="${x + 3 * scale}" y="${y + h - 14 * scale}" width="${w - 6 * scale}" height="${10 * scale}" rx="2"/>
    <text class="gi-ext" x="${x + w / 2}" y="${y + h - 6.6 * scale}" font-size="${6.4 * scale}" text-anchor="middle">${escapeAttr(ext)}</text>
  </g>`;
}

/** 软件窗口的轮廓：左侧栏（第 active 项亮）、中间、右栏。 */
function windowFrame(active: number): string {
  const sideBars = [0, 1, 2, 3, 4, 5].map((i) =>
    `<rect class="${i === active ? "gi-hlbar" : "gi-bar"}" x="7" y="${14 + i * 11}" width="${i === active ? 26 : 22}" height="4" rx="2"/>`).join("");
  return `
    <rect class="gi-win" x="1" y="1" width="238" height="134" rx="8"/>
    <path class="gi-side" d="M9 1.5h31v133h-31a8 8 0 0 1 -8 -8v-117a8 8 0 0 1 8 -8z"/>
    ${sideBars}
    <path class="gi-thin" d="M172 8v120"/>`;
}

function rightColumn(ring: boolean, run: boolean): string {
  return `
    ${ring ? `<rect class="gi-ring" x="175" y="9" width="58" height="84" rx="6"/>` : ""}
    <rect class="gi-bar" x="180" y="15" width="20" height="3" rx="1.5"/>
    <rect class="gi-field" x="180" y="21" width="48" height="11" rx="3"/>
    <path class="gi-l" d="M220 25l2.5 2.5l2.5 -2.5" stroke-width=".9"/>
    <rect class="gi-bar" x="180" y="40" width="16" height="3" rx="1.5"/>
    <rect class="gi-field" x="180" y="46" width="48" height="11" rx="3"/>
    <rect class="gi-seg" x="181.5" y="47.5" width="22.5" height="8" rx="2"/>
    <rect class="gi-bar" x="180" y="65" width="22" height="3" rx="1.5"/>
    <rect class="gi-field" x="180" y="71" width="48" height="11" rx="3"/>
    <path class="gi-l" d="M220 75l2.5 2.5l2.5 -2.5" stroke-width=".9"/>
    <rect class="${run ? "gi-go" : "gi-idlebtn"}" x="180" y="108" width="48" height="16" rx="4"/>
    <path class="${run ? "gi-gof" : "gi-idlef"}" d="M200 112.5v7l6 -3.5z"/>`;
}

function fileRows(checked: boolean): string {
  return [0, 1, 2, 3].map((i) => {
    const y = 18 + i * 17;
    return `<rect class="${checked ? "gi-chk" : "gi-field"}" x="52" y="${y}" width="8" height="8" rx="2"/>
      ${checked ? `<path class="gi-tick" d="M53.8 ${y + 4.2}l1.8 1.8l3 -3.4"/>` : ""}
      <rect class="gi-bar" x="65" y="${y + 2.5}" width="${[62, 48, 70, 40][i]}" height="3" rx="1.5"/>`;
  }).join("");
}

/** 翻译页「怎么用」的三张图：① 拖入文件 ② 右栏选语言和输出 ③ 开始翻译。 */
export function stepWindows(ext: string, sideIndex: number, captions: [string, string, string]): string[] {
  const drop = box(captions[0], `${windowFrame(sideIndex)}
    <rect class="gi-drop" x="50" y="12" width="116" height="112" rx="6"/>
    ${fileIcon(93, 38, ext)}
    <path class="gi-cursor" d="M120 70l0 15l4 -4l3 7l3 -1.4l-3 -6.8h5.6z"/>
    ${rightColumn(false, false)}`);
  const choose = box(captions[1], `${windowFrame(sideIndex)}${fileRows(true)}${rightColumn(true, false)}`);
  const run = box(captions[2], `${windowFrame(sideIndex)}${fileRows(true)}
    <rect class="gi-field" x="52" y="96" width="108" height="5" rx="2.5"/>
    <rect class="gi-prog" x="52" y="96" width="66" height="5" rx="2.5"/>
    ${rightColumn(false, true)}
    <rect class="gi-ring" x="176" y="104" width="56" height="24" rx="6"/>`);
  return [drop, choose, run];
}

// ---------------------------------------------------------------------------
// 我的规则：新建一条规则的四步
// ---------------------------------------------------------------------------

function dialog(inner: string): string {
  return `<rect class="gi-win" x="1" y="1" width="238" height="134" rx="8"/>${inner}`;
}

export function ruleSteps(labels: { create: string; kinds: string[]; pick: number; match: string; mode: string; save: string; test: string }): string[] {
  const btnW = Math.min(110, textWidth(labels.create, 8) + 26);
  const one = box(labels.create, dialog(`
    <rect class="gi-field" x="12" y="14" width="${214 - btnW - 8}" height="16" rx="4"/>
    <circle class="gi-l" cx="21" cy="22" r="3.2"/><path class="gi-l" d="M23.4 24.4l2.4 2.4"/>
    <rect class="gi-go" x="${226 - btnW}" y="14" width="${btnW}" height="16" rx="4"/>
    <path class="gi-plus" d="M${236 - btnW} 22h6M${239 - btnW} 19v6"/>
    ${fitText(226 - btnW + 18, 25, labels.create, 8, btnW - 22, "gi-gotext")}
    <rect class="gi-ring" x="${222 - btnW}" y="10" width="${btnW + 8}" height="24" rx="6"/>
    ${[0, 1, 2, 3].map((i) => `<rect class="gi-row" x="12" y="${44 + i * 21}" width="214" height="16" rx="3"/>
      <rect class="gi-sw${i === 3 ? " off" : ""}" x="18" y="${48 + i * 21}" width="14" height="8" rx="4"/>
      <rect class="gi-bar" x="40" y="${50.5 + i * 21}" width="${[90, 70, 110, 60][i]}" height="3" rx="1.5"/>`).join("")}`));
  const two = box(labels.kinds[labels.pick], dialog(labels.kinds.map((name, i) => {
    const y = 10 + i * 24;
    const on = i === labels.pick;
    return `<rect class="${on ? "gi-ringf" : "gi-row"}" x="12" y="${y}" width="216" height="19" rx="4"/>
      <circle class="${on ? "gi-radioon" : "gi-radio"}" cx="24" cy="${y + 9.5}" r="4"/>
      ${on ? `<circle class="gi-gof" cx="24" cy="${y + 9.5}" r="1.8"/>` : ""}
      ${fitText(34, y + 13, name, 8.5, 186, on ? "gi-tb" : "gi-t")}`;
  }).join("")));
  const three = box(labels.match, dialog(`
    ${fitText(14, 22, labels.match, 8, 120, "gi-cap2")}
    <rect class="gi-ringf" x="12" y="28" width="216" height="24" rx="5"/>
    <text class="gi-code" x="22" y="44.5" font-size="11">KX-####</text>
    <rect class="gi-field" x="12" y="62" width="216" height="16" rx="4"/>
    <rect class="gi-seg" x="${12 + 216 * 0.5 + 1.5}" y="63.5" width="${216 / 4 - 3}" height="13" rx="3"/>
    ${[1, 2, 3].map((i) => `<path class="gi-thin" d="M${12 + (216 / 4) * i} 66v8"/>`).join("")}
    ${fitText(12 + 216 * 0.625, 73, labels.mode, 7, 216 / 4 - 8, "gi-tb", "middle")}
    <text class="gi-cap" x="14" y="98" font-size="8">#</text><text class="gi-t" x="24" y="98" font-size="8">= 0–9</text>
    <text class="gi-cap" x="64" y="98" font-size="8">@</text><text class="gi-t" x="74" y="98" font-size="8">= A–Z</text>
    <text class="gi-cap" x="114" y="98" font-size="8">*</text><text class="gi-t" x="124" y="98" font-size="8">= …</text>
    <rect class="gi-hit" x="12" y="108" width="52" height="15" rx="3"/><text class="gi-code" x="38" y="119" font-size="8.5" text-anchor="middle">KX-2041</text>
    <rect class="gi-hit" x="70" y="108" width="52" height="15" rx="3"/><text class="gi-code" x="96" y="119" font-size="8.5" text-anchor="middle">KX-3310</text>
    <rect class="gi-miss" x="128" y="108" width="46" height="15" rx="3"/><text class="gi-t" x="151" y="119" font-size="8.5" text-anchor="middle">KX-20A</text>`));
  const saveW = Math.min(80, textWidth(labels.save, 8) + 22);
  const four = box(labels.test, dialog(`
    ${fitText(14, 20, labels.test, 8, 150, "gi-cap2")}
    <rect class="gi-field" x="12" y="26" width="216" height="26" rx="4"/>
    <text class="gi-tb" x="20" y="43" font-size="9">更换 <tspan class="gi-mark">KX-2041</tspan> 密封圈</text>
    <path class="gi-arr" d="M120 56v10"/><path class="gi-arrh" d="M120 70l-4 -6h8z"/>
    <rect class="gi-ok" x="12" y="74" width="216" height="24" rx="4"/>
    <text class="gi-a" x="20" y="90" font-size="9">Remplacer le joint <tspan class="gi-mark">KX-2041</tspan></text>
    <rect class="gi-go" x="${228 - saveW}" y="108" width="${saveW}" height="17" rx="4"/>
    ${fitText(228 - saveW / 2, 119.5, labels.save, 8, saveW - 10, "gi-gotext", "middle")}
    <rect class="gi-ring" x="${224 - saveW}" y="104" width="${saveW + 8}" height="25" rx="6"/>`)); // i18n-ignore 示意图里的示例文字固定为中文 → 法文
  return [one, two, three, four];
}

// ---------------------------------------------------------------------------
// 记忆库：自动保存 → 下次复用 → 自己改译法
// ---------------------------------------------------------------------------

function cylinder(x: number, y: number, ring = false): string {
  return `<g${ring ? ` class="gi-db-on"` : ""}>
    <path class="gi-db" d="M${x} ${y + 6}v40a24 7 0 0 0 48 0v-40"/>
    <ellipse class="gi-db" cx="${x + 24}" cy="${y + 6}" rx="24" ry="7"/>
    <path class="gi-thin" d="M${x} ${y + 20}a24 7 0 0 0 48 0M${x} ${y + 33}a24 7 0 0 0 48 0"/>
  </g>`;
}

export function librarySteps(captions: [string, string, string]): string[] {
  const one = box(captions[0], `
    ${fileIcon(16, 30, "DOCX", 1.5)}
    <path class="gi-arr" d="M72 68h40"/><path class="gi-arrh" d="M118 68l-6 -4v8z"/>
    <rect class="gi-pill" x="62" y="44" width="60" height="16" rx="8"/><text class="gi-t" x="92" y="55" font-size="8" text-anchor="middle">会议室</text>
    ${cylinder(140, 40, true)}
    <text class="gi-a" x="164" y="112" font-size="8" text-anchor="middle">Salle de réunion</text>`); // i18n-ignore 示意图里的示例文字固定为中文 → 法文
  const two = box(captions[1], `
    ${cylinder(16, 40)}
    <path class="gi-arr" d="M72 68h40"/><path class="gi-arrh" d="M118 68l-6 -4v8z"/>
    ${fileIcon(150, 30, "XLSX", 1.5)}
    <rect class="gi-pillok" x="58" y="44" width="70" height="16" rx="8"/><text class="gi-a" x="93" y="55" font-size="7.5" text-anchor="middle">Salle de réunion</text>
    <circle class="gi-okc" cx="196" cy="34" r="9"/><path class="gi-tick2" d="M191.5 34.3l3 3l5.5 -6"/>`);
  const rows = [["会议室", "Salle de réunion", true], ["办公室", "Bureau", false], ["档案室", "Archives", false]] as const; // i18n-ignore 示意图里的示例文字固定为中文 → 法文
  const three = box(captions[2], `<rect class="gi-win" x="1" y="1" width="238" height="134" rx="8"/>
    ${rows.map(([src, dst, pin], i) => {
      const y = 16 + i * 36;
      return `<rect class="${pin ? "gi-ringf" : "gi-row"}" x="12" y="${y}" width="216" height="28" rx="5"/>
        <text class="gi-tb" x="22" y="${y + 18}" font-size="9">${src}</text>
        <path class="gi-arr" d="M70 ${y + 14}h14"/><path class="gi-arrh" d="M88 ${y + 14}l-5 -3v6z"/>
        <text class="gi-a" x="96" y="${y + 18}" font-size="9">${dst}</text>
        ${pin ? `<path class="gi-pin" d="M209 ${y + 7}l6 6l-2.5 1l-3.5 3.5l.5 3l-1.5 1.5l-3 -3l-4 4l-.8 -.8l4 -4l-3 -3l1.5 -1.5l3 .5l3.5 -3.5z"/>` : ""}`;
    }).join("")}`);
  return [one, two, three];
}

// ---------------------------------------------------------------------------
// 扩展：打开或添加文件类型 → 侧栏出现新页 → 和 Word 一样用
// ---------------------------------------------------------------------------

export function extensionSteps(labels: { tab: string; add: string; types: string[] }, captions: [string, string, string]): string[] {
  const tabW = Math.min(90, textWidth(labels.tab, 8.5) + 14);
  const addW = Math.min(120, textWidth(labels.add, 8) + 30);
  const one = box(captions[0], `<rect class="gi-win" x="1" y="1" width="238" height="134" rx="8"/>
    ${fitText(14 + tabW / 2, 20, labels.tab, 8.5, tabW - 8, "gi-a", "middle")}
    <path class="gi-tabline" d="M12 26h${tabW}"/><path class="gi-thin" d="M12 26.5h216"/>
    ${labels.types.slice(0, 4).map((name, i) => {
      const y = 34 + i * 18;
      const on = i < 3;
      return `<rect class="gi-row" x="12" y="${y}" width="216" height="14" rx="3"/>
        ${fitText(20, y + 10, name, 8, 120, "gi-t")}
        <rect class="gi-sw${on ? "" : " off"}" x="204" y="${y + 3}" width="16" height="8" rx="4"/>
        <circle class="gi-knob" cx="${on ? 216 : 208}" cy="${y + 7}" r="3"/>`;
    }).join("")}
    <rect class="gi-go" x="12" y="110" width="${addW}" height="16" rx="4"/>
    <path class="gi-plus" d="M20 118h6M23 115v6"/>
    ${fitText(32, 121, labels.add, 8, addW - 24, "gi-gotext")}
    <rect class="gi-ring" x="8" y="106" width="${addW + 8}" height="24" rx="6"/>`);
  const sideNames = ["Excel", "Word", labels.types[2] ?? "PPT", "PDF", "CAD"];
  const two = box(captions[1], `<rect class="gi-win" x="1" y="1" width="238" height="134" rx="8"/>
    <path class="gi-side" d="M9 1.5h79v133h-79a8 8 0 0 1 -8 -8v-117a8 8 0 0 1 8 -8z"/>
    ${sideNames.map((name, i) => {
      const y = 14 + i * 20;
      const on = i === 2;
      return `${on ? `<rect class="gi-ringf" x="6" y="${y - 3}" width="78" height="17" rx="4"/>` : ""}
        <rect class="${on ? "gi-hlbar" : "gi-bar"}" x="12" y="${y + 3}" width="8" height="6" rx="1.5"/>
        ${fitText(25, y + 9, name, 8, 56, on ? "gi-tb" : "gi-t")}`;
    }).join("")}
    ${fileRows(false).replace(/x="52"/g, 'x="100"').replace(/x="65"/g, 'x="113"')}`);
  const three = stepWindows("PPTX", 2, [captions[2], captions[2], captions[2]])[0];
  return [one, two, three];
}

export { svg };

// ---------------------------------------------------------------------------
// 我的规则：五种类型各一张「原文 → 结果」小图（maple 12-05：一项配一张图，一看就懂）
// ---------------------------------------------------------------------------

const KB = "0 0 200 112";
const kbox = (label: string, inner: string): string =>
  `<svg class="g-ill g-kind-ill" viewBox="${KB}" role="img" aria-label="${escapeAttr(label)}">${inner}</svg>`;
const down = `<path class="gi-arr" d="M100 43v14"/><path class="gi-arrh" d="M100 62l-4 -6h8z"/>`;
const srcBox = `<rect class="gi-field" x="14" y="10" width="172" height="28" rx="5"/>`;
const outBox = (cls = "gi-ok") => `<rect class="${cls}" x="14" y="68" width="172" height="34" rx="5"/>`;
const lock = (x: number, y: number) =>
  `<g transform="translate(${x} ${y})"><rect class="gi-lock" x="0" y="5" width="11" height="9" rx="2"/><path class="gi-l" d="M2.5 5V3.2a3 3 0 0 1 6 0V5" style="stroke:var(--ink-2);stroke-width:1.3"/></g>`;
const flag = (x: number, y: number, text: string, struck: boolean): string => {
  const w = Math.min(70, textWidthPublic(text, 7.5) + 14);
  return `<g transform="translate(${x} ${y})"><rect class="${struck ? "gi-flagoff" : "gi-flag"}" x="0" y="0" width="${w}" height="14" rx="7"/>
    <text class="${struck ? "gi-flagofft" : "gi-flagt"}" x="${w / 2}" y="10" font-size="7.5" text-anchor="middle">${escapeAttr(text)}</text>
    ${struck ? `<path class="gi-strike" d="M3 7H${w - 3}"/>` : ""}</g>`;
};

function textWidthPublic(text: string, size: number): number {
  return [...text].reduce((sum, ch) => sum + (/[⺀-￿]/.test(ch) ? size : size * 0.56), 0);
}

/** kind：keep / protect / require / check / exempt。labels：图里要跟着界面语言的几个词。 */
export function ruleKindArt(kind: string, labels: { note: string; review: string; name: string }): string {
  const name = labels.name;
  if (kind === "keep") {
    return kbox(name, `${srcBox}<rect class="gi-hit" x="58" y="15" width="84" height="18" rx="4"/>
      <text class="gi-code" x="100" y="28" font-size="10" text-anchor="middle">KX-2041</text>${down}${outBox("gi-row")}
      <text class="gi-code" x="100" y="89" font-size="10" text-anchor="middle">KX-2041</text>${lock(150, 77)}`);
  }
  if (kind === "protect") {
    return kbox(name, `${srcBox}<text class="gi-tb" x="100" y="28" font-size="9.5" text-anchor="middle">更换 <tspan class="gi-mark">KX-2041</tspan> 密封圈</text>${down}${outBox()}
      <text class="gi-a" x="100" y="89" font-size="9.5" text-anchor="middle">Remplacer le joint <tspan class="gi-mark">KX-2041</tspan></text>`); // i18n-ignore 示意图里的示例文字固定为中文 → 法文
  }
  if (kind === "require") {
    const w = Math.min(104, textWidthPublic(labels.note, 7.5) + 16);
    return kbox(name, `${srcBox}<text class="gi-tb" x="24" y="28" font-size="9.5">设备名称</text>
      <g transform="translate(${186 - w - 4} 14)"><rect class="gi-note" x="0" y="0" width="${w}" height="20" rx="5"/>
      <path class="gi-note" d="M-5 10l5 -4v8z"/>${`<text class="gi-notet" x="${w / 2}" y="13.5" font-size="7.5" text-anchor="middle"${textWidthPublic(labels.note, 7.5) > w - 10 ? ` textLength="${w - 10}" lengthAdjust="spacingAndGlyphs"` : ""}>${escapeAttr(labels.note)}</text>`}</g>
      ${down}${outBox()}<text class="gi-a" x="100" y="89" font-size="9.5" text-anchor="middle">Nom de l'équipement</text>`); // i18n-ignore 示意图里的示例文字固定为中文 → 法文
  }
  if (kind === "check") {
    return kbox(name, `${srcBox}<text class="gi-tb" x="100" y="28" font-size="9.5" text-anchor="middle">防火门 → <tspan class="gi-code">coupe-feu</tspan></text>${down}
      <rect class="gi-ok" x="14" y="66" width="172" height="19" rx="4"/><text class="gi-a" x="22" y="79" font-size="8.5">porte coupe-feu</text>
      <circle class="gi-okc" cx="174" cy="75.5" r="6"/><path class="gi-tick2" d="M171 75.7l2 2l3.6 -4" style="stroke-width:1.4"/>
      <rect class="gi-row" x="14" y="89" width="172" height="19" rx="4"/><text class="gi-t" x="22" y="102" font-size="8.5">porte</text>
      ${flag(186 - Math.min(70, textWidthPublic(labels.review, 7.5) + 14) - 4, 91.5, labels.review, false)}`); // i18n-ignore 示意图里的示例文字固定为中文 → 法文
  }
  return kbox(name, `${srcBox}<text class="gi-tb" x="100" y="28" font-size="9.5" text-anchor="middle">ACME 有限公司</text>${down}${outBox()}
    <text class="gi-a" x="24" y="89" font-size="9.5">ACME SARL</text>
    ${flag(186 - Math.min(70, textWidthPublic(labels.review, 7.5) + 14) - 8, 78, labels.review, true)}`); // i18n-ignore 示意图里的示例文字固定为中文 → 法文
}

// ---------------------------------------------------------------------------
// 小图标（规则怎么生效、记忆库默认、扩展已内置）：64×64，一项一个
// ---------------------------------------------------------------------------

export function smallIcon(name: string): string {
  const body: Record<string, string> = {
    empty: `<rect class="gi-win" x="10" y="12" width="44" height="40" rx="5"/><path class="gi-thin" d="M16 24h32M16 34h32M16 44h32" style="stroke-dasharray:3 3"/><circle class="gi-go" cx="50" cy="50" r="9"/><path class="gi-plus" d="M46 50h8M50 46v8"/>`,
    laptop: `<rect class="gi-win" x="12" y="14" width="40" height="27" rx="3"/><rect class="gi-ringf" x="16" y="18" width="32" height="19" rx="2"/><path class="gi-wall" d="M6 46h52" style="stroke-width:3;stroke-linecap:round"/>${lock(26.5, 20)}`,
    pack: `<path class="gi-db" d="M12 22l20 -9l20 9v22l-20 9l-20 -9z"/><path class="gi-thin" d="M12 22l20 9l20 -9M32 31v22"/><rect class="gi-sw off" x="36" y="44" width="20" height="11" rx="5.5"/><circle class="gi-knob" cx="41.5" cy="49.5" r="4"/>`,
    panel: `<rect class="gi-win" x="10" y="8" width="44" height="48" rx="5"/><rect class="gi-bar" x="16" y="16" width="22" height="4" rx="2"/><rect class="gi-ringf" x="15" y="26" width="34" height="16" rx="4"/><rect class="gi-sw" x="34" y="30" width="12" height="8" rx="4"/><circle class="gi-knob" cx="42" cy="34" r="2.6"/><rect class="gi-bar" x="19" y="32" width="11" height="4" rx="2"/><rect class="gi-go" x="16" y="46" width="32" height="6" rx="3"/>`,
    save: cylinder(8, 6, true),
    reuse: `<path class="gi-arr" d="M14 32a18 18 0 0 1 32 -11" style="stroke:var(--accent);stroke-width:2.4"/><path class="gi-arrh" d="M50 18l-1 10l-8 -5z" style="fill:var(--accent)"/><path class="gi-arr" d="M50 32a18 18 0 0 1 -32 11" style="stroke:var(--accent);stroke-width:2.4"/><path class="gi-arrh" d="M14 46l1 -10l8 5z" style="fill:var(--accent)"/>`,
    pin: `<rect class="gi-ringf" x="8" y="18" width="48" height="28" rx="6"/><path class="gi-pin" d="M38 22l8 8l-3.4 1.3l-4.6 4.6l.7 4l-2 2l-4 -4l-5.4 5.4l-1 -1l5.4 -5.4l-4 -4l2 -2l4 .7l4.6 -4.6z"/>`,
    mixed: `<rect class="gi-row" x="8" y="18" width="48" height="28" rx="6"/><text class="gi-t" x="14" y="36" font-size="9">中 En</text><circle class="gi-flagoff" cx="48" cy="22" r="8"/><path class="gi-strike" d="M43 22h10"/>`, // i18n-ignore 示意图里的示例文字
    file: `${fileIcon(17, 12, "PPTX", 1)}`,
    plug: `<rect class="gi-win" x="14" y="16" width="36" height="32" rx="6"/><path class="gi-wall" d="M24 16v-7M40 16v-7M32 48v8" style="stroke-linecap:round"/><circle class="gi-okc" cx="32" cy="32" r="7"/><path class="gi-tick2" d="M28.5 32.3l2.4 2.4l4.4 -5"/>`,
    agent: `<rect class="gi-ringf" x="12" y="18" width="40" height="30" rx="9"/><circle class="gi-go" cx="25" cy="32" r="3.4"/><circle class="gi-go" cx="39" cy="32" r="3.4"/><path class="gi-wall" d="M32 18v-8" style="stroke-linecap:round;stroke-width:2"/><circle class="gi-go" cx="32" cy="9" r="3"/>`,
  };
  return `<svg class="g-ico" viewBox="0 0 64 64" aria-hidden="true">${body[name] ?? ""}</svg>`;
}

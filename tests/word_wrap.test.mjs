// node tests/word_wrap.test.mjs —— 界面中文按词换行（ui/src/word-wrap.ts）。
//
// 1. phraseChunks：只在词与词之间切，守住行首行尾禁则（标点不放行首、开括号不放行尾、
//    「的」「了」跟着前一个词、数字连着后面的量词）。纯 Node 跑。
// 2. 真浏览器（有 Playwright + Chromium 时）：把真源码去掉类型后当 ES 模块载进页面，断言
//    - 窄框里「程序自动」不会被拆到两行；textContent 读出来和原文一样；
//    - 代码改字（textContent、nodeValue）后旧的切段收回、按新字重切；
//    - morph.ts 原地更新前把切开的节点并回原样，更新后的字正确、不重复。

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire, stripTypeScriptTypes } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { phraseChunks } from "../ui/src/word-wrap.ts";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

const cases = [
  ["某一页用不了这种方式时，程序自动换一种，完成后单独列出。", ["某一", "页", "用", "不了", "这种", "方式", "时，", "程序", "自动", "换", "一种，", "完成后", "单独", "列出。"]],
  ["PDF 与图片的「重新排版」", ["PDF 与", "图片的", "「重新", "排版」"]],
  ["共7项", ["共", "7项"]],
  ["Translator", ["Translator"]],
  ["Excel 表格", ["Excel 表格"]],
  // 分词词典会切开的界面常用词整个不拆（KEEP_WORDS），「未」「已」跟着后一个词。
  ["单元格外内容", ["单元格外", "内容"]],
  ["文本单元格", ["文本", "单元格"]],
  ["未开始", ["未开始"]],
  ["已生成", ["已生成"]],
];
for (const [text, want] of cases) {
  const got = phraseChunks(text);
  assert.equal(got.join(""), text, "切开后拼回去和原文一样");
  assert.deepEqual(got, want, text);
}
for (const text of ["支持 .pdf .png，也可以拖入整个文件夹。", "（可选）将「译文」放在原文上方：", "完成了吗？好的！"]) {
  const chunks = phraseChunks(text);
  assert.equal(chunks.join(""), text);
  for (const chunk of chunks.slice(1)) assert.ok(!/^[，。、；：？！）」』》”’…]/u.test(chunk), `标点不放行首：${chunks.join("|")}`);
  for (const chunk of chunks.slice(0, -1)) assert.ok(!/[（「『《“‘]$/u.test(chunk), `开括号不放行尾：${chunks.join("|")}`);
  for (const chunk of chunks.slice(1)) assert.ok(!/^[的了吗]/u.test(chunk), `「的」「了」跟着前一个词：${chunks.join("|")}`);
}
console.log("word-wrap phraseChunks: ok");

// WORD_WRAP_BROWSER=webkit：在 WebKit（macOS 上的 WKWebView 同一内核）上跑同一套断言。
const BROWSER = process.env.WORD_WRAP_BROWSER || "chromium";
let engine;
try {
  engine = createRequire(path.join(ROOT, "ui", "package.json"))("playwright")[BROWSER];
} catch {
  console.log("word-wrap DOM: 没有 Playwright，跳过真浏览器部分");
  process.exit(0);
}

const source = (file) => stripTypeScriptTypes(readFileSync(path.join(ROOT, "ui", "src", file), "utf8"));
const browser = await engine.launch();
try {
  const page = await browser.newPage();
  await page.route("http://wrap.test/**", (route) => {
    const file = new URL(route.request().url()).pathname.slice(1);
    if (file === "") {
      return route.fulfill({
        contentType: "text/html",
        body: `<!doctype html><html lang="zh-CN"><head><style>
          body { font: 14px/1.5 sans-serif; word-break: keep-all; overflow-wrap: break-word; }
          #box { width: 260px; }
        </style></head><body><div id="box"></div></body></html>`,
      });
    }
    // 模块按无扩展名的路径载入（和 morph.ts 里的 "./word-wrap" 同一个地址，共用一份模块状态）。
    return route.fulfill({ contentType: "text/javascript", body: source(`${file}.ts`) });
  });
  await page.goto("http://wrap.test/");
  await page.addScriptTag({ type: "module", content: `
    import { installWordWrap } from "/word-wrap";
    import { morphChildren } from "/morph";
    installWordWrap();
    window.morphChildren = morphChildren;
    window.ready = true;
  ` });
  await page.waitForFunction(() => window.ready);
  const lines = async () => page.evaluate(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
    const box = document.getElementById("box");
    const range = document.createRange();
    const out = [];
    let top = null;
    for (const node of [...box.childNodes].flatMap((n) => n.nodeType === 3 ? [n] : [...n.childNodes].filter((c) => c.nodeType === 3))) {
      for (let i = 0; i < node.nodeValue.length; i += 1) {
        range.setStart(node, i);
        range.setEnd(node, i + 1);
        const rect = range.getClientRects()[0];
        if (!rect) continue;
        if (top === null || rect.top > top + rect.height / 2) { out.push(""); top = rect.top; }
        out[out.length - 1] += node.nodeValue[i];
      }
    }
    return { lines: out, text: box.textContent, wbr: box.querySelectorAll("wbr").length };
  });

  const text = "某一页用不了这种方式时，程序自动换一种，完成后单独列出。";
  await page.evaluate((value) => { document.getElementById("box").textContent = value; }, text);
  let state = await lines();
  assert.equal(state.text, text, "textContent 和原文一样");
  assert.ok(state.wbr > 3, "插了 <wbr>");
  assert.ok(state.lines.length >= 2, `窄框要折行：${state.lines.join(" / ")}`);
  for (let i = 1; i < state.lines.length; i += 1) {
    const joint = state.lines[i - 1].slice(-1) + state.lines[i][0];
    assert.ok(!["程序", "序自", "自动", "动换", "一种", "完成", "成后", "单独", "列出"].some((word) => word === joint), `词中间断行：${state.lines.join(" / ")}`);
  }

  // 代码直接改文字节点的字：旧切段收回，按新字重切，不留旧字。
  await page.evaluate(() => { document.getElementById("box").firstChild.nodeValue = "完成后单独列出程序自动换一种"; });
  state = await lines();
  assert.equal(state.text, "完成后单独列出程序自动换一种", `nodeValue 改字后：${state.text}`);

  // morph 原地更新：先并回原样再比较，结果是新字、不重复。
  await page.evaluate(() => {
    const fresh = document.createElement("div");
    fresh.textContent = "程序会自动换一种方式，完成后单独列出。";
    window.morphChildren(document.getElementById("box"), fresh);
  });
  state = await lines();
  assert.equal(state.text, "程序会自动换一种方式，完成后单独列出。", `morph 后：${state.text}`);
  assert.ok(state.wbr > 2, "morph 后重新切开");
  // 同样的字再 morph 一次：字不变。
  await page.evaluate(() => {
    const fresh = document.createElement("div");
    fresh.textContent = "程序会自动换一种方式，完成后单独列出。";
    window.morphChildren(document.getElementById("box"), fresh);
  });
  state = await lines();
  assert.equal(state.text, "程序会自动换一种方式，完成后单独列出。");
  // 本来不换行的元素（white-space: nowrap，表头、状态徽章）里不插 <wbr>：
  // Chromium 在 nowrap 里也会在 <wbr> 处断行，「单元格外内容」被拆成三行。
  const nowrap = await page.evaluate(async () => {
    const box = document.getElementById("box");
    box.innerHTML = "";
    const th = document.createElement("span");
    th.style.whiteSpace = "nowrap";
    th.textContent = "单元格外内容";
    const normal = document.createElement("span");
    normal.textContent = "程序自动换一种";
    box.append(th, normal);
    await new Promise((resolve) => setTimeout(resolve, 0));
    return { th: th.querySelectorAll("wbr").length, normal: normal.querySelectorAll("wbr").length, text: th.textContent };
  });
  assert.equal(nowrap.th, 0, "nowrap 元素里不插 <wbr>");
  assert.ok(nowrap.normal > 0, "普通元素照常插");
  assert.equal(nowrap.text, "单元格外内容");
  console.log(`word-wrap DOM (${BROWSER}): ok`);
} finally {
  await browser.close();
}

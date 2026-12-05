#!/usr/bin/env node
/**
 * 界面总览图：把 scripts/ui_text_fit_check.mjs --all-shots 存下的每个画面拼成一张大图，
 * 发版前给人一眼扫完「所有页面和弹窗长什么样、风格是否一致」。
 *
 * 用法（仓库根目录）：
 *   node scripts/ui_overview.mjs --shots 截图目录 --out 总览图.png [--prefix zh_std_] [--columns 4]
 * 截图目录就是文字检查报告里的 shots/。一般不用单独跑，scripts/pre_release_check.py 会调它。
 * 要让某个新画面出现在总览图里，把它加进 ui_text_fit_check.mjs 走过的画面即可。
 */
import { createRequire } from "node:module";
import { readdirSync, readFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(path.join(ROOT, "ui", "package.json"));
const { chromium } = require("playwright");

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const index = args.indexOf(`--${name}`);
  return index >= 0 && args[index + 1] ? args[index + 1] : fallback;
};
const SHOTS = path.resolve(opt("shots", ""));
const OUT = path.resolve(opt("out", "ui-overview.png"));
const PREFIX = opt("prefix", "zh_std_");
const COLUMNS = Number(opt("columns", "4"));

const escapeHtml = (text) => text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const files = readdirSync(SHOTS).filter((name) => name.startsWith(PREFIX) && name.endsWith(".png")).sort();
if (!files.length) {
  console.error(`${SHOTS} 里没有 ${PREFIX}*.png。先跑 node scripts/ui_text_fit_check.mjs --all-shots。`);
  process.exit(2);
}

const cards = files.map((name) => {
  const label = name.slice(PREFIX.length, -4).replace(/^\d+_/, "").replace(/_/g, " ");
  const data = readFileSync(path.join(SHOTS, name)).toString("base64");
  return `<figure><img src="data:image/png;base64,${data}"><figcaption>${escapeHtml(label)}</figcaption></figure>`;
});

const html = `<!doctype html><meta charset="utf-8"><style>
  body { margin: 0; padding: 28px; background: #eef0f3; font: 15px/1.4 "Inter", "PingFang SC", "WenQuanYi Zen Hei", "Noto Sans CJK SC", sans-serif; color: #1c1f24; }
  h1 { margin: 0 0 20px; font-size: 22px; font-weight: 600; }
  .grid { display: grid; grid-template-columns: repeat(${COLUMNS}, 1fr); gap: 18px; }
  figure { margin: 0; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,.12); }
  img { display: block; width: 100%; }
  figcaption { padding: 8px 12px; font-weight: 600; border-top: 1px solid #e3e6ea; }
</style><h1>界面总览（${files.length} 个画面）</h1><div class="grid">${cards.join("")}</div>`;

mkdirSync(path.dirname(OUT), { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 560 * COLUMNS + 56, height: 900 } });
await page.setContent(html, { waitUntil: "load" });
await page.screenshot({ path: OUT, fullPage: true });
await browser.close();
console.log(`总览图：${OUT}（${files.length} 个画面）`);

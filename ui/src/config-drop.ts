// 配置文件拖进窗口即导入（maple 2026-12-01）：拖到窗口任何位置（包括翻译文件的框）都行。
// 只按后缀认，不看文件名：五种配置各有自己的后缀；以前导出的 .json 没有专属后缀，交给后端按内容认。
// 认出来以后跳到这种配置的导入按钮所在的页面，弹和按钮导入完全相同的预览，确认了才写入。
// 一次拖进几个配置文件就逐个弹预览，上一个关掉再弹下一个。同时拖进来的翻译文件照常分配（drop-dispatch.ts）。

import { currentView, navigate, type ViewId, type ViewParams } from "./router";
import { showToast } from "./components";
import { t } from "./i18n";
import type { JsonObject } from "./views/workspace-util";
import { NOT_LEAVING } from "./motion";

/** 后缀 → 内容类型。后端 core/config_file_detect.py 有同一张表（tests/test_config_file_detect.py 比对两边）。 */
export const CONFIG_SUFFIX_KINDS: Record<string, ConfigKind> = {
  xltcfg: "model",
  xltparams: "document",
  xltprompt: "document",
  xltmem: "tm_full",
  xltpair: "tm_pair",
  xltrules: "rules",
};

type ConfigKind = "model" | "document" | "tm_full" | "tm_pair" | "rules";

interface ConfigFileInfo {
  path: string;
  name: string;
  suffix: string;
  kind: ConfigKind | "";
  expected: ConfigKind | "";
  error: "" | "not_config" | "mismatch" | "unreadable" | "too_large";
  payload: JsonObject | null;
}

function suffixOf(path: string): string {
  const name = path.split(/[\\/]/).pop() ?? "";
  const dot = name.lastIndexOf(".");
  return dot > 0 ? name.slice(dot + 1).toLowerCase() : "";
}

function baseName(path: string): string {
  return path.split(/[\\/]/).pop() ?? path;
}

/**
 * 从拖入的路径里挑出配置文件。.json 只在没有哪种翻译类型认它时才算（交给后端按内容认，
 * 认不出就说「不是 Translator 的配置文件」）；扩展类型认 .json 时它照旧去翻译。
 */
export function splitConfigPaths(paths: string[], jsonIsTranslatable: boolean): { configs: string[]; rest: string[] } {
  const configs: string[] = [];
  const rest: string[] = [];
  for (const path of paths) {
    const suffix = suffixOf(path);
    if (suffix in CONFIG_SUFFIX_KINDS || (suffix === "json" && !jsonIsTranslatable)) configs.push(path);
    else rest.push(path);
  }
  return { configs, rest };
}

function kindLabel(kind: ConfigKind | ""): string {
  switch (kind) {
    case "model": return t("模型配置");
    case "document": return t("翻译参数或提示词");
    case "tm_full": return t("完整记忆库备份");
    case "tm_pair": return t("记忆库（单个语言对）");
    case "rules": return t("规则包");
    default: return t("未知内容");
  }
}

function problemMessage(item: ConfigFileInfo): string {
  switch (item.error) {
    case "mismatch":
      return t("「{0}」的后缀表示{1}，但文件内容是{2}，没有导入。", item.name, kindLabel(item.expected), kindLabel(item.kind));
    case "unreadable":
      return t("「{0}」无法读取，文件可能已损坏，没有导入。", item.name);
    default:
      return t("「{0}」不是 Translator 的配置文件，没有导入。", item.name);
  }
}

/** 弹窗（包括预览之后接着弹的确认、报错弹窗）全部关掉时返回。 */
function whenModalsClosed(): Promise<void> {
  return new Promise((resolve) => {
    const open = () => document.querySelector(`.overlay${NOT_LEAVING}`) !== null;
    if (!open()) {
      resolve();
      return;
    }
    const observer = new MutationObserver(() => {
      if (open()) return;
      observer.disconnect();
      resolve();
    });
    observer.observe(document.body, { childList: true });
  });
}

/** 到这种配置的导入按钮所在的页面；已经在那一页就不重新挂载。 */
function goTo(id: ViewId, params: ViewParams = {}): void {
  const here = currentView();
  if (here?.id === id && Object.entries(params).every(([key, value]) => here.params?.[key] === value)) return;
  navigate(id, params);
}

async function openPreview(item: ConfigFileInfo & { payload: JsonObject }): Promise<void> {
  const { name, payload } = item;
  if (item.kind === "model" || item.kind === "document") {
    const settings = await import("./views/settings");
    const models = await import("./views/settings-models");
    goTo("settings", { page: item.kind === "model" ? "models" : "params" });
    const failure = item.kind === "model" ? t("模型配置导入预览失败") : t("文档翻译配置导入预览失败");
    try {
      await settings.ensureConnected();
      if (item.kind === "model") await models.previewModelConfigImport(name, payload);
      else await models.previewDocumentConfigImport(name, payload);
    } catch (error) {
      showToast({ message: `${failure}${t("：")}${error instanceof Error ? error.message : String(error)}`, error: true });
    }
    return;
  }
  if (item.kind === "rules") {
    const rules = await import("./views/rules");
    goTo("rules");
    try {
      await rules.previewRulesImport(name, payload);
    } catch (error) {
      showToast({ message: t("无法读取导入文件：{0}", error instanceof Error ? error.message : String(error)), error: true });
    }
    return;
  }
  const library = await import("./views/library");
  goTo("library");
  try {
    await library.whenLibraryLoaded();
    library.previewOwnTmImport(name, payload);
  } catch (error) {
    showToast({ message: t("无法读取导入文件：{0}", error instanceof Error ? error.message : String(error)), error: true });
  }
}

/**
 * 逐个读出拖入的配置文件并弹导入预览；返回时所有预览都已关掉。
 * 返回有没有弹过预览（弹过就换了页面），好让调用方决定翻译文件分完后停在哪里。
 */
export async function importDroppedConfigs(paths: string[]): Promise<boolean> {
  let items: ConfigFileInfo[];
  try {
    const { getClient } = await import("./views/workspace");
    const client = await getClient();
    items = (await client.request<{ items: ConfigFileInfo[] }>("/api/config-files/inspect", {
      method: "POST",
      body: JSON.stringify({ paths }),
    })).items;
  } catch (error) {
    const names = paths.slice(0, 3).map(baseName).join("、");
    showToast({ message: t("无法读取拖入的配置文件 {0}：{1}", names, error instanceof Error ? error.message : String(error)), error: true });
    return false;
  }
  let previewed = false;
  for (const item of items) {
    if (item.error || !item.payload || !item.kind) {
      showToast({ message: problemMessage(item), error: true, duration: 6000 });
      continue;
    }
    await openPreview({ ...item, payload: item.payload });
    previewed = true;
    await whenModalsClosed();
  }
  return previewed;
}

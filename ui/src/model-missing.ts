// 还没连文本翻译模型时的「还差一步：连接翻译模型」：首页「已就绪」一栏和各翻译页顶部说同一句话、给同一个按钮。
//
// 判断和顶栏药丸用同一份角色表（model-pill.ts 缓存的 /api/models/roles）：文本翻译这一用途没填模型名就算没连。
// 角色表还没取到时不算缺（不闪一下再消失）。拿到或改了角色表时发 MODEL_ROLES_EVENT，页面据此重画。

import { createButton } from "./components";
import { icon } from "./icons";
import { t } from "./i18n";
import { navigate } from "./router";

/** model-pill.ts 每次拿到角色表都发一次。 */
export const MODEL_ROLES_EVENT = "translator:model-roles";

let translationModel: string | null = null;

/** model-pill.ts 拿到角色表时调用。 */
export function noteModelRoles(roles: Record<string, unknown> | null | undefined): void {
  if (!roles) return;
  const role = roles.translation as { model?: unknown } | undefined;
  translationModel = String(role?.model ?? "").trim();
  window.dispatchEvent(new Event(MODEL_ROLES_EVENT));
}

/** 文本翻译模型确定没连（角色表已取到、没填模型名）。 */
export function textModelMissing(): boolean {
  return translationModel === "";
}

/** 订阅角色表变化，返回取消订阅函数。 */
export function onModelRoles(listener: () => void): () => void {
  window.addEventListener(MODEL_ROLES_EVENT, listener);
  return () => window.removeEventListener(MODEL_ROLES_EVENT, listener);
}

export function goConnectModel(): void {
  navigate("settings", { page: "models", role: "translation" });
}

/** 「还差一步」横幅（.banner.warn）：标题、一句后果、「连接模型」按钮。没缺模型时返回 null。 */
export function buildConnectModelBanner(withTitle = true): HTMLElement | null {
  if (!textModelMissing()) return null;
  const banner = document.createElement("div");
  banner.className = "banner warn model-missing";
  banner.append(icon("warn", { className: "ico" }));
  const tx = document.createElement("div");
  tx.className = "tx";
  if (withTitle) {
    const title = document.createElement("div");
    title.className = "tt";
    title.textContent = t("还差一步：连接翻译模型");
    tx.append(title);
  }
  const body = document.createElement("div");
  body.className = "bd";
  body.textContent = t("连上文本翻译模型就能开始翻译。现在拖进文件也只能读取，不能开始。");
  tx.append(body);
  banner.append(tx, createButton({ label: t("连接模型"), onClick: goConnectModel }));
  return banner;
}

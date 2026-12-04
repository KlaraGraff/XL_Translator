// 翻译页右栏「我的规则」一格（工作包 6.1）：已启用 N 条 · 本次使用 开关 · 管理 ↗。
// 「本次使用」只管这次运行的应用（user-rules.ts），开始翻译时作为 use_user_rules 发给后端。

import { createSwitch } from "../components";
import { t, fmtNum } from "../i18n";
import { navigate } from "../router";
import { activeRuleCount, rulesSnapshot, rulesUsedThisRun, setRulesUsedThisRun } from "../user-rules";

/** 功能可用（内部开关打开）时返回这一格，否则 null。 */
export function buildUserRulesField(active: boolean, onChange: () => void): HTMLElement | null {
  const view = rulesSnapshot();
  if (!view?.available) return null;
  const field = document.createElement("div");
  field.className = "field mr-field";
  const label = document.createElement("label");
  label.textContent = t("我的规则");
  const link = document.createElement("span");
  link.className = "linklike field-link";
  link.textContent = t("管理 ↗");
  link.addEventListener("click", () => navigate("rules"));
  label.append(link);
  const box = document.createElement("div");
  box.className = "mr-box";
  const count = document.createElement("span");
  count.textContent = view.enabled_count ? t("已启用 {0} 条", fmtNum(view.enabled_count)) : t("未启用规则");
  const spacer = document.createElement("span");
  spacer.className = "sp";
  const switchLabel = document.createElement("span");
  switchLabel.className = "lb2";
  switchLabel.textContent = t("本次使用");
  const toggle = createSwitch({
    checked: rulesUsedThisRun(),
    disabled: active || !view.enabled_count,
    onChange: (checked) => {
      setRulesUsedThisRun(checked);
      onChange();
    },
  });
  toggle.setAttribute("aria-label", t("本次使用我的规则"));
  box.append(count, spacer, switchLabel, toggle);
  field.append(label, box);
  return field;
}

/** 配方句末尾的「我的规则 N 条」；不用时为空。 */
export function userRulesRecipePart(): string {
  const count = activeRuleCount();
  return count ? t("我的规则 {0} 条", fmtNum(count)) : "";
}

/** 开始翻译的请求里带上「本次使用」。 */
export function userRulesPayload(): { use_user_rules: boolean } {
  return { use_user_rules: rulesUsedThisRun() };
}

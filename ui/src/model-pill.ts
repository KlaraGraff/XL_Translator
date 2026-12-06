// 顶栏右侧「当前模型」药丸的数据来源。
//
// setModelPill() 以前没有任何调用方，药丸从启动到关闭一直停在「未连接模型」——
// 连接测通了也不会变。药丸读的是翻译角色的生效配置：它就是文档翻译真正会拨的
// 那一路，和设置页详情卡看到的是同一份 /api/models/roles 数据。

//
// 有任务在跑时（2026-12-01 maple 选的方案一）药丸改说「正在用的模型」：所有运行中任务
// 实际在用的模型按用途汇总，一个就写名字，多个写「主模型 +N」，点开是按用途分行的小面板
// （running-models.ts）。没有任务时照旧按所在页面显示。

import { ApiClient } from "./api-client";
import { modelPillElement, setModelPill } from "./shell";
import { currentView, navigate, onNavigate, type ViewId } from "./router";
import { t } from "./i18n";
import { noteModelRoles } from "./model-missing";
import {
  type RunningTaskModels,
  refreshRunningModelsPanel,
  runningPillSummary,
  summarizeRunningModels,
  toggleRunningModelsPanel,
} from "./running-models";

type RolePayload = {
  model?: unknown;
  mode?: unknown;
  availability_status?: unknown;
};

let client: ApiClient | null = null;
let connecting: Promise<ApiClient> | null = null;

// 药丸该显示哪个角色，看用户正站在哪个视图：PDF 与图片页翻译走的是 image 角色
// （后端 /api/models/roles 里就叫 "image"，实际拨的是 gpt-image-2 那一路，不是
// "pdf_translation"——那个名字只在模型配置导入/导出的档案 key 里用），Excel /
// Word 走的是 translation 角色。其余视图（设置、任务中心、记忆库、帮助）没有
// 自己的模型概念，沿用 translation，跟改之前的行为一样。
function roleKeyForView(id: ViewId | undefined): string {
  return id === "pdf" ? "image" : "translation";
}

// 角色表只在拿到时存一份，不是每次切视图都问后端要——applyModelPillFromRoles
// 本来就是「用已有数据刷新」这条路，缓存才对得上这个设计，也不会因为频繁切页面
// 打一堆没必要的请求。
let lastRoles: Record<string, unknown> | null | undefined = null;
let settingsRoleOverride: string | null = null;

async function getClient(): Promise<ApiClient> {
  if (client) return client;
  if (!connecting) {
    const instance = new ApiClient();
    connecting = instance
      .connect()
      .then(() => {
        client = instance;
        return instance;
      })
      .catch((error) => {
        connecting = null;
        throw error;
      });
  }
  return connecting;
}

let runningTasks: RunningTaskModels[] = [];

/** 任务登记册变了（tasks.ts 的 updateBadge）：传进所有运行中任务，重算药丸。 */
export function setRunningTaskModels(running: RunningTaskModels[]): void {
  runningTasks = running;
  renderModelPill();
}

/** 用缓存的角色表 + 当前视图重算一次药丸，不发请求。*/
function renderModelPill(): void {
  const rows = summarizeRunningModels(runningTasks);
  const summary = runningPillSummary(rows);
  if (summary) {
    setModelPill({
      label: summary.label,
      extra: summary.extra,
      // 换到备用连接的用途标橙；其余在跑就是连得上（绿）。
      tone: summary.switched ? "warn" : "ok",
      onClick: (pill) =>
        toggleRunningModelsPanel(pill, summarizeRunningModels(runningTasks), () =>
          navigate("settings", { page: "models", role: rows[0]?.role }),
        ),
    });
    refreshRunningModelsPanel(modelPillElement(), rows);
    return;
  }
  refreshRunningModelsPanel(null, rows);
  const roleKey = currentView()?.id === "settings" && settingsRoleOverride
    ? settingsRoleOverride
    : roleKeyForView(currentView()?.id);
  setModelPill({ ...modelRoleSummary(roleKey), role: roleKey });
}

/** 某个角色（translation / image）当前生效的模型和测试状态，按缓存的角色表算。
 *  顶栏药丸和「翻译」入口页的「已就绪」用同一份说法。 */
export function modelRoleSummary(roleKey: string): { label: string; tone: "ok" | "warn" | "idle" } {
  // 跟随另一用途时只借那边的服务商、地址和密钥，模型名是自己的（core/model_roles.py
  // resolve_effective_model_config），后端给这个角色的 model 已经是它真正会用的那个。
  // 以前顺着跟随关系去读被跟随用途的模型：记忆库清洗跟随文档翻译、另填了 gpt-6.1-sol，
  // 药丸却显示文档翻译的 gpt-6-luna。
  const role = (lastRoles?.[roleKey] ?? null) as RolePayload | null;
  const model = String(role?.model ?? "").trim();
  // 这个角色没配模型就老实说「未连接模型」，不能回退去显示别的角色——
  // 那正是徽章跟当前页面对不上的 bug 本身。
  if (!model) return { label: t("未连接模型"), tone: "idle" };
  const status = String(role?.availability_status ?? "").trim();
  const local = String(role?.mode ?? "") === "local";
  // 没测过就是没测过：绿点只给测通的那一刻，不能因为填了型号就假装连上了。
  const tone = status === "available" ? "ok" : status === "unavailable" ? "warn" : "idle";
  return { label: local ? t("本地 · {0}", model) : model, tone };
}

// 切视图时用缓存重算，不重新发请求。模块只会被 import 一次（ESM 单例），
// 这里订阅一次就够，不需要额外的「订过没」标记。
onNavigate(() => renderModelPill());

/** 用已经拿到的角色表刷新药丸，不再多发一次请求。设置页每次保存/测试后都会走这里。 */
export function applyModelPillFromRoles(roles: Record<string, unknown> | null | undefined): void {
  lastRoles = roles;
  renderModelPill();
  noteModelRoles(roles);
}

/** 主动拉一次角色表刷新药丸。启动时调用；拿不到就保持「未连接模型」，不弹错。 */
export async function refreshModelPill(): Promise<void> {
  try {
    const api = await getClient();
    const payload = await api.request<{ roles: Record<string, unknown> }>("/api/models/roles");
    applyModelPillFromRoles(payload.roles);
  } catch {
    // 有任务在跑时药丸说的是任务的模型，不看角色表，拿不到也不该被盖成「未连接模型」。
    if (runningTasks.length) renderModelPill();
    else setModelPill({ label: t("未连接模型"), tone: "idle" });
  }
}

/** Select the role represented by the pill while the settings model tabs are visible. */
export function setModelPillSettingsRole(role: string | null): void {
  settingsRoleOverride = role;
  renderModelPill();
}

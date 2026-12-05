// 动效开关与参数（V10.3「流光」）。时长、缓动与 styles/tokens.css 的 --t-* / --ease-* 同值；
// Web Animations API 拿不到 CSS 变量，所以这里各写一份，改的时候两处一起改。
//
// 系统打开「减弱动态效果」，或 <html data-motion="reduced">（设置页的「动效：减少」）时：
// 换页、错落浮现、位移、缩放、回弹一律不做；弹窗、弹出层、提示条只留不超过 120ms 的淡入淡出；
// 表示「正在进行」的转圈和来回滑动照常动（停了看着像卡死）。CSS 那一半见 app.css 的 .motion-reduced。

export const EASE_OUT = "cubic-bezier(.2, 0, 0, 1)";
export const EASE_IN = "cubic-bezier(.4, 0, 1, 1)";

const reducedQuery = typeof window !== "undefined" && typeof window.matchMedia === "function"
  ? window.matchMedia("(prefers-reduced-motion: reduce)")
  : null;

/** full = 完整动效；reduced = 减少动效（只留短淡入淡出和转圈）；none = 运行时不支持 element.animate。 */
export type MotionLevel = "full" | "reduced" | "none";

export function motionLevel(): MotionLevel {
  if (typeof Element.prototype.animate !== "function") return "none";
  if (document.documentElement.dataset.motion === "reduced" || reducedQuery?.matches) return "reduced";
  return "full";
}

/** 现在可以做完整动画吗：没开减少动效，并且这个运行时支持 element.animate（Safari 13.1 起）。 */
export function motionAllowed(): boolean {
  return motionLevel() === "full";
}

/**
 * <html class="motion-reduced"> 跟着「减少动效」走：系统设置和设置页的选项两个来源合成一个类，
 * app.css 只认这一个，不用把同一套规则在 @media 和 [data-motion] 下各写一遍。
 */
export function installReducedMotionSync(): void {
  const root = document.documentElement;
  const sync = () => root.classList.toggle("motion-reduced", root.dataset.motion === "reduced" || Boolean(reducedQuery?.matches));
  sync();
  if (reducedQuery) {
    if (typeof reducedQuery.addEventListener === "function") reducedQuery.addEventListener("change", sync);
    else reducedQuery.addListener?.(sync); // Safari 14 之前只有 addListener
  }
  if (typeof MutationObserver === "function") {
    new MutationObserver(sync).observe(root, { attributes: true, attributeFilter: ["data-motion"] });
  }
}

/** 同 tokens.css 的 --ease-spring：成功反馈（复制后的对勾）这类「弹出来」的小动作用它。 */
export const EASE_SPRING = "cubic-bezier(.3, 1.25, .5, 1)";
/** 同 tokens.css 的 --ease-snap：吸附到位的位移（分段控件滑块）用它，干脆、不回弹。 */
export const EASE_SNAP = "cubic-bezier(.2, .8, .2, 1)";
/** 同 tokens.css 的 --t-fast。 */
export const T_FAST = 120;
/** 同 tokens.css 的 --t-base。 */
export const T_BASE = 200;
/** 同 tokens.css 的 --t-page。 */
export const T_PAGE = 260;

/**
 * 页内换内容时新内容的进场：从下方几像素淡入。旧内容已经被同步换掉，这里只管新的。
 * "page" 与 router.ts 换页同参（设置页左栏换子页），"panel" 与「扩展」页换页签同参
 * （页签、用途卡这类页内切换）。减少动效时什么都不做。
 */
export function riseIn(targets: Element | Element[], level: "page" | "panel" = "panel"): Animation[] {
  if (!motionAllowed()) return [];
  const [distance, duration] = level === "page" ? [8, 240] : [6, 160];
  return (Array.isArray(targets) ? targets : [targets]).map((target) => target.animate(
    [{ opacity: 0, transform: `translateY(${distance}px)` }, { opacity: 1, transform: "none" }],
    { duration, easing: EASE_OUT },
  ));
}

let colorFadeTimer = 0;

/**
 * 换主题或配色：颜色在 --t-page 里过渡过去，不是一帧跳变。<html class="color-fade"> 只挂这一小会儿，
 * 期间 app.css 让所有元素只过渡颜色类属性（位移类的动画走 Web Animations，不受影响）。
 */
export function withColorFade(change: () => void): void {
  if (motionAllowed()) {
    const root = document.documentElement;
    root.classList.add("color-fade");
    window.clearTimeout(colorFadeTimer);
    colorFadeTimer = window.setTimeout(() => root.classList.remove("color-fade"), T_PAGE + 60);
  }
  change();
}

// ---------------------------------------------------------------------------
// 整块重画时不重播动画
// ---------------------------------------------------------------------------
// 各页刷新（轮询、事件流、改一个选项）大多是清空后整块重建。新节点上的 CSS 动画会从头播：
// 进场浮现再浮一次（任务页统计格每 4 秒闪一下），循环动画（呼吸点、流光条、骨架）
// 每重建一次就跳回第一帧，事件密的时候看着一抽一抽。下面两样分别管这两类。

const entrances = new Map<string, { identity: string; started: number }>();

/**
 * 进场动画只在「换了一样东西」时播。slot 是页面上的一个位置（如任务详情的统计格），identity 是
 * 此刻放在那儿的东西（如任务 id，进页时把挂载序号拼进去就能每次进页重播一次）。
 * 返回动画已经播了多少毫秒：0 表示刚开始；重画时还没播完，新节点用它接着播（负的 animation-delay）；
 * 已经播完返回 null，这次重画不该再播。
 */
export function entranceElapsed(slot: string, identity: string, totalMs: number): number | null {
  const now = performance.now();
  const seen = entrances.get(slot);
  if (!seen || seen.identity !== identity) {
    entrances.set(slot, { identity, started: now });
    return 0;
  }
  const elapsed = now - seen.started;
  return elapsed < totalMs ? elapsed : null;
}

/**
 * 让所有循环 CSS 动画都对齐到同一条时间线（startTime = 0）：重建出来的新节点接着旧节点的相位播，
 * 看不出被换过。各自的 animation-delay（错落）不受影响。MutationObserver 在本轮任务结束、
 * 下一帧绘制之前回调，新节点第一帧就已经对齐。
 * 不支持 getAnimations 的运行时（Safari 13.1 之前）什么都不做，动画照旧从头播。
 */
export function installLoopingAnimationSync(): void {
  if (typeof document.getAnimations !== "function" || typeof MutationObserver !== "function") return;
  new MutationObserver(() => {
    for (const animation of document.getAnimations()) {
      // 只管 CSS 的循环动画；Web Animations 播的过渡（换页、滑块）有自己的起点。
      // 暂停着的（animation-play-state: paused，如换页快照）不碰：设了起点会让它重新跑起来。
      if (!("animationName" in animation) || animation.startTime === 0 || animation.playState === "paused") continue;
      const iterations = animation.effect?.getTiming().iterations;
      if (iterations === Infinity) animation.startTime = 0;
    }
  }).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });
}

// ---------------------------------------------------------------------------
// 退场：播完再移除
// ---------------------------------------------------------------------------
// 弹窗、弹出层、提示气泡、提示条以前一律 node.remove()，出现有动画、消失是一帧没了，看着生硬。
// 现在都走 leaveAndRemove：退场比进场短（约六七成），先慢后快；播的这一小会儿 pointer-events: none、
// 打上 data-leaving，下面的页面立刻能点，查「现在开着哪个弹出层」的代码要排除 [data-leaving]。

/** 退场时长，同 tokens.css 的 --t-out-*。 */
export const LEAVE_MS = { modal: 140, popover: 100, toast: 160, tip: 80, fade: 120 } as const;
export type LeaveKind = keyof typeof LEAVE_MS;

/** 减少动效时淡入淡出的上限。 */
const REDUCED_FADE_MAX = 120;

/** 这个节点正在播退场、马上就会被移除。 */
export function isLeaving(node: Element | null | undefined): boolean {
  return node instanceof HTMLElement && node.dataset.leaving === "true";
}

/** 选择器后面接上它，就只数还没在退场的那些：`.overlay${NOT_LEAVING}`。 */
export const NOT_LEAVING = ":not([data-leaving])";

export interface LeaveOptions {
  /** 弹窗：一起缩到 98% 的窗体（node 是遮罩）。 */
  inner?: HTMLElement | null;
  /** 提示条：移除后同一栈里下面的提示条平滑补位，不猛地跳上去。 */
  reflow?: boolean;
  /** 真正移除以后（焦点归还之类的事放这里会太晚，一般不需要）。 */
  onRemoved?: () => void;
}

function currentOpacity(node: HTMLElement): number {
  const value = Number.parseFloat(getComputedStyle(node).opacity);
  return Number.isFinite(value) ? value : 1;
}

/**
 * 播退场再移除。已经在退场的、已经不在页面上的直接忽略；不支持 element.animate 时立即移除。
 * 弹出层朝它弹出来的方向收回（向下弹出的往上收，向上弹出的往下收），提示条往上收，
 * 弹窗窗体缩到 98%，气泡只淡出。减少动效时一律只淡出，最长 120ms。
 */
export function leaveAndRemove(node: HTMLElement, kind: LeaveKind, options: LeaveOptions = {}): void {
  if (!node.isConnected || isLeaving(node)) return;
  const level = motionLevel();
  let done = false;
  const finish = () => {
    if (done) return;
    done = true;
    const siblings = options.reflow ? reflowSnapshot(node) : null;
    node.remove();
    siblings?.();
    options.onRemoved?.();
  };
  if (level === "none") {
    finish();
    return;
  }
  node.dataset.leaving = "true";
  node.style.pointerEvents = "none";
  // 焦点不能留在正在退场的浮层里：以前 remove() 会立刻丢掉焦点，现在节点还要在页面上待 100–160ms，
  // 焦点留在里面的按钮上，这段时间再按一次回车就会把同一个操作再执行一遍。
  const focused = document.activeElement;
  if (focused instanceof HTMLElement && node.contains(focused)) focused.blur();
  node.setAttribute("aria-hidden", "true");
  const full = level === "full";
  const duration = full ? LEAVE_MS[kind] : Math.min(LEAVE_MS[kind], REDUCED_FADE_MAX);
  const timing: KeyframeAnimationOptions = { duration, easing: EASE_IN, fill: "forwards" };
  const from = currentOpacity(node);
  let shift = "none";
  if (full && kind === "popover") shift = node.dataset.placement === "above" ? "translateY(3px)" : "translateY(-3px)";
  else if (full && kind === "toast") shift = "translateY(-6px)";
  const main = node.animate([{ opacity: from, transform: "none" }, { opacity: 0, transform: shift }], timing);
  if (full && options.inner) {
    options.inner.animate([{ transform: "none" }, { transform: "scale(.98)" }], timing);
  }
  main.finished.then(finish, finish);
  // 窗口在后台时动画可能一直不结束：兜底按时移除，不留一个看不见又挡不住点的空壳。
  window.setTimeout(finish, duration + 120);
}

/** 记下同一父级里排在 node 后面的兄弟的位置；node 移除后让它们从旧位置滑到新位置（FLIP）。 */
function reflowSnapshot(node: HTMLElement): (() => void) | null {
  if (!motionAllowed()) return null;
  const after: HTMLElement[] = [];
  for (let next = node.nextElementSibling; next; next = next.nextElementSibling) {
    if (next instanceof HTMLElement && !isLeaving(next)) after.push(next);
  }
  if (after.length === 0) return null;
  const before = after.map((item) => item.getBoundingClientRect().top);
  return () => {
    after.forEach((item, index) => {
      const delta = before[index] - item.getBoundingClientRect().top;
      if (Math.abs(delta) < 1) return;
      item.animate([{ transform: `translateY(${delta}px)` }, { transform: "none" }], { duration: LEAVE_MS.toast, easing: EASE_OUT });
    });
  };
}

/**
 * 弹窗进场的 JS 版本（遮罩淡入 + 窗体从 97% 上移 6px 淡入），给不走 .overlay / .modal 这套
 * CSS 的弹窗用（如 Ctrl+K）。走 .overlay / .modal 的已经由 app.css 播，不用再调。
 */
export function modalEnter(overlay: HTMLElement, box: HTMLElement | null): void {
  const level = motionLevel();
  if (level === "none") return;
  const duration = level === "full" ? T_BASE : Math.min(T_BASE, REDUCED_FADE_MAX);
  overlay.animate([{ opacity: 0 }, { opacity: 1 }], { duration, easing: EASE_OUT });
  if (box && level === "full") {
    box.animate([{ opacity: 0, transform: "scale(.97) translateY(6px)" }, { opacity: 1, transform: "none" }], { duration, easing: EASE_OUT });
  }
}

const manifest = {"name":"OPTML Tuning"};
const API_VERSION = 2;
const internalAPIConnection = window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit;
if (!internalAPIConnection) {
    throw new Error('[@decky/api]: Failed to connect to the loader as as the loader API was not initialized. This is likely a bug in Decky Loader.');
}
let api;
try {
    api = internalAPIConnection.connect(API_VERSION, manifest.name);
}
catch {
    api = internalAPIConnection.connect(1, manifest.name);
    console.warn(`[@decky/api] Requested API version ${API_VERSION} but the running loader only supports version 1. Some features may not work.`);
}
if (api._version != API_VERSION) {
    console.warn(`[@decky/api] Requested API version ${API_VERSION} but the running loader only supports version ${api._version}. Some features may not work.`);
}
const callable = api.callable;
const toaster = api.toaster;
const definePlugin = (fn) => {
    return (...args) => {
        return fn(...args);
    };
};

var DefaultContext = {
  color: undefined,
  size: undefined,
  className: undefined,
  style: undefined,
  attr: undefined
};
var IconContext = SP_REACT.createContext && /*#__PURE__*/SP_REACT.createContext(DefaultContext);

var _excluded = ["attr", "size", "title"];
function _objectWithoutProperties(e, t) { if (null == e) return {}; var o, r, i = _objectWithoutPropertiesLoose(e, t); if (Object.getOwnPropertySymbols) { var n = Object.getOwnPropertySymbols(e); for (r = 0; r < n.length; r++) o = n[r], -1 === t.indexOf(o) && {}.propertyIsEnumerable.call(e, o) && (i[o] = e[o]); } return i; }
function _objectWithoutPropertiesLoose(r, e) { if (null == r) return {}; var t = {}; for (var n in r) if ({}.hasOwnProperty.call(r, n)) { if (-1 !== e.indexOf(n)) continue; t[n] = r[n]; } return t; }
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
function ownKeys(e, r) { var t = Object.keys(e); if (Object.getOwnPropertySymbols) { var o = Object.getOwnPropertySymbols(e); r && (o = o.filter(function (r) { return Object.getOwnPropertyDescriptor(e, r).enumerable; })), t.push.apply(t, o); } return t; }
function _objectSpread(e) { for (var r = 1; r < arguments.length; r++) { var t = null != arguments[r] ? arguments[r] : {}; r % 2 ? ownKeys(Object(t), true).forEach(function (r) { _defineProperty(e, r, t[r]); }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(t)) : ownKeys(Object(t)).forEach(function (r) { Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(t, r)); }); } return e; }
function _defineProperty(e, r, t) { return (r = _toPropertyKey(r)) in e ? Object.defineProperty(e, r, { value: t, enumerable: true, configurable: true, writable: true }) : e[r] = t, e; }
function _toPropertyKey(t) { var i = _toPrimitive(t, "string"); return "symbol" == typeof i ? i : i + ""; }
function _toPrimitive(t, r) { if ("object" != typeof t || !t) return t; var e = t[Symbol.toPrimitive]; if (void 0 !== e) { var i = e.call(t, r); if ("object" != typeof i) return i; throw new TypeError("@@toPrimitive must return a primitive value."); } return ("string" === r ? String : Number)(t); }
function Tree2Element(tree) {
  return tree && tree.map((node, i) => /*#__PURE__*/SP_REACT.createElement(node.tag, _objectSpread({
    key: i
  }, node.attr), Tree2Element(node.child)));
}
function GenIcon(data) {
  return props => /*#__PURE__*/SP_REACT.createElement(IconBase, _extends({
    attr: _objectSpread({}, data.attr)
  }, props), Tree2Element(data.child));
}
function IconBase(props) {
  var elem = conf => {
    var attr = props.attr,
      size = props.size,
      title = props.title,
      svgProps = _objectWithoutProperties(props, _excluded);
    var computedSize = size || conf.size || "1em";
    var className;
    if (conf.className) className = conf.className;
    if (props.className) className = (className ? className + " " : "") + props.className;
    return /*#__PURE__*/SP_REACT.createElement("svg", _extends({
      stroke: "currentColor",
      fill: "currentColor",
      strokeWidth: "0"
    }, conf.attr, attr, svgProps, {
      className: className,
      style: _objectSpread(_objectSpread({
        color: props.color || conf.color
      }, conf.style), props.style),
      height: computedSize,
      width: computedSize,
      xmlns: "http://www.w3.org/2000/svg"
    }), title && /*#__PURE__*/SP_REACT.createElement("title", null, title), props.children);
  };
  return IconContext !== undefined ? /*#__PURE__*/SP_REACT.createElement(IconContext.Consumer, null, conf => elem(conf)) : elem(DefaultContext);
}

// THIS FILE IS AUTO GENERATED
function FaSlidersH (props) {
  return GenIcon({"attr":{"viewBox":"0 0 512 512"},"child":[{"tag":"path","attr":{"d":"M496 384H160v-16c0-8.8-7.2-16-16-16h-32c-8.8 0-16 7.2-16 16v16H16c-8.8 0-16 7.2-16 16v32c0 8.8 7.2 16 16 16h80v16c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16v-16h336c8.8 0 16-7.2 16-16v-32c0-8.8-7.2-16-16-16zm0-160h-80v-16c0-8.8-7.2-16-16-16h-32c-8.8 0-16 7.2-16 16v16H16c-8.8 0-16 7.2-16 16v32c0 8.8 7.2 16 16 16h336v16c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16v-16h80c8.8 0 16-7.2 16-16v-32c0-8.8-7.2-16-16-16zm0-160H288V48c0-8.8-7.2-16-16-16h-32c-8.8 0-16 7.2-16 16v16H16C7.2 64 0 71.2 0 80v32c0 8.8 7.2 16 16 16h208v16c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16v-16h208c8.8 0 16-7.2 16-16V80c0-8.8-7.2-16-16-16z"},"child":[]}]})(props);
}

const getStateRpc = callable("get_state");
const applySettingsRpc = callable("apply_settings");
const savePresetRpc = callable("save_preset");
const loadPresetRpc = callable("load_preset");
const renamePresetRpc = callable("rename_preset");
const deletePresetRpc = callable("delete_preset");
const resetStockRpc = callable("reset_stock");
const setBootFlagRpc = callable("set_boot_flag");
const updateGameUpscalerRpc = callable("update_game_upscaler");
const resetGameUpscalerRpc = callable("reset_game_upscaler");
const installGeProtonRpc = callable("install_ge_proton");
const restartSteamRpc = callable("restart_steam_client");
const rebootRpc = callable("reboot_system");
const OPTS = {
    res: [
        ["native", "Native (Off)", "Full display resolution."],
        ["2560x1440", "2560×1440 (1440p)", "Sub-native 1440p render for 4K displays (live + saved)."],
        ["2560x1080", "2560×1080 (21:9 UW)", "~45% fewer pixels on 3440×1440 ultrawides."],
        ["1920x1080", "1920×1080 (1080p)", "High-FPS upscale; pair with FSR 1 or SGSR."],
        ["1600x900", "1600×900 (900p)", "Performance upscale for heavy AAA games."],
        ["1280x720", "1280×720 (720p)", "Max FPS / 2× integer upscale to 1440p."],
    ],
    gsFilter: [
        ["default", "Linear (Default)", "Standard bilinear scaling."],
        ["fsr", "AMD FSR 1.0", "Spatial edge-adaptive upscaler + RCAS."],
        ["sgsr", "SGSR 1 + RCAS", "Fast single-pass spatial upscaler, crisp UI."],
        ["nis", "NVIDIA NIS", "Directional spatial upscaler & sharpener."],
        ["nearest", "Integer / Pixel", "Sharp nearest-neighbor scaling for pixel art."],
    ],
    cache: [
        ["default", "Default (~1 GB)", "Stock Mesa shader cache limit."],
        ["4g", "4 GB", "Prevents shader eviction in medium libraries."],
        ["10g", "10 GB (Recommended)", "Retains DX12/UE5 shaders across many games."],
        ["20g", "20 GB", "Maximum shader retention."],
    ],
    antiLag: [
        ["auto", "Auto (Game Controlled)", "Engages only when requested by the game."],
        ["force_on", "Force Universal Low-Latency", "Anti-Lag 2 + 1-frame DXVK/VKD3D queue & sleep (auto-bypassed with FSR 4)."],
        ["force_off", "Force Off", "Disables Mesa Anti-Lag 2 layer."],
    ],
    pace: [
        ["off", "Off (Uncapped)", "No driver FPS cap."],
        ["low_latency", "Latency Sleep Only", "Reduces render queue lag without capping FPS."],
        ["30", "30 FPS Cap + Sleep", "Consistent 33.3 ms driver-level frame pacing."],
        ["40", "40 FPS Cap + Sleep", "120 Hz sweet-spot (25.0 ms)."],
        ["60", "60 FPS Cap + Sleep", "Smooth 16.7 ms pacing with lower power draw."],
        ["120", "120 FPS Cap + Sleep", "Caps high-refresh games cleanly in DXVK/VKD3D."],
    ],
    gpuProf: [
        ["default", "Default", "Factory clock hysteresis."],
        ["custom", "OPTML Custom (GFX + FCLK)", "Holds GFX & Infinity Cache FCLK steady across frames; keeps 2 W GFXOFF idle."],
        ["3d_fullscreen", "3D Fullscreen (Gaming)", "Stock AMD gaming clock hysteresis."],
        ["vr", "VR (Low Latency)", "1000 MHz min active clock for strict frame deadlines."],
        ["compute", "Compute (>=1000 MHz)", "Prevents clock drops during shader compilation."],
        ["window_3d", "Windowed 3D", "Balanced hysteresis for composited 3D."],
        ["power_saving", "Power Saving", "Suppresses boost spikes to save watts in light games."],
        ["video", "Video", "Minimal GPU clocks for hardware decoding."],
    ],
    dpm: [
        ["auto", "Auto (Recommended)", "Dynamic scaling from 2 W sleep to full boost."],
        ["high", "Force High", "Locks max clocks (benchmarking only)."],
        ["low", "Force Low", "Locks min clocks for background downloads."],
    ],
    scx: [
        ["off", "Off (Linux EEVDF)", "Stock kernel scheduler."],
        ["autopilot", "LAVD Autopilot", "Adapts automatically between Powersave & Performance."],
        ["performance", "LAVD Performance", "Prioritizes 4.86 GHz Zen 4 cores for game threads."],
        ["balanced", "LAVD Balanced", "Deadline scheduling + idle core compaction."],
        ["powersave", "LAVD Powersave", "Packs threads onto Zen 4c so Zen 4 sleeps."],
    ],
    epp: [
        ["performance", "Performance", "Fastest boost ramp-up for CPU-bound games."],
        ["balance_performance", "Balance Performance (Stock)", "Balanced boost & idle downclocking."],
        ["dynamic", "Dynamic Auto-EPP", "Driver adapts EPP automatically by load."],
        ["balance_power", "Balance Power", "Lower part-load voltage & watts."],
        ["power", "Power Saver", "Near-base clocks for maximum efficiency."],
    ],
    smuBias: [
        ["auto", "Auto (Stock)", "Default SMU setpoint."],
        ["max_performance", "Max Performance", "Favors higher sustained CCLK boost."],
        ["power_saving", "Power Saving", "Favors energy efficiency per watt."],
    ],
    aspm: [
        ["default", "Default (BIOS)", "Factory PCIe link power policy."],
        ["performance", "Performance", "Keeps PCIe Gen4 links awake (zero wake latency)."],
        ["powersave", "Powersave (L1)", "Idle PCIe L1 sleep."],
        ["powersupersave", "Super-Save (L1.2)", "Deepest PCIe link sleep."],
    ],
    thp: [
        ["always", "always (Stock)", "2 MB huge pages globally."],
        ["madvise", "madvise", "2 MB pages only on app request."],
        ["never", "never", "4 KB pages only."],
    ],
};
const DEFAULT_UPSCALER = {
    fsr4_rdna3: false, fsr4_hud: false, upscaler_dll_upgrade: false, dlss_nvapi: false,
    force_render_res: "native", gamescope_upscaler: "default", gamescope_sharpness: 5, cas_sharpen: 0,
};
const CSS = `
.optml-tabs{display:flex!important;gap:4px!important;background:rgba(255,255,255,.06)!important;padding:4px!important;border-radius:8px!important}
.optml-tab{flex:1 1 0!important;min-width:0!important;padding:7px 4px!important;font-size:11.5px!important;font-weight:600!important;text-align:center!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;border-radius:6px!important;border:2px solid transparent!important;background:rgba(255,255,255,.04)!important;color:rgba(255,255,255,.72)!important;cursor:pointer!important;box-sizing:border-box!important}
.optml-tab.active{background:rgba(16,185,129,.22)!important;color:#6ee7b7!important;border-bottom-color:#34d399!important;font-weight:700!important}
.optml-tab.focused,.optml-tab.gpfocus,.optml-tab:focus{background:#fff!important;color:#0f172a!important;border-color:#34d399!important;outline:none!important}
.optml-card{transition:border-color .1s,background .1s}
.optml-card.focused,.optml-card.gpfocus,.optml-card:focus{border-color:#6ee7b7!important;background:rgba(255,255,255,.11)!important;outline:none!important}
.optml-root .${DFL.gamepadDialogClasses.FieldLabelRow}{display:flex!important;align-items:baseline!important;justify-content:space-between!important;gap:8px!important;width:100%!important}
.optml-root .${DFL.gamepadDialogClasses.FieldLabel}{font-size:13px!important;line-height:1.25!important;min-width:0!important;flex:1 1 auto!important}
.optml-root .${DFL.gamepadDialogClasses.FieldLabelValue},.optml-root .${DFL.gamepadSliderClasses.DescriptionValue},.optml-root .${DFL.gamepadSliderClasses.EditableValue},.optml-root .${DFL.gamepadSliderClasses.FakeEditableValue}{flex:0 0 auto!important;white-space:nowrap!important;font-size:12.5px!important;font-weight:600!important;color:#6ee7b7!important;margin-left:6px!important}
.optml-root .${DFL.gamepadDialogClasses.FieldDescription}{font-size:10.8px!important;line-height:1.3!important;margin-top:2px!important}
`;
function findScroller(el) {
    for (let c = el?.parentElement ?? null; c; c = c.parentElement) {
        if (/(auto|scroll)/.test(window.getComputedStyle(c).overflowY) && c.scrollHeight > c.clientHeight)
            return c;
    }
    return null;
}
function focusNode(el) {
    if (!el)
        return;
    try {
        const visit = (n) => {
            if (!n)
                return null;
            const d = n.m_element || n.Element;
            if (d === el)
                return n;
            for (const ch of n.m_rgChildren || []) {
                const hit = visit(ch);
                if (hit)
                    return hit;
            }
            return d && el.contains(d) ? n : null;
        };
        for (const t of DFL.getGamepadNavigationTrees?.() ?? []) {
            const hit = visit(t?.Root || t?.m_Root);
            if (hit?.BTakeFocus) {
                hit.BTakeFocus(2);
                return;
            }
        }
    }
    catch { }
    el.focus({ preventScroll: true });
}
function restoreFocusWithScroll(el, closeFn) {
    const sc = findScroller(el), top = sc ? sc.scrollTop : null;
    closeFn();
    const apply = () => { if (sc && top !== null)
        sc.scrollTop = top; focusNode(el); };
    requestAnimationFrame(() => { apply(); setTimeout(apply, 30); });
}
function SelectRow({ label, desc, opts, value, disabled, disabledReason, onSelect }) {
    const [open, setOpen] = SP_REACT.useState(false);
    const trigRef = SP_REACT.useRef(null);
    const actRef = SP_REACT.useRef(null);
    const lastActRef = SP_REACT.useRef(0);
    const cur = opts.find((o) => o[0] === value);
    SP_REACT.useEffect(() => { if (disabled && open)
        setOpen(false); }, [disabled, open]);
    SP_REACT.useEffect(() => {
        if (open && actRef.current)
            requestAnimationFrame(() => { focusNode(actRef.current); actRef.current?.scrollIntoView({ block: "nearest" }); });
    }, [open]);
    const close = () => restoreFocusWithScroll(trigRef.current, () => setOpen(false));
    const toggleOpen = () => {
        if (disabled)
            return;
        const now = Date.now();
        if (now - lastActRef.current < 120)
            return;
        lastActRef.current = now;
        if (open)
            close();
        else
            setOpen(true);
    };
    const sub = disabled && disabledReason ? SP_JSX.jsx("span", { style: { color: "#fbbf24" }, children: disabledReason }) : cur ? (desc ? `${desc} — ${cur[2]}` : cur[2]) : desc;
    return (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: { width: "100%", opacity: disabled ? 0.48 : 1 }, children: [SP_JSX.jsx(DFL.Field, { ref: trigRef, label: label, description: sub, focusable: !disabled, highlightOnFocus: !disabled, childrenLayout: "below", bottomSeparator: open && !disabled ? "none" : "standard", onActivate: toggleOpen, onClick: toggleOpen, children: SP_JSX.jsxs("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", background: open ? "rgba(255,255,255,.16)" : "rgba(255,255,255,.09)", borderRadius: 4, padding: "6px 10px", fontSize: 12, fontWeight: 500 }, children: [SP_JSX.jsx("span", { children: cur ? cur[1] : "Select..." }), SP_JSX.jsx("span", { style: { opacity: 0.75, marginLeft: 8 }, children: disabled ? "🔒" : open ? "▲" : "▼" })] }) }), open && !disabled && (SP_JSX.jsx(DFL.Focusable, { "flow-children": "column", onCancel: (e) => { e.stopPropagation(); e.preventDefault(); close(); }, style: { display: "flex", flexDirection: "column", gap: 4, padding: "4px 0 10px 8px", borderLeft: "2px solid rgba(110,231,183,.55)", marginBottom: 6 }, children: opts.map(([k, lbl, hint], i) => {
                        const sel = k === value || (!cur && i === 0);
                        return (SP_JSX.jsxs(DFL.DialogButton, { ref: sel ? actRef : undefined, style: { textAlign: "left", padding: "7px 10px", background: k === value ? "rgba(110,231,183,.18)" : undefined }, onClick: (e) => { e.stopPropagation(); onSelect(k); close(); }, children: [SP_JSX.jsx("div", { style: { fontSize: 12, fontWeight: 600 }, children: k === value ? `● ${lbl}` : lbl }), SP_JSX.jsx("div", { style: { fontSize: 10.5, opacity: 0.8, fontWeight: 400, lineHeight: 1.3, marginTop: 2, whiteSpace: "normal" }, children: hint })] }, k));
                    }) }))] }) }));
}
function Accordion({ title, count = 0, defaultOpen = true, children }) {
    const [open, setOpen] = SP_REACT.useState(defaultOpen);
    const ref = SP_REACT.useRef(null);
    const lastActRef = SP_REACT.useRef(0);
    const toggle = () => {
        const now = Date.now();
        if (now - lastActRef.current < 120)
            return;
        lastActRef.current = now;
        restoreFocusWithScroll(ref.current, () => setOpen((p) => !p));
    };
    return (SP_JSX.jsxs("div", { style: { marginTop: 6 }, children: [SP_JSX.jsx(DFL.Field, { ref: ref, focusable: true, highlightOnFocus: true, padding: "compact", bottomSeparator: open ? "thick" : "standard", onActivate: toggle, onClick: toggle, label: SP_JSX.jsxs("div", { style: { display: "flex", justifyContent: "space-between", width: "100%", fontWeight: 700, fontSize: 12, letterSpacing: "0.03em", textTransform: "uppercase", color: "#e5e7eb" }, children: [SP_JSX.jsxs("span", { children: [title, count > 0 && SP_JSX.jsxs("span", { style: { color: "#6ee7b7", marginLeft: 6 }, children: ["\u2022 ", count] })] }), SP_JSX.jsx("span", { style: { opacity: 0.75 }, children: open ? "▾" : "▸" })] }) }), open && SP_JSX.jsx(DFL.PanelSection, { children: children })] }));
}
const SliderRow = (p) => (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: p.label, description: p.desc, value: p.value, min: p.min, max: p.max, step: p.step, valueSuffix: p.suffix, showValue: true, resetValue: p.reset, disabled: p.disabled, onChange: p.onChange }) }));
const ToggleRow = (p) => (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: p.label, description: p.desc, checked: p.checked, disabled: p.disabled, onChange: p.onChange }) }));
function setSteamResOverride(appId, res) {
    if (!appId || appId === "_default")
        return false;
    try {
        const apps = window.SteamClient?.Apps;
        if (apps?.SetAppResolutionOverride) {
            apps.SetAppResolutionOverride(Number(appId), !res || res === "native" ? "Default" : res);
            return true;
        }
    }
    catch { }
    return false;
}
function getRouterApp() {
    try {
        const a = DFL.Router?.MainRunningApp;
        const id = a?.appid ?? DFL.Router?.MainRunningAppID;
        if (id && Number(id) > 0)
            return { id: String(id), name: String(a?.display_name || a?.sort_as || `App ${id}`) };
    }
    catch { }
    return null;
}
function configsEqual(a, b, stock) {
    return Object.keys(stock).every((k) => (a[k] ?? stock[k]) === (b[k] ?? stock[k]));
}
function summarizePreset(c, s) {
    const p = [];
    if (c["gpu.vddgfx_offset_mv"] !== s["gpu.vddgfx_offset_mv"])
        p.push(`${c["gpu.vddgfx_offset_mv"]}mV`);
    if (c["gpu.sclk_max_mhz"] !== s["gpu.sclk_max_mhz"])
        p.push(`${c["gpu.sclk_max_mhz"]}MHz GPU`);
    if (c["gpu.mclk_max_mhz"] !== s["gpu.mclk_max_mhz"])
        p.push(`${c["gpu.mclk_max_mhz"]}MHz VRAM`);
    if (c["gpu.power_cap_w"] !== s["gpu.power_cap_w"])
        p.push(`${c["gpu.power_cap_w"]}W`);
    if (c["cpu.stapm_limit_w"] !== s["cpu.stapm_limit_w"] || c["cpu.fast_limit_w"] !== s["cpu.fast_limit_w"])
        p.push(`CPU ${c["cpu.stapm_limit_w"]}/${c["cpu.slow_limit_w"]}/${c["cpu.fast_limit_w"]}W`);
    if (c["cpu.scx_scheduler"] !== s["cpu.scx_scheduler"])
        p.push(`LAVD:${c["cpu.scx_scheduler"]}`);
    if (p.length)
        return p.slice(0, 5).join(" · ");
    const diffs = Object.keys(s).filter((k) => (c[k] ?? s[k]) !== s[k]).length;
    return diffs ? `${diffs} custom setting(s)` : "Factory Stock";
}
function DiagCard({ item, stockLabel = "OFF" }) {
    const map = {
        active: ["#6ee7b7", "✓ ACTIVE", "rgba(52,211,153,.3)", "rgba(255,255,255,.04)"],
        inactive: ["#fbbf24", "⚠ NOT ACTIVE", "rgba(251,191,36,.4)", "rgba(251,191,36,.09)"],
        standby: ["#93c5fd", "◷ ARMED", "rgba(255,255,255,.1)", "rgba(255,255,255,.04)"],
        na: ["rgba(148,163,184,.9)", "— N/A", "rgba(255,255,255,.12)", "rgba(255,255,255,.03)"],
        tip: ["#38bdf8", "💡 TIP", "rgba(56,189,248,.35)", "rgba(56,189,248,.07)"],
        off: ["rgba(255,255,255,.45)", stockLabel, "rgba(255,255,255,.1)", "rgba(255,255,255,.04)"],
    }[item.status] ?? ["rgba(255,255,255,.45)", stockLabel, "rgba(255,255,255,.1)", "rgba(255,255,255,.04)"];
    return (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs(DFL.Focusable, { tabIndex: 0, focusClassName: "focused", className: "optml-card", onActivate: () => { }, style: { width: "100%", boxSizing: "border-box", background: map[3], border: `1px solid ${map[2]}`, borderRadius: 6, padding: "6px 8px" }, children: [SP_JSX.jsxs("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, fontSize: 11.3, fontWeight: 600 }, children: [SP_JSX.jsx("span", { children: item.label }), SP_JSX.jsx("span", { style: { color: map[0], fontSize: 10, fontWeight: 700, whiteSpace: "nowrap" }, children: map[1] })] }), SP_JSX.jsx("div", { style: { fontSize: 10.3, lineHeight: 1.35, opacity: item.status === "off" ? 0.6 : 0.88, marginTop: 2 }, children: item.detail })] }) }));
}
function OptmlPanel() {
    const [tab, setTab] = SP_REACT.useState("hardware");
    const [data, setData] = SP_REACT.useState(null);
    const [draft, setDraft] = SP_REACT.useState({});
    const [upscalers, setUpscalers] = SP_REACT.useState({});
    const [persist, setPersist] = SP_REACT.useState(true);
    const [instant, setInstant] = SP_REACT.useState(true);
    const [applying, setApplying] = SP_REACT.useState(false);
    const [presetsOpen, setPresetsOpen] = SP_REACT.useState(false);
    const [saveOpen, setSaveOpen] = SP_REACT.useState(false);
    const [newName, setNewName] = SP_REACT.useState("");
    const [renameId, setRenameId] = SP_REACT.useState(null);
    const [renameTxt, setRenameTxt] = SP_REACT.useState("");
    const [delId, setDelId] = SP_REACT.useState(null);
    const presetsRef = SP_REACT.useRef(null);
    const presetsActRef = SP_REACT.useRef(0);
    const tabActRef = SP_REACT.useRef(0);
    const busyRef = SP_REACT.useRef(false);
    const prevGeRef = SP_REACT.useRef("idle");
    const timerRef = SP_REACT.useRef(null);
    const pendingRef = SP_REACT.useRef({});
    const upTimerRef = SP_REACT.useRef(null);
    const upPendingRef = SP_REACT.useRef(null);
    const upSeqRef = SP_REACT.useRef(0);
    const sync = (res, resetDraft = false, expectedUpSeq) => {
        if (!res.ok || !res.state) {
            if (res.error)
                toaster.toast({ title: "OPTML Error", body: res.error });
            return;
        }
        setData(res.state);
        const upStale = expectedUpSeq !== undefined ? expectedUpSeq !== upSeqRef.current : Boolean(upPendingRef.current);
        if (!upStale && res.state.proton_runtime?.game_upscalers) {
            setUpscalers({ ...res.state.proton_runtime.game_upscalers });
        }
        if (resetDraft) {
            setDraft({ ...res.state.active_config });
            pendingRef.current = { ...res.state.active_config };
        }
        if (res.warnings?.length)
            toaster.toast({ title: "OPTML Notice", body: res.warnings[0] });
    };
    const refresh = async (resetDraft = false) => { if (!busyRef.current)
        sync(await getStateRpc(), resetDraft); };
    SP_REACT.useEffect(() => {
        let live = true;
        refresh(true);
        const onVis = () => { if (live && !document.hidden)
            refresh(false); };
        document.addEventListener("visibilitychange", onVis);
        return () => {
            live = false;
            document.removeEventListener("visibilitychange", onVis);
            if (timerRef.current)
                clearTimeout(timerRef.current);
            if (upTimerRef.current)
                clearTimeout(upTimerRef.current);
        };
    }, []);
    const ge = data?.ge_install ?? { status: "idle", pct: 0, detail: ""};
    const geBusy = ["checking", "downloading", "verifying", "extracting"].includes(ge.status);
    SP_REACT.useEffect(() => {
        const prev = prevGeRef.current;
        if (prev !== ge.status) {
            prevGeRef.current = ge.status;
            if (["checking", "downloading", "verifying", "extracting"].includes(prev)) {
                if (ge.status === "done")
                    toaster.toast({ title: ge.already_present ? "GE-Proton Up to Date" : "GE-Proton Installed", body: ge.detail });
                else if (ge.status === "error")
                    toaster.toast({ title: "GE-Proton Failed", body: ge.detail });
            }
        }
        if (!geBusy)
            return;
        const iv = setInterval(() => refresh(false), 1200);
        return () => clearInterval(iv);
    }, [ge.status, geBusy]);
    const pr = data?.proton_runtime;
    const rApp = getRouterApp();
    const appId = rApp?.id || pr?.running_app_id || null;
    const scopeKey = appId || "_default";
    const gameTitle = appId ? (rApp?.id === appId ? rApp.name : "") || pr?.running_app_name || pr?.game_upscaler_names?.[appId] || `App ${appId}` : "Global Default";
    const upBase = pr?.upscaler_defaults ?? DEFAULT_UPSCALER;
    const globalUp = { ...upBase, ...(upscalers["_default"] ?? {}) };
    const hasOverride = Boolean(appId && upscalers[appId] !== undefined);
    const curUp = appId && hasOverride ? { ...upBase, ...upscalers[appId] } : { ...globalUp };
    SP_REACT.useEffect(() => {
        if (!appId || hasOverride || !globalUp.force_render_res || globalUp.force_render_res === "native")
            return;
        try {
            const apps = window.SteamClient?.Apps;
            apps?.GetResolutionOverrideForApp?.(Number(appId)).then((cur) => {
                if (!cur || cur === "Default")
                    apps.SetAppResolutionOverride(Number(appId), String(globalUp.force_render_res));
            });
        }
        catch { }
    }, [appId, hasOverride, globalUp.force_render_res]);
    if (!data) {
        return SP_JSX.jsx(DFL.PanelSection, { title: "OPTML Tuning", children: SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { fontSize: 12, opacity: 0.8 }, children: "Loading..." }) }) });
    }
    const stock = data.stock;
    const presets = data.user_presets ?? [];
    const nextDefaultName = (() => {
        const used = new Set(presets.map((p) => p.name.trim().toLowerCase()));
        let n = 1;
        while (used.has(`preset ${n}`))
            n++;
        return `Preset ${n}`;
    })();
    const matchedPreset = presets.find((p) => configsEqual(p.config, draft, stock));
    const dirty = Object.keys(draft).filter((k) => draft[k] !== data.active_config[k]);
    const runAction = async (fn, resetDraft = false, toastTitle, toastBody) => {
        if (busyRef.current)
            return;
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await fn();
            sync(res, resetDraft);
            if (res.ok && toastTitle)
                toaster.toast({ title: toastTitle, body: toastBody || "" });
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const commit = (next, pMode, showToast = true) => runAction(() => applySettingsRpc(next, pMode), false, showToast ? (pMode ? "Saved & Active" : "Applied Temporarily") : undefined, pMode ? "Persistent across reboots." : "Resets on next reboot.");
    const setField = (key, val) => {
        const next = { ...draft, [key]: val };
        if (key === "gpu.sclk_min_mhz" && val > next["gpu.sclk_max_mhz"])
            next["gpu.sclk_max_mhz"] = val;
        if (key === "gpu.sclk_max_mhz" && val < next["gpu.sclk_min_mhz"])
            next["gpu.sclk_min_mhz"] = val;
        setDraft(next);
        pendingRef.current = next;
        if (instant) {
            if (timerRef.current)
                clearTimeout(timerRef.current);
            timerRef.current = setTimeout(() => commit(pendingRef.current, persist, false), 450);
        }
    };
    const flushUpscaler = async (seq) => {
        const job = upPendingRef.current;
        if (!job)
            return;
        upPendingRef.current = null;
        sync(await updateGameUpscalerRpc(job.scope, job.updates, job.title), false, seq);
    };
    const setUpscaler = (key, val, debounceMs = 0) => {
        const upd = { [key]: val };
        if (key === "force_render_res" && val !== "native" && (!curUp.gamescope_upscaler || curUp.gamescope_upscaler === "default")) {
            upd.gamescope_upscaler = "fsr";
        }
        if (key === "force_render_res" && appId) {
            setSteamResOverride(appId, String(val));
            toaster.toast({
                title: val === "native" ? "Live Render Res: Native" : `Live Render Res: ${val}`,
                body: "Applied live via Gamescope (restart game if swapchain stays locked).",
            });
        }
        setUpscalers((p) => {
            const base = p[scopeKey] ?? (scopeKey === "_default" ? upBase : { ...upBase, ...(p["_default"] ?? {}) });
            return { ...p, [scopeKey]: { ...base, ...upd } };
        });
        const title = appId ? gameTitle : "Global Default";
        const seq = ++upSeqRef.current;
        const prev = upPendingRef.current && upPendingRef.current.scope === scopeKey ? upPendingRef.current.updates : {};
        upPendingRef.current = { scope: scopeKey, title, updates: { ...prev, ...upd } };
        if (upTimerRef.current)
            clearTimeout(upTimerRef.current);
        if (debounceMs > 0) {
            upTimerRef.current = setTimeout(() => { flushUpscaler(seq); }, debounceMs);
        }
        else {
            flushUpscaler(seq);
        }
    };
    const onResetAll = (scrubGrub) => {
        if (timerRef.current)
            clearTimeout(timerRef.current);
        for (const id of Object.keys(upscalers))
            if (id !== "_default")
                setSteamResOverride(id, "native");
        if (appId)
            setSteamResOverride(appId, "native");
        runAction(() => resetStockRpc(scrubGrub), true, scrubGrub ? "Stock + EFI Reset" : "Reset to Factory Stock", scrubGrub ? "All settings & A/B EFI GRUB flags scrubbed. Reboot once." : "Hardware, Proton & Upscalers restored to stock.");
    };
    const g = data.gpu;
    const b = data.boot ?? { srso_off_active: false, grub_srso_off: false, reboot_required_for_srso: false };
    const hasGe = Boolean(pr?.has_ge_or_custom);
    const geLockMsg = "Install GE-Proton in Step 1 above first.";
    const modCount = (pfx) => Object.keys(draft).filter((k) => k.startsWith(pfx) && draft[k] !== stock[k]).length;
    const hwMods = Object.keys(draft).filter((k) => !k.startsWith("proton.") && draft[k] !== stock[k]).length;
    const upMods = (curUp.fsr4_rdna3 ? 1 : 0) + (curUp.upscaler_dll_upgrade ? 1 : 0) + (curUp.dlss_nvapi ? 1 : 0) + (curUp.force_render_res && curUp.force_render_res !== "native" ? 1 : 0) + (curUp.gamescope_upscaler && curUp.gamescope_upscaler !== "default" ? 1 : 0) + (Number(curUp.cas_sharpen ?? 0) > 0 ? 1 : 0);
    const vkMods = ["proton.vkd3d_8gb_vram", "proton.radv_nircache", "proton.radv_transfer_queue", "proton.shader_cache_gb", "proton.mesa_anti_lag"].filter((k) => draft[k] !== stock[k]).length;
    const syncMods = ["proton.ntsync", "proton.wayland", "proton.wayland_hdr", "proton.dxvk_frame_pace"].filter((k) => draft[k] !== stock[k]).length;
    const diag = data.diagnostics ?? { hardware_items: [], game_items: [] };
    const warnCount = [...diag.hardware_items, ...diag.game_items].filter((i) => i.status === "inactive").length;
    const closePresets = () => restoreFocusWithScroll(presetsRef.current, () => { setPresetsOpen(false); setRenameId(null); setDelId(null); });
    return (SP_JSX.jsxs("div", { className: "optml-root", children: [SP_JSX.jsx("style", { children: CSS }), SP_JSX.jsx("div", { style: { padding: "6px 12px 4px" }, children: SP_JSX.jsx(DFL.Focusable, { "flow-children": "row", className: "optml-tabs", children: [
                        ["hardware", hwMods ? `Hardware • ${hwMods}` : "Hardware"],
                        ["proton", upMods + vkMods + syncMods ? `Proton • ${upMods + vkMods + syncMods}` : "Proton"],
                        ["status", warnCount ? `Status ⚠ ${warnCount}` : "Status"],
                    ].map(([id, lbl]) => {
                        const pickTab = () => {
                            const now = Date.now();
                            if (now - tabActRef.current < 120)
                                return;
                            tabActRef.current = now;
                            setTab(id);
                            if (id === "status")
                                refresh(false);
                        };
                        return (SP_JSX.jsx(DFL.Focusable, { tabIndex: 0, focusClassName: "focused", className: `optml-tab${tab === id ? " active" : ""}`, onActivate: pickTab, onClick: pickTab, children: lbl }, id));
                    }) }) }), tab === "hardware" ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "Presets & Mode", children: [data.last_safe_reason && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { background: "rgba(248,113,113,.14)", border: "1px solid rgba(248,113,113,.45)", borderRadius: 6, padding: "6px 8px", fontSize: 11, color: "#fca5a5", width: "100%", boxSizing: "border-box" }, children: data.last_safe_reason }) })), (!instant || dirty.length > 0 || (data.is_temp_active && persist)) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", disabled: applying, onClick: () => commit(draft, persist, true), children: applying ? "Applying..." : dirty.length ? `Apply ${dirty.length} Change(s) (${persist ? "Save" : "Temp"})` : "Save Active Settings" }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: { width: "100%" }, children: [SP_JSX.jsx(DFL.Field, { ref: presetsRef, label: "Custom Presets", description: matchedPreset ? `${matchedPreset.name} — ${summarizePreset(matchedPreset.config, stock)}` : "Load, overwrite, rename or delete presets", focusable: true, highlightOnFocus: true, childrenLayout: "below", bottomSeparator: presetsOpen ? "none" : "standard", onActivate: () => { const n = Date.now(); if (n - presetsActRef.current < 120)
                                                return; presetsActRef.current = n; presetsOpen ? closePresets() : setPresetsOpen(true); }, onClick: () => { const n = Date.now(); if (n - presetsActRef.current < 120)
                                                return; presetsActRef.current = n; presetsOpen ? closePresets() : setPresetsOpen(true); }, children: SP_JSX.jsxs("div", { style: { display: "flex", justifyContent: "space-between", background: presetsOpen ? "rgba(255,255,255,.16)" : "rgba(255,255,255,.09)", borderRadius: 4, padding: "6px 10px", fontSize: 12, fontWeight: 500 }, children: [SP_JSX.jsx("span", { children: matchedPreset ? `● ${matchedPreset.name} (${presets.length})` : presets.length ? `${presets.length} saved` : "None saved" }), SP_JSX.jsx("span", { style: { opacity: 0.75 }, children: presetsOpen ? "▲" : "▼" })] }) }), presetsOpen && (SP_JSX.jsx(DFL.Focusable, { "flow-children": "column", onCancel: (e) => { e.stopPropagation(); e.preventDefault(); closePresets(); }, style: { display: "flex", flexDirection: "column", gap: 8, padding: "6px 0 10px 8px", borderLeft: "2px solid rgba(110,231,183,.55)", marginBottom: 6 }, children: !presets.length ? (SP_JSX.jsx("div", { style: { fontSize: 11, opacity: 0.8, padding: "4px 6px" }, children: "No presets yet. Click \"+ Save Preset\" below." })) : (presets.map((p) => {
                                                const matched = configsEqual(p.config, draft, stock);
                                                return (SP_JSX.jsxs("div", { style: { background: "rgba(255,255,255,.04)", borderRadius: 6, padding: 6, display: "flex", flexDirection: "column", gap: 5 }, children: [SP_JSX.jsxs(DFL.DialogButton, { style: { textAlign: "left", padding: "7px 10px", background: matched ? "rgba(110,231,183,.18)" : undefined }, onClick: (e) => {
                                                                e.stopPropagation();
                                                                if (timerRef.current)
                                                                    clearTimeout(timerRef.current);
                                                                runAction(() => loadPresetRpc(p.id, persist), true, `Loaded: ${p.name}`).then(closePresets);
                                                            }, children: [SP_JSX.jsx("div", { style: { fontSize: 12, fontWeight: 600 }, children: matched ? `● ${p.name}` : p.name }), SP_JSX.jsx("div", { style: { fontSize: 10.5, opacity: 0.8, marginTop: 2, whiteSpace: "normal" }, children: summarizePreset(p.config, stock) })] }), renameId === p.id ? (SP_JSX.jsxs("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [SP_JSX.jsx(DFL.TextField, { label: "New Name", placeholder: p.name, value: renameTxt, onChange: (e) => setRenameTxt(e?.target?.value ?? "") }), SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: 6 }, children: [SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0 }, onClick: () => runAction(() => renamePresetRpc(p.id, renameTxt.trim()), false, "Renamed").then(() => setRenameId(null)), children: "Save" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0 }, onClick: () => setRenameId(null), children: "Cancel" })] })] })) : delId === p.id ? (SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: 6 }, children: [SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0, background: "rgba(239,68,68,.32)" }, onClick: () => runAction(() => deletePresetRpc(p.id), false, `Deleted: ${p.name}`).then(() => setDelId(null)), children: "Delete" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0 }, onClick: () => setDelId(null), children: "Cancel" })] })) : (SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: 5 }, children: [SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "4px 6px", fontSize: 10.5, minWidth: 0 }, onClick: () => runAction(() => savePresetRpc(draft, p.name, p.id), false, `Updated: ${p.name}`), children: "Overwrite" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "4px 6px", fontSize: 10.5, minWidth: 0 }, onClick: () => { setDelId(null); setRenameId(p.id); setRenameTxt(p.name); }, children: "Rename" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "4px 6px", fontSize: 10.5, minWidth: 0 }, onClick: () => { setRenameId(null); setDelId(p.id); }, children: "Delete" })] }))] }, p.id));
                                            })) }))] }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: !saveOpen ? (SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => { setNewName(""); setSaveOpen(true); }, children: "+ Save Preset..." })) : (SP_JSX.jsxs(DFL.Focusable, { "flow-children": "column", onCancel: (e) => { e.stopPropagation(); e.preventDefault(); setSaveOpen(false); }, style: { width: "100%", display: "flex", flexDirection: "column", gap: 6, padding: "6px 0 8px 8px", borderLeft: "2px solid rgba(110,231,183,.55)" }, children: [SP_JSX.jsx(DFL.TextField, { label: "Name (Optional)", description: `Empty = "${nextDefaultName}"`, placeholder: nextDefaultName, value: newName, onChange: (e) => setNewName(e?.target?.value ?? "") }), SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: 6 }, children: [SP_JSX.jsx(DFL.DialogButton, { style: { flex: 2, padding: "6px 8px", fontSize: 11.5, minWidth: 0, background: "rgba(110,231,183,.22)" }, onClick: () => runAction(() => savePresetRpc(draft, newName.trim(), null), false, "Preset Saved").then(() => setSaveOpen(false)), children: `Save "${newName.trim() || nextDefaultName}"` }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "6px 8px", fontSize: 11.5, minWidth: 0 }, onClick: () => setSaveOpen(false), children: "Cancel" })] })] })) }), SP_JSX.jsx(ToggleRow, { label: "Persist Across Reboots", desc: "ON = saved (45s Crash-Guard). OFF = resets on reboot.", checked: persist, onChange: setPersist }), SP_JSX.jsx(ToggleRow, { label: "Instant Apply", desc: "ON = applies 0.45s after change. OFF = manual Apply button.", checked: instant, onChange: setInstant })] }), SP_JSX.jsxs(Accordion, { title: "GPU OverDrive & Power", count: modCount("gpu."), defaultOpen: true, children: [!g.od_active && SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { color: "#fbbf24", fontSize: 11 }, children: "Enable GPU OverDrive in Bootloader below & reboot once." }) }), SP_JSX.jsx(SliderRow, { label: "GPU Undervolt", desc: "Stock 0 mV. -25 to -40 mV boosts higher or saves ~15% watts.", value: Number(draft["gpu.vddgfx_offset_mv"] ?? 0), min: -100, max: 0, step: 5, suffix: " mV", reset: 0, disabled: !g.od_active, onChange: (v) => setField("gpu.vddgfx_offset_mv", v) }), SP_JSX.jsx(SliderRow, { label: "GPU Max Clock", desc: "Default 2450 MHz. 2550 MHz OC, or 2050 MHz for cool efficiency.", value: Number(draft["gpu.sclk_max_mhz"] ?? 2450), min: 500, max: 2550, step: 25, suffix: " MHz", reset: 2450, disabled: !g.od_active, onChange: (v) => setField("gpu.sclk_max_mhz", v) }), SP_JSX.jsx(SliderRow, { label: "VRAM Clock", desc: "Samsung GDDR6 (Stock 1125 MHz). 1175\u20131200 MHz = +7% bandwidth.", value: Number(draft["gpu.mclk_max_mhz"] ?? 1125), min: 456, max: 1200, step: 5, suffix: " MHz", reset: 1125, disabled: !g.od_active, onChange: (v) => setField("gpu.mclk_max_mhz", v) }), SP_JSX.jsx(SliderRow, { label: "GPU Power Cap", desc: "Stock 110 W. 80\u201390 W + UV saves 25 W heat at ~97% FPS.", value: Number(draft["gpu.power_cap_w"] ?? 110), min: 55, max: 110, step: 5, suffix: " W", reset: 110, onChange: (v) => setField("gpu.power_cap_w", v) }), SP_JSX.jsx(SelectRow, { label: "Workload Profile", opts: OPTS.gpuProf, value: draft["gpu.power_profile"] ?? "default", onSelect: (v) => setField("gpu.power_profile", v) }), SP_JSX.jsx(SliderRow, { label: "GPU Min Clock", desc: "Min active 3D clock (Stock 255 MHz; keeps idle GFXOFF).", value: Number(draft["gpu.sclk_min_mhz"] ?? 255), min: 255, max: 2550, step: 25, suffix: " MHz", reset: 255, disabled: !g.od_active, onChange: (v) => setField("gpu.sclk_min_mhz", v) }), SP_JSX.jsx(SelectRow, { label: "DPM Override", opts: OPTS.dpm, value: draft["gpu.dpm_level"] ?? "auto", onSelect: (v) => setField("gpu.dpm_level", v) })] }), SP_JSX.jsxs(Accordion, { title: "CPU & Hybrid Zen 4 / 4c", count: modCount("cpu."), defaultOpen: false, children: [SP_JSX.jsx(SelectRow, { label: "Hybrid Scheduler (scx_lavd)", opts: OPTS.scx, value: draft["cpu.scx_scheduler"] ?? "off", onSelect: (v) => setField("cpu.scx_scheduler", v) }), draft["cpu.scx_scheduler"] && draft["cpu.scx_scheduler"] !== "off" && (SP_JSX.jsx(ToggleRow, { label: "\u21B3 LAVD 2 ms Low-Latency Slice", desc: "Cuts max scheduling slice from 5 ms to 2 ms for tighter 1% lows.", checked: Boolean(draft["cpu.scx_low_latency"]), onChange: (v) => setField("cpu.scx_low_latency", v) })), SP_JSX.jsx(ToggleRow, { label: "Pin Background to Zen 4c", desc: "Kernel cgroup v2 AllowedCPUs + steamwebhelper pinned off 4.86 GHz Zen 4.", checked: Boolean(draft["cpu.hybrid_pin_background"]), onChange: (v) => setField("cpu.hybrid_pin_background", v) }), SP_JSX.jsx(ToggleRow, { label: "Offload I/O IRQs to Zen 4c", desc: "Routes USB, network & GPU interrupts to Zen 4c cores.", checked: Boolean(draft["cpu.irq_pin_zen4c"]), onChange: (v) => setField("cpu.irq_pin_zen4c", v) }), SP_JSX.jsx(ToggleRow, { label: "Disable Deep C3 Sleep", desc: "Eliminates 350 \u00B5s C3 wake jitter (keeps C1/C2 1\u201318 \u00B5s; ~1\u20132 W idle).", checked: Boolean(draft["cpu.disable_c3"]), onChange: (v) => setField("cpu.disable_c3", v) }), SP_JSX.jsx(SelectRow, { label: "Energy Pref (EPP)", opts: OPTS.epp, value: draft["cpu.epp"] ?? "balance_performance", onSelect: (v) => setField("cpu.epp", v) }), SP_JSX.jsx(SliderRow, { label: "STAPM Sustained", desc: "Stock 28 W (Max 30 W; 18\u201322 W quiet eco).", value: Number(draft["cpu.stapm_limit_w"] ?? 28), min: 10, max: 30, step: 1, suffix: " W", reset: 28, onChange: (v) => setField("cpu.stapm_limit_w", v) }), SP_JSX.jsx(SliderRow, { label: "Slow PPT Boost", desc: "Medium boost budget (Stock 41 W, Max 43 W).", value: Number(draft["cpu.slow_limit_w"] ?? 41), min: 10, max: 43, step: 1, suffix: " W", reset: 41, onChange: (v) => setField("cpu.slow_limit_w", v) }), SP_JSX.jsx(SliderRow, { label: "Fast PPT Burst", desc: "Peak burst limit (Stock 51 W, Max 53 W).", value: Number(draft["cpu.fast_limit_w"] ?? 51), min: 15, max: 53, step: 1, suffix: " W", reset: 51, onChange: (v) => setField("cpu.fast_limit_w", v) }), SP_JSX.jsx(SliderRow, { label: "STAPM Window", desc: "0s = Auto (275s). 600\u20131800s holds 43 W boost longer.", value: draft["cpu.stapm_time_s"] === "auto" ? 0 : Number(draft["cpu.stapm_time_s"]), min: 0, max: 3600, step: 60, suffix: " s", reset: 0, onChange: (v) => setField("cpu.stapm_time_s", v === 0 ? "auto" : String(Math.max(10, v))) }), SP_JSX.jsx(SliderRow, { label: "Slow PPT Window", desc: "0s = Auto (5s). Short burst window.", value: draft["cpu.slow_time_s"] === "auto" ? 0 : Number(draft["cpu.slow_time_s"]), min: 0, max: 300, step: 5, suffix: " s", reset: 0, onChange: (v) => setField("cpu.slow_time_s", v === 0 ? "auto" : String(v)) }), SP_JSX.jsx(ToggleRow, { label: "Core Boost", desc: "ON = 4.86 GHz boost. OFF = 3.20 GHz ultra-efficient base.", checked: Boolean(draft["cpu.boost"]), onChange: (v) => setField("cpu.boost", v) }), SP_JSX.jsx(SliderRow, { label: "Zen 4 Max Clock", desc: "2\u00D7 Big Cores (Max 4864 MHz; 4300 MHz trims peak voltage).", value: Number(draft["cpu.zen4_max_khz"] ?? 4863535) >= 4850000 ? 4864 : Math.round(Number(draft["cpu.zen4_max_khz"]) / 1000), min: 1600, max: 4864, step: 50, suffix: " MHz", reset: 4864, onChange: (v) => setField("cpu.zen4_max_khz", v >= 4850 ? 4863535 : v * 1000) }), SP_JSX.jsx(SliderRow, { label: "Zen 4c Max Clock", desc: "4\u00D7 Dense Cores (Max 3573 MHz).", value: Number(draft["cpu.zen4c_max_khz"] ?? 4863535) >= 3570000 ? 3573 : Math.round(Number(draft["cpu.zen4c_max_khz"]) / 1000), min: 1600, max: 3573, step: 50, suffix: " MHz", reset: 3573, onChange: (v) => setField("cpu.zen4c_max_khz", v >= 3570 ? 4863535 : v * 1000) }), SP_JSX.jsx(SliderRow, { label: "Temp Target (Tctl)", desc: "Stock 100 \u00B0C. 80\u201385 \u00B0C limits heat & fan speed.", value: Number(draft["cpu.thm_limit_c"] ?? 100), min: 65, max: 100, step: 1, suffix: " \u00B0C", reset: 100, onChange: (v) => setField("cpu.thm_limit_c", v) }), SP_JSX.jsx(SliderRow, { label: "VRM Current (TDC)", desc: "Sustained VRM current (Stock 54 A).", value: Number(draft["cpu.tdc_limit_a"] ?? 54), min: 20, max: 75, step: 1, suffix: " A", reset: 54, onChange: (v) => setField("cpu.tdc_limit_a", v) }), SP_JSX.jsx(SliderRow, { label: "VRM Peak (EDC)", desc: "Peak VRM current (Stock 105 A).", value: Number(draft["cpu.edc_limit_a"] ?? 105), min: 35, max: 130, step: 5, suffix: " A", reset: 105, onChange: (v) => setField("cpu.edc_limit_a", v) }), SP_JSX.jsx(SelectRow, { label: "SMU Bias", opts: OPTS.smuBias, value: draft["cpu.smu_perf_mode"] ?? "auto", onSelect: (v) => setField("cpu.smu_perf_mode", v) })] }), SP_JSX.jsxs(Accordion, { title: "Memory & SSD Guard", count: modCount("ssd.") + ["sys.swappiness", "sys.mem_latency_tune", "sys.thp"].filter((k) => draft[k] !== stock[k]).length, defaultOpen: false, children: [SP_JSX.jsx(ToggleRow, { label: "Memory & I/O Anti-Stutter", desc: "THP defrag=never, shmem hugepages, MGLRU 1s TTL, kswapd boost=0, timer pin & dirty caps.", checked: Boolean(draft["sys.mem_latency_tune"]), onChange: (v) => setField("sys.mem_latency_tune", v) }), SP_JSX.jsx(ToggleRow, { label: "NVMe Zero-Stutter I/O", desc: "Sets NVMe APST QoS to 0 \u00B5s (stops 100 ms deep-sleep stutters) + rq_affinity=2, wbt=0, 256K RA.", checked: Boolean(draft["ssd.nvme_low_latency"]), onChange: (v) => setField("ssd.nvme_low_latency", v) }), SP_JSX.jsx(ToggleRow, { label: "SSD Wear Guard", desc: "Enables noatime on /home & /var + weekly NVMe fstrim.", checked: Boolean(draft["ssd.wear_guard"]), onChange: (v) => setField("ssd.wear_guard", v) }), SP_JSX.jsx(ToggleRow, { label: "RAM System Logs", desc: "Keeps journald & gpu-trace logs in RAM instead of SSD writes.", checked: Boolean(draft["ssd.ram_logs"]), onChange: (v) => setField("ssd.ram_logs", v) }), SP_JSX.jsx(SliderRow, { label: "SSD Writeback", desc: "Dirty cache flush interval (Stock 5 s; 15\u201330 s merges small writes).", value: Number(draft["ssd.writeback_s"] ?? 5), min: 5, max: 60, step: 5, suffix: " s", reset: 5, onChange: (v) => setField("ssd.writeback_s", v) }), SP_JSX.jsx(SliderRow, { label: "VM Swappiness", desc: "ZRAM swap eagerness (Stock 60; 15\u201320 keeps games in DDR5 RAM).", value: Number(draft["sys.swappiness"] ?? 60), min: 0, max: 200, step: 5, reset: 60, onChange: (v) => setField("sys.swappiness", v) }), SP_JSX.jsx(SelectRow, { label: "Huge Pages (THP)", opts: OPTS.thp, value: draft["sys.thp"] ?? "always", onSelect: (v) => setField("sys.thp", v) })] }), SP_JSX.jsxs(Accordion, { title: "PCIe, Overlay & Latency", count: ["sys.pcie_aspm", "sys.pcie_mrrs_4096", "sys.net_bbr", "sys.nmi_watchdog", "sys.trim_bg_services", "sys.cpu_power_sensor_fix", "sys.split_lock_mitigate"].filter((k) => draft[k] !== stock[k]).length, defaultOpen: false, children: [SP_JSX.jsx(ToggleRow, { label: "PCIe 4096 B DMA Reads (MRRS)", desc: "Raises GPU (PCIe 4.0 x8) & NVMe MaxReadReq from 512 B \u2192 4096 B (8\u00D7 larger ReBAR/GTT reads).", checked: Boolean(draft["sys.pcie_mrrs_4096"]), onChange: (v) => setField("sys.pcie_mrrs_4096", v) }), SP_JSX.jsx(SelectRow, { label: "PCIe Power (ASPM)", opts: OPTS.aspm, value: draft["sys.pcie_aspm"] ?? "default", onSelect: (v) => setField("sys.pcie_aspm", v) }), SP_JSX.jsx(ToggleRow, { label: "TCP BBR + Fair Queue", desc: "Switches Linux TCP from cubic \u2192 BBR + fq for lower ping jitter & faster Steam downloads.", checked: Boolean(draft["sys.net_bbr"]), onChange: (v) => setField("sys.net_bbr", v) }), SP_JSX.jsx(ToggleRow, { label: "Disable NMI Watchdog", desc: "Stops periodic debug interrupts across all 12 threads.", checked: Number(draft["sys.nmi_watchdog"] ?? 1) === 0, onChange: (v) => setField("sys.nmi_watchdog", v ? 0 : 1) }), SP_JSX.jsx(ToggleRow, { label: "Pause Debug & Print Services", desc: "Stops gpu-trace, devkit, log-submitter & CUPS spooler.", checked: Boolean(draft["sys.trim_bg_services"]), onChange: (v) => setField("sys.trim_bg_services", v) }), SP_JSX.jsx(ToggleRow, { label: "Fix Overlay 0.0W CPU Sensor", desc: "Grants mangoapp read access to RAPL energy_uj.", checked: Boolean(draft["sys.cpu_power_sensor_fix"] ?? true), onChange: (v) => setField("sys.cpu_power_sensor_fix", v) }), SP_JSX.jsx(ToggleRow, { label: "Split-Lock Mitigation", desc: "Keep OFF so unaligned game instructions aren't throttled.", checked: Number(draft["sys.split_lock_mitigate"] ?? 0) === 1, onChange: (v) => setField("sys.split_lock_mitigate", v ? 1 : 0) })] }), SP_JSX.jsxs(Accordion, { title: "Bootloader [Reboot Req.]", count: (g.grub_od_enabled ? 1 : 0) + (b.grub_srso_off ? 1 : 0) + (b.grub_mitigations_off ? 1 : 0), defaultOpen: false, children: [SP_JSX.jsx(ToggleRow, { label: "GPU OverDrive Unlock", desc: `Unlocks UV/clock sliders via ppfeaturemask (${g.ppfeaturemask}).`, checked: g.grub_od_enabled, onChange: (en) => runAction(() => setBootFlagRpc("overdrive", en), false, "GRUB Updated", "Reboot once to apply.") }), (b.hdmi_frl_active || b.grub_hdmi_frl) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => runAction(() => setBootFlagRpc("hdmi-frl", false), false, "Removed Legacy HDMI FRL Flag", "Reboot once to restore VRR & fix 5 FPS stalls."), children: "\u26A0 Remove Legacy HDMI FRL Flag (Fixes 5 FPS Stalls)" }) })), SP_JSX.jsx(ToggleRow, { label: "Disable All CPU Mitigations", desc: `mitigations=off: disables STIBP/IBPB/SRSO/VMSCAPE (+2–6% free CPU perf/watt, dedicated gaming console; ${b.mitigations_off_active ? "Active" : "Stock"}).`, checked: Boolean(b.grub_mitigations_off), onChange: (en) => runAction(() => setBootFlagRpc("mitigations", en), false, "GRUB Updated", "Reboot once to apply.") }), SP_JSX.jsx(ToggleRow, { label: "Zen 4 SRSO Bypass Only", desc: `Bypasses Safe-RET overhead only (superseded if Mitigations OFF is enabled; ${b.srso_off_active ? "Active" : "Safe RET"}).`, checked: b.grub_srso_off, onChange: (en) => runAction(() => setBootFlagRpc("srso", en), false, "GRUB Updated", "Reboot once to apply.") }), (g.reboot_required_for_od || b.reboot_required_for_hdmi_frl || b.reboot_required_for_srso || b.reboot_required_for_mitigations) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => rebootRpc(), children: "Reboot Now" }) }))] }), SP_JSX.jsxs(DFL.PanelSection, { title: "Factory Reset", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => onResetAll(false), children: "Reset All to Factory Stock" }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => onResetAll(true), children: "Reset Everything + Scrub GRUB / EFI" }) })] })] })) : tab === "proton" ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "1. GE-Proton Runtime", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: { background: !hasGe || pr?.steam_restart_required_for_ge ? "rgba(251,191,36,.12)" : "rgba(16,185,129,.11)", border: `1px solid ${!hasGe || pr?.steam_restart_required_for_ge ? "rgba(251,191,36,.42)" : "rgba(52,211,153,.35)"}`, borderRadius: 6, padding: "7px 9px", fontSize: 10.8, lineHeight: 1.38, width: "100%", boxSizing: "border-box" }, children: [SP_JSX.jsx("div", { style: { color: !hasGe || pr?.steam_restart_required_for_ge ? "#fbbf24" : "#6ee7b7", fontWeight: 700 }, children: !hasGe ? "GE-Proton Not Installed" : pr?.steam_restart_required_for_ge ? `Restart Steam to Load ${(pr.ge_protons ?? [])[0]}` : `✓ Ready: ${(pr?.ge_protons ?? []).join(", ")}` }), SP_JSX.jsx("div", { style: { opacity: 0.86, marginTop: 2 }, children: !hasGe ? "Install below to unlock FSR 4, CAS sharpening, DLL upgrades & Native Wayland." : pr?.steam_restart_required_for_ge ? "Steam scans compatibilitytools.d at startup." : "Per game: Gear ⚙️ → Properties → Compatibility → select GE-Proton." }), geBusy && (SP_JSX.jsxs("div", { style: { marginTop: 6 }, children: [SP_JSX.jsxs("div", { style: { fontSize: 10.5, color: "#93c5fd", marginBottom: 3 }, children: [ge.detail, " (", ge.pct, "%)"] }), SP_JSX.jsx("div", { style: { width: "100%", height: 5, background: "rgba(255,255,255,.14)", borderRadius: 3, overflow: "hidden" }, children: SP_JSX.jsx("div", { style: { width: `${Math.max(4, ge.pct)}%`, height: "100%", background: "#34d399" } }) })] })), ge.status === "error" && ge.detail && SP_JSX.jsx("div", { style: { color: "#fca5a5", marginTop: 4 }, children: ge.detail })] }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", disabled: geBusy, onClick: async () => sync(await installGeProtonRpc(), false), children: geBusy ? `Installing (${ge.pct}%)...` : hasGe ? "Check for GE-Proton Update" : "Install Latest GE-Proton (~500 MB)" }) }), hasGe && pr?.steam_restart_required_for_ge && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => restartSteamRpc(), children: "Restart Steam Client Now" }) }))] }), SP_JSX.jsxs(Accordion, { title: "2. Upscaling (Per-Game / Default)", count: upMods, defaultOpen: true, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: { background: appId ? "rgba(16,185,129,.12)" : "rgba(255,255,255,.06)", border: `1px solid ${appId ? "rgba(52,211,153,.35)" : "rgba(255,255,255,.14)"}`, borderRadius: 6, padding: "6px 9px", fontSize: 10.8, width: "100%", boxSizing: "border-box" }, children: [SP_JSX.jsx("b", { style: { color: appId ? "#6ee7b7" : "#e5e7eb" }, children: appId ? `Active Game: ${gameTitle}` : "Scope: Global Default" }), SP_JSX.jsx("div", { style: { opacity: 0.82, marginTop: 2 }, children: appId ? (hasOverride ? "Saved specifically for this game." : "Using Global Default — toggle any option to override for this game.") : "Inherited by all games without a per-game override." })] }) }), SP_JSX.jsx(SelectRow, { label: "Force Render Resolution", desc: "Live via Gamescope + saved for next launch", opts: OPTS.res, value: curUp.force_render_res ?? "native", onSelect: (v) => setUpscaler("force_render_res", v) }), SP_JSX.jsx(SelectRow, { label: "Spatial Upscaler (Gamescope)", desc: "Live on-the-fly upscaler when sub-native", opts: OPTS.gsFilter, value: curUp.gamescope_upscaler ?? "default", onSelect: (v) => setUpscaler("gamescope_upscaler", v) }), ["fsr", "nis", "sgsr"].includes(String(curUp.gamescope_upscaler)) && (SP_JSX.jsx(SliderRow, { label: "\u21B3 Spatial Sharpness", desc: "Live \u00B7 0 = sharpest, 5 = default, 20 = softest.", value: Number(curUp.gamescope_sharpness ?? 5), min: 0, max: 20, step: 1, reset: 5, onChange: (v) => setUpscaler("gamescope_sharpness", v, 120) })), SP_JSX.jsx(SliderRow, { label: "FidelityFX CAS Sharpen", desc: hasGe ? "Next launch · Vulkan CAS via vkBasalt (Home toggles)." : `🔒 ${geLockMsg}`, disabled: !hasGe, value: Number(curUp.cas_sharpen ?? 0), min: 0, max: 100, step: 10, suffix: "%", reset: 0, onChange: (v) => setUpscaler("cas_sharpen", v, 140) }), SP_JSX.jsx(ToggleRow, { label: "FSR 4 AI Upgrade (RDNA3)", desc: hasGe ? "Upgrades DX12 FSR 3.1 games to AI FSR 4 INT8." : geLockMsg, disabled: !hasGe, checked: Boolean(curUp.fsr4_rdna3), onChange: (v) => setUpscaler("fsr4_rdna3", v) }), hasGe && Boolean(curUp.fsr4_rdna3) && SP_JSX.jsx(ToggleRow, { label: "\u21B3 FSR 4 Watermark", desc: "Top-left confirmation HUD.", checked: Boolean(curUp.fsr4_hud), onChange: (v) => setUpscaler("fsr4_hud", v) }), SP_JSX.jsx(ToggleRow, { label: "Upgrade FSR 3.1 & XeSS DLLs", desc: hasGe ? "Swaps bundled upscaler DLLs to newest SDK." : geLockMsg, disabled: !hasGe, checked: Boolean(curUp.upscaler_dll_upgrade), onChange: (v) => setUpscaler("upscaler_dll_upgrade", v) }), SP_JSX.jsx(ToggleRow, { label: "Unlock DLSS / NVAPI (OptiScaler)", desc: "Only for games with OptiScaler / FG mod files.", checked: Boolean(curUp.dlss_nvapi), onChange: (v) => setUpscaler("dlss_nvapi", v) }), hasOverride && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: async () => {
                                        if (!appId)
                                            return;
                                        setSteamResOverride(appId, String(globalUp.force_render_res || "native"));
                                        setUpscalers((p) => { const c = { ...p }; delete c[appId]; return c; });
                                        sync(await resetGameUpscalerRpc(appId), false);
                                    }, children: "Reset Game to Global Default" }) }))] }), SP_JSX.jsxs(Accordion, { title: "3. Vulkan & 8 GB VRAM", count: vkMods, defaultOpen: true, children: [SP_JSX.jsx(ToggleRow, { label: "8 GB VRAM Spill Guard", desc: "VKD3D_CONFIG=no_upload_hvv saves 0.5\u20131.2 GB VRAM in DX12.", checked: Boolean(draft["proton.vkd3d_8gb_vram"]), onChange: (v) => setField("proton.vkd3d_8gb_vram", v) }), SP_JSX.jsx(ToggleRow, { label: "RADV NIR Shader Cache", desc: "Caches compiled RADV NIR shaders to cut compile stutters.", checked: Boolean(draft["proton.radv_nircache"]), onChange: (v) => setField("proton.radv_nircache", v) }), SP_JSX.jsx(ToggleRow, { label: "Async GPU DMA Queue", desc: "Uses dedicated SDMA engines for background texture uploads.", checked: Boolean(draft["proton.radv_transfer_queue"]), onChange: (v) => setField("proton.radv_transfer_queue", v) }), SP_JSX.jsx(SelectRow, { label: "Mesa Shader Cache Size", opts: OPTS.cache, value: draft["proton.shader_cache_gb"] ?? "default", onSelect: (v) => setField("proton.shader_cache_gb", v) }), SP_JSX.jsx(SelectRow, { label: "AMD Vulkan Anti-Lag 2", opts: OPTS.antiLag, value: draft["proton.mesa_anti_lag"] ?? "auto", disabled: !pr?.mesa_anti_lag_available, disabledReason: "VkLayer_MESA_anti_lag missing.", onSelect: (v) => setField("proton.mesa_anti_lag", v) })] }), SP_JSX.jsxs(Accordion, { title: "4. Sync, Wayland & Pacing", count: syncMods, defaultOpen: false, children: [SP_JSX.jsx(ToggleRow, { label: "Kernel 7.2 NTSync", desc: "Fast native /dev/ntsync synchronization.", disabled: !pr?.ntsync_available, checked: Boolean(draft["proton.ntsync"]), onChange: (v) => setField("proton.ntsync", v) }), SP_JSX.jsx(ToggleRow, { label: "Native Wine Wayland", desc: hasGe ? "Desktop Mode only (Gaming Mode uses Gamescope WSI)." : geLockMsg, disabled: !hasGe, checked: Boolean(draft["proton.wayland"]), onChange: (v) => setField("proton.wayland", v) }), hasGe && Boolean(draft["proton.wayland"]) && SP_JSX.jsx(ToggleRow, { label: "\u21B3 Wayland HDR", desc: "Enables PROTON_ENABLE_HDR=1.", checked: Boolean(draft["proton.wayland_hdr"]), onChange: (v) => setField("proton.wayland_hdr", v) }), SP_JSX.jsx(SelectRow, { label: "Driver Frame Pacing", opts: OPTS.pace, value: draft["proton.dxvk_frame_pace"] ?? "off", onSelect: (v) => setField("proton.dxvk_frame_pace", v) })] }), SP_JSX.jsx(DFL.PanelSection, { title: "Reset Global Proton", children: SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => {
                                    const next = { ...draft };
                                    for (const k of Object.keys(stock))
                                        if (k.startsWith("proton."))
                                            next[k] = stock[k];
                                    setDraft(next);
                                    pendingRef.current = next;
                                    commit(next, persist, true);
                                }, children: "Reset Steps 3 & 4 to Stock" }) }) })] })) : (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "Live Runtime Status", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Focusable, { tabIndex: 0, focusClassName: "focused", className: "optml-card", onActivate: () => { }, style: { background: diag.game_pid ? "rgba(16,185,129,.12)" : "rgba(255,255,255,.05)", border: `1px solid ${diag.game_pid ? "rgba(52,211,153,.35)" : "rgba(255,255,255,.14)"}`, borderRadius: 6, padding: "8px 10px", fontSize: 10.8, lineHeight: 1.4, width: "100%", boxSizing: "border-box" }, children: diag.game_pid ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs("b", { style: { color: "#6ee7b7" }, children: ["\u25CF ", gameTitle, " (", diag.game_exe || `PID ${diag.game_pid}`, ")"] }), SP_JSX.jsxs("div", { children: ["Proton: ", diag.proton_used || "Default", " ", diag.is_ge_proton_used ? "(GE/Custom ✓)" : "(Stock)", " \u00B7 ", diag.graphics_api] }), (diag.window_res || diag.display_res) && (SP_JSX.jsxs("div", { children: ["Real Res: ", SP_JSX.jsx("b", { children: diag.window_res || "?" }), " \u2192 ", SP_JSX.jsx("b", { children: diag.display_res || "?" }), diag.gamescope_filter ? ` · ${diag.gamescope_filter}${diag.gamescope_sharpness !== null && diag.gamescope_sharpness !== undefined && ["FSR", "NIS", "SGSR"].includes(diag.gamescope_filter) ? ` (Sharp ${diag.gamescope_sharpness})` : ""}` : ""] }))] })) : (SP_JSX.jsxs("div", { children: [SP_JSX.jsx("b", { children: "\u25CB No Game Running" }), " \u2014 launch a game to verify active Proton & Upscaler hooks."] })) }) }), diag.hw_telemetry && (diag.hw_telemetry.gpu_power_w !== undefined || diag.hw_telemetry.gpu_edge_c !== undefined) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs(DFL.Focusable, { tabIndex: 0, focusClassName: "focused", className: "optml-card", onActivate: () => { }, style: { background: "rgba(255,255,255,.04)", border: "1px solid rgba(255,255,255,.12)", borderRadius: 6, padding: "6px 9px", fontSize: 10.5, lineHeight: 1.45, width: "100%", boxSizing: "border-box" }, children: [SP_JSX.jsx("div", { style: { fontWeight: 700, color: "#93c5fd", marginBottom: 2 }, children: "Silicon Snapshot (On-Demand \u00B7 0% Polling)" }), SP_JSX.jsxs("div", { children: ["GPU: ", SP_JSX.jsxs("b", { children: [diag.hw_telemetry.gpu_sclk_mhz ?? 0, " MHz"] }), " \u00B7 VRAM: ", SP_JSX.jsxs("b", { children: [diag.hw_telemetry.gpu_mclk_mhz ?? 0, " MHz"] }), " \u00B7 ", diag.hw_telemetry.gpu_vddgfx_mv ?? 0, " mV \u00B7 ", SP_JSX.jsxs("b", { children: [diag.hw_telemetry.gpu_power_w ?? 0, " W"] })] }), SP_JSX.jsxs("div", { children: ["Temps: Edge ", SP_JSX.jsxs("b", { children: [diag.hw_telemetry.gpu_edge_c ?? "?", "\u00B0C"] }), " \u00B7 Hotspot ", SP_JSX.jsxs("b", { children: [diag.hw_telemetry.gpu_hotspot_c ?? "?", "\u00B0C"] }), " \u00B7 VRAM ", SP_JSX.jsxs("b", { children: [diag.hw_telemetry.gpu_mem_c ?? "?", "\u00B0C"] }), diag.hw_telemetry.cpu_temp_c !== undefined ? SP_JSX.jsxs(SP_JSX.Fragment, { children: [" \u00B7 CPU ", SP_JSX.jsxs("b", { children: [diag.hw_telemetry.cpu_temp_c, "\u00B0C"] })] }) : null] })] }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => refresh(false), children: "Refresh Status" }) })] }), (diag.recommendations?.length ?? 0) > 0 && (SP_JSX.jsx(DFL.PanelSection, { title: `Optimization Tips (${diag.recommendations.length})`, children: diag.recommendations.map((it, i) => SP_JSX.jsx(DiagCard, { item: it }, i)) })), diag.game_items.length > 0 && (SP_JSX.jsx(DFL.PanelSection, { title: "Active Game & Proton Hooks", children: diag.game_items.map((it, i) => SP_JSX.jsx(DiagCard, { item: it }, i)) })), SP_JSX.jsx(DFL.PanelSection, { title: "Hardware & Kernel State", children: diag.hardware_items.map((it, i) => SP_JSX.jsx(DiagCard, { item: it, stockLabel: "STOCK" }, i)) })] }))] }));
}
var index = definePlugin(() => ({
    name: "OPTML Tuning",
    titleView: SP_JSX.jsx("div", { className: DFL.staticClasses.Title, children: "OPTML Tuning" }),
    content: SP_JSX.jsx(OptmlPanel, {}),
    icon: SP_JSX.jsx(FaSlidersH, {}),
    onDismount() { },
}));

export { index as default };
//# sourceMappingURL=index.js.map

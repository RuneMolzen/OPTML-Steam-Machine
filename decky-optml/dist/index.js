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
const restartSteamClientRpc = callable("restart_steam_client");
const rebootSystemRpc = callable("reboot_system");
const FORCE_RENDER_RES_OPTIONS = [
    {
        data: "native",
        label: "Native Display Resolution (Off)",
        hint: "Game renders at full monitor resolution (or Steam's default).",
    },
    {
        data: "2560x1440",
        label: "2560×1440 (1440p → 4K / UW Upscale)",
        hint: "Forces max 2560×1440 render resolution in Steam/Gamescope (restart game to apply).",
    },
    {
        data: "2560x1080",
        label: "2560×1080 (21:9 Ultrawide Upscale)",
        hint: "Ideal for 3440×1440 (21:9) displays: ~45% fewer pixels in Hades II & non-FSR games, upscaled cleanly to 3440×1440!",
    },
    {
        data: "1920x1080",
        label: "1920×1080 (1080p High-FPS Upscale)",
        hint: "Halves or quarters GPU pixel load for high-refresh 120–360Hz gaming; pair with Gamescope FSR 1 or SGSR.",
    },
    {
        data: "1600x900",
        label: "1600×900 (900p Performance Upscale)",
        hint: "Aggressive GPU load reduction for heavy AAA games without built-in upscalers.",
    },
    {
        data: "1280x720",
        label: "1280×720 (720p Ultra-Performance)",
        hint: "Maximum FPS / integer-friendly upscale for ultra-demanding titles.",
    },
];
const GAMESCOPE_UPSCALER_OPTIONS = [
    {
        data: "default",
        label: "Standard Linear (Default)",
        hint: "Standard bilinear compositor scaling.",
    },
    {
        data: "fsr",
        label: "AMD FSR 1.0 (Spatial Edge-Adaptive)",
        hint: "Forces hardware AMD FSR 1.0 upscaling + RCAS in Gamescope on ANY game rendered below monitor resolution (e.g. Hades II).",
    },
    {
        data: "sgsr",
        label: "SGSR 1 + RCAS (Crisp & Fast)",
        hint: "Snapdragon Game Super Resolution single-pass spatial upscaler — very low GPU overhead & clean 2D/UI edges.",
    },
    {
        data: "nis",
        label: "NVIDIA NIS v1.0.3 (Directional)",
        hint: "Directional spatial upscaler & sharpener running natively on AMD RDNA3 compute.",
    },
    {
        data: "nearest",
        label: "Pixel / Integer (Retro & 2D Pixel Art)",
        hint: "Zero-blur nearest-neighbor scaling for pixel-art games.",
    },
];
const SHADER_CACHE_OPTIONS = [
    {
        data: "default",
        label: "Default (~1 GB)",
        hint: "Standard Mesa on-disk shader cache size; may evict old shaders across large DX12 libraries.",
    },
    {
        data: "4g",
        label: "4 GB",
        hint: "Expanded RADV Vulkan shader cache to prevent shader eviction & recompilation hitches.",
    },
    {
        data: "10g",
        label: "10 GB (Recommended)",
        hint: "Keeps compiled RDNA3 pipelines cached across many AAA Unreal Engine 5 / DX12 titles.",
    },
    {
        data: "20g",
        label: "20 GB (Large Library)",
        hint: "Maximum persistent shader cache retention so games never recompile shaders twice.",
    },
];
const ANTI_LAG_OPTIONS = [
    {
        data: "auto",
        label: "Auto (Game Controlled)",
        hint: "Only engages when a game natively calls VK_AMD_anti_lag.",
    },
    {
        data: "force_on",
        label: "Force Universal Low-Latency (Recommended)",
        hint: "Enables VK_LAYER_MESA_anti_lag AND forces DXVK/VKD3D 1-frame latency queue + sleep in ALL games (incl. Hades II). Auto-bypassed when FSR 4 is active.",
    },
    {
        data: "force_off",
        label: "Force Disable",
        hint: "Completely disables the Mesa Anti-Lag 2 Vulkan layer for maximum compatibility.",
    },
];
const DXVK_PACE_OPTIONS = [
    {
        data: "off",
        label: "Off (Uncapped / Steam Limiter)",
        hint: "Leaves frame limiting to the game or SteamOS Gamescope.",
    },
    {
        data: "low_latency",
        label: "Low-Latency Sleep Only (Uncapped)",
        hint: "Enables DXVK_LATENCY_SLEEP=1 to reduce render-queue input lag without capping FPS.",
    },
    {
        data: "30",
        label: "30 FPS Driver Cap + Latency Sleep",
        hint: "Engine-side DXVK/VKD3D 30 FPS cap — noticeably lower input lag than external compositor caps.",
    },
    {
        data: "40",
        label: "40 FPS Driver Cap (120Hz Sweet-Spot)",
        hint: "Even 3:1 frame pacing on 120Hz VRR/TV displays with minimal input latency.",
    },
    {
        data: "60",
        label: "60 FPS Driver Cap + Latency Sleep",
        hint: "Consistent 16.67ms frametimes with lower input lag & GPU power draw.",
    },
    {
        data: "120",
        label: "120 FPS Driver Cap + Latency Sleep",
        hint: "Caps high-refresh menus/games cleanly inside DXVK/VKD3D to prevent coil whine & VRR overshoot.",
    },
];
const GPU_PROFILE_OPTIONS = [
    {
        data: "default",
        label: "Default (Bootup)",
        hint: "Standard factory clock behavior; drops GPU & cache clocks immediately on brief pauses.",
    },
    {
        data: "3d_fullscreen",
        label: "3D Fullscreen (Gaming)",
        hint: "Keeps GPU & Infinity Cache clocks awake slightly longer; prevents frame-pacing dips in games.",
    },
    {
        data: "vr",
        label: "VR (Low Latency)",
        hint: "Prioritizes strict frame-time consistency and rapid GPU clock wake-up.",
    },
    {
        data: "compute",
        label: "Compute (Min 1000 MHz)",
        hint: "Holds active GPU clock >= 1000 MHz under load; eliminates shader-compilation clock drops.",
    },
    {
        data: "window_3d",
        label: "Windowed 3D",
        hint: "Balanced boost hysteresis for lighter or composited 3D workloads.",
    },
    {
        data: "power_saving",
        label: "Power Saving",
        hint: "Suppresses aggressive boost jumps to save watts in 2D, retro, or indie games.",
    },
    {
        data: "video",
        label: "Video Playback",
        hint: "Tuned for smooth hardware video decoding at minimal GPU power.",
    },
];
const DPM_OPTIONS = [
    {
        data: "auto",
        label: "Auto (Recommended)",
        hint: "Dynamic GPU scaling from 2W GFXOFF sleep up to full OverDrive boost.",
    },
    {
        data: "high",
        label: "Force High",
        hint: "Locks GPU & VRAM to maximum clocks (disables idle power saving; for benchmarking only).",
    },
    {
        data: "low",
        label: "Force Low",
        hint: "Locks GPU & VRAM to minimum clocks for maximum desktop/download power saving.",
    },
];
const SCX_OPTIONS = [
    {
        data: "off",
        label: "Off (Stock Linux EEVDF)",
        hint: "Standard kernel scheduler without SteamOS LAVD deadline/hybrid rules.",
    },
    {
        data: "autopilot",
        label: "LAVD Autopilot (Adaptive)",
        hint: "Automatically switches between Powersave, Balanced & Performance based on live CPU load.",
    },
    {
        data: "performance",
        label: "LAVD Performance (Best 1% Lows)",
        hint: "Prioritizes 4.86 GHz Zen 4 cores for game threads and disables core compaction.",
    },
    {
        data: "balanced",
        label: "LAVD Balanced",
        hint: "Low-latency game scheduling while compacting idle threads to save power.",
    },
    {
        data: "powersave",
        label: "LAVD Powersave (Core Compaction)",
        hint: "Packs threads onto minimal Zen 4c cores so unused Zen 4 cores stay in deep CC6 sleep.",
    },
];
const EPP_OPTIONS = [
    {
        data: "performance",
        label: "Performance",
        hint: "Fastest CPU frequency ramp-up to max boost; best for CPU-heavy games.",
    },
    {
        data: "balance_performance",
        label: "Balance Performance (Stock)",
        hint: "Balanced boost responsiveness with normal idle downclocking.",
    },
    {
        data: "dynamic",
        label: "Dynamic Auto-EPP",
        hint: "Hardware driver automatically adapts EPP between power saving and boost by load.",
    },
    {
        data: "balance_power",
        label: "Balance Power (Efficient)",
        hint: "Favors lower voltage/clocks in part-load; noticeably lowers CPU watts with minor FPS impact.",
    },
    {
        data: "power",
        label: "Power Saver",
        hint: "Keeps CPU near base/minimum clocks for maximum energy saving.",
    },
];
const SMU_BIAS_OPTIONS = [
    {
        data: "auto",
        label: "Auto (Stock)",
        hint: "Standard SMU boost setpoint curve.",
    },
    {
        data: "max_performance",
        label: "Max Performance",
        hint: "Instructs CPU SMU to favor higher sustained CCLK boost setpoints.",
    },
    {
        data: "power_saving",
        label: "Power Saving",
        hint: "Instructs CPU SMU to favor higher energy efficiency per watt.",
    },
];
const ASPM_OPTIONS = [
    {
        data: "default",
        label: "Default (BIOS)",
        hint: "Uses factory motherboard PCIe link power policy.",
    },
    {
        data: "performance",
        label: "Performance (No Link Sleep)",
        hint: "Keeps PCIe Gen4 links (GPU/NVMe/Wi-Fi) awake to eliminate wake-up latency.",
    },
    {
        data: "powersave",
        label: "Powersave (L1 Substates)",
        hint: "Puts idle PCIe links into low-power L1 states; saves watts with negligible gaming impact.",
    },
    {
        data: "powersupersave",
        label: "Power Super-Save (Deep L1.2)",
        hint: "Deepest PCIe link sleep for maximum idle/media energy savings.",
    },
];
const THP_OPTIONS = [
    {
        data: "always",
        label: "always (Stock)",
        hint: "Uses 2 MB memory pages globally to speed up RAM address lookups.",
    },
    {
        data: "madvise",
        label: "madvise (Game-Requested Only)",
        hint: "Uses 2 MB pages only when Proton/games request them; can reduce background RAM overhead.",
    },
    {
        data: "never",
        label: "never",
        hint: "Disables 2 MB huge pages (standard 4 KB pages only).",
    },
];
function findScrollParent(el) {
    let cur = el?.parentElement ?? null;
    while (cur) {
        const st = window.getComputedStyle(cur);
        if (/(auto|scroll)/.test(st.overflowY) && cur.scrollHeight > cur.clientHeight) {
            return cur;
        }
        cur = cur.parentElement;
    }
    return null;
}
function focusGamepadNode(el) {
    if (!el)
        return;
    try {
        const trees = DFL.getGamepadNavigationTrees?.() ?? [];
        const visit = (node) => {
            if (!node)
                return null;
            const dom = node.m_element || node.Element;
            if (dom && dom === el)
                return node;
            const children = node.m_rgChildren || [];
            for (const ch of children) {
                const exact = visit(ch);
                if (exact)
                    return exact;
            }
            if (dom && el.contains(dom))
                return node;
            return null;
        };
        for (const t of trees) {
            const hit = visit(t?.Root || t?.m_Root);
            if (hit && typeof hit.BTakeFocus === "function") {
                hit.BTakeFocus(2);
                return;
            }
        }
    }
    catch {
        // Fallback to DOM focus below
    }
    el.focus({ preventScroll: true });
}
function InlineSelectField({ label, description, options, value, placeholder, disabled = false, disabledReason, onSelect, }) {
    const [open, setOpen] = SP_REACT.useState(false);
    const triggerRef = SP_REACT.useRef(null);
    const activeBtnRef = SP_REACT.useRef(null);
    const current = options.find((o) => o.data === value);
    const buttonText = current ? current.label : placeholder || "Select...";
    const mergedDesc = disabled && disabledReason
        ? disabledReason
        : current
            ? description
                ? `${description} — ${current.hint}`
                : current.hint
            : description;
    SP_REACT.useEffect(() => {
        if (disabled && open) {
            setOpen(false);
        }
    }, [disabled, open]);
    const closeAndRestoreFocus = () => {
        const triggerEl = triggerRef.current;
        const scroller = findScrollParent(triggerEl);
        const savedTop = scroller ? scroller.scrollTop : null;
        setOpen(false);
        const restore = () => {
            if (scroller && savedTop !== null) {
                scroller.scrollTop = savedTop;
            }
            focusGamepadNode(triggerEl);
        };
        requestAnimationFrame(() => {
            restore();
            setTimeout(restore, 30);
        });
    };
    SP_REACT.useEffect(() => {
        if (open && activeBtnRef.current) {
            const target = activeBtnRef.current;
            requestAnimationFrame(() => {
                focusGamepadNode(target);
                target.scrollIntoView({ block: "nearest" });
            });
        }
    }, [open]);
    return (SP_JSX.jsxs("div", { style: { width: "100%", opacity: disabled ? 0.48 : 1 }, children: [SP_JSX.jsx(DFL.Field, { ref: triggerRef, label: label, description: disabled && disabledReason ? (SP_JSX.jsx("span", { style: { color: "#fbbf24" }, children: disabledReason })) : (mergedDesc), focusable: !disabled, highlightOnFocus: !disabled, childrenLayout: "below", bottomSeparator: open && !disabled ? "none" : "standard", onActivate: () => {
                    if (disabled)
                        return;
                    if (open)
                        closeAndRestoreFocus();
                    else
                        setOpen(true);
                }, onClick: () => {
                    if (disabled)
                        return;
                    if (open)
                        closeAndRestoreFocus();
                    else
                        setOpen(true);
                }, children: SP_JSX.jsxs("div", { style: {
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        background: open ? "rgba(255,255,255,0.16)" : "rgba(255,255,255,0.09)",
                        borderRadius: "4px",
                        padding: "6px 10px",
                        fontSize: "12px",
                        fontWeight: 500,
                    }, children: [SP_JSX.jsx("span", { children: buttonText }), SP_JSX.jsx("span", { style: { opacity: 0.75, marginLeft: "8px" }, children: disabled ? "🔒" : open ? "▲" : "▼" })] }) }), open && !disabled && (SP_JSX.jsx(DFL.Focusable, { "flow-children": "column", onCancel: (e) => {
                    e.stopPropagation();
                    e.preventDefault();
                    closeAndRestoreFocus();
                }, style: {
                    display: "flex",
                    flexDirection: "column",
                    gap: "4px",
                    padding: "4px 0 10px 8px",
                    borderLeft: "2px solid rgba(110, 231, 183, 0.55)",
                    marginBottom: "6px",
                }, children: options.map((opt, idx) => {
                    const isSelected = opt.data === value || (!current && idx === 0);
                    return (SP_JSX.jsxs(DFL.DialogButton, { ref: isSelected ? activeBtnRef : undefined, style: {
                            textAlign: "left",
                            padding: "7px 10px",
                            background: opt.data === value ? "rgba(110, 231, 183, 0.18)" : undefined,
                        }, onClick: (e) => {
                            e.stopPropagation();
                            onSelect(opt.data);
                            closeAndRestoreFocus();
                        }, children: [SP_JSX.jsx("div", { style: { fontSize: "12px", fontWeight: 600 }, children: opt.data === value ? `● ${opt.label}` : opt.label }), SP_JSX.jsx("div", { style: {
                                    fontSize: "10.5px",
                                    opacity: 0.8,
                                    fontWeight: 400,
                                    lineHeight: "1.3",
                                    marginTop: "2px",
                                    whiteSpace: "normal",
                                }, children: opt.hint })] }, opt.data));
                }) }))] }));
}
function AccordionSection({ title, modifiedCount = 0, defaultOpen = true, children }) {
    const [expanded, setExpanded] = SP_REACT.useState(defaultOpen);
    const hdrRef = SP_REACT.useRef(null);
    const toggle = () => {
        const hdr = hdrRef.current;
        const scroller = findScrollParent(hdr);
        const savedTop = scroller ? scroller.scrollTop : null;
        setExpanded((prev) => !prev);
        requestAnimationFrame(() => {
            if (scroller && savedTop !== null)
                scroller.scrollTop = savedTop;
            focusGamepadNode(hdr);
        });
    };
    return (SP_JSX.jsxs("div", { style: { marginTop: "6px" }, children: [SP_JSX.jsx(DFL.Field, { ref: hdrRef, focusable: true, highlightOnFocus: true, padding: "compact", bottomSeparator: expanded ? "thick" : "standard", onActivate: toggle, onClick: toggle, label: SP_JSX.jsxs("div", { style: {
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        width: "100%",
                        fontWeight: 700,
                        fontSize: "12px",
                        letterSpacing: "0.03em",
                        textTransform: "uppercase",
                        color: "#e5e7eb",
                    }, children: [SP_JSX.jsxs("span", { children: [title, modifiedCount > 0 && (SP_JSX.jsxs("span", { style: { color: "#6ee7b7", marginLeft: "6px", fontWeight: 600 }, children: ["\u2022 ", modifiedCount] }))] }), SP_JSX.jsx("span", { style: { opacity: 0.75, marginLeft: "8px" }, children: expanded ? "▾" : "▸" })] }) }), expanded && SP_JSX.jsx(DFL.PanelSection, { children: children })] }));
}
function khzToZen4Mhz(khz) {
    return khz >= 4850000 ? 4864 : Math.round(khz / 1000);
}
function zen4MhzToKhz(mhz) {
    return mhz >= 4850 ? 4863535 : mhz * 1000;
}
function khzToZen4cMhz(khz) {
    return khz >= 3570000 ? 3573 : Math.round(khz / 1000);
}
function zen4cMhzToKhz(mhz) {
    return mhz >= 3570 ? 4863535 : mhz * 1000;
}
function configsMatch(a, b, stock) {
    for (const k of Object.keys(stock)) {
        if ((a[k] ?? stock[k]) !== (b[k] ?? stock[k])) {
            return false;
        }
    }
    return true;
}
function nextDefaultPresetName(presets) {
    const used = new Set(presets.map((p) => p.name.trim().toLowerCase()));
    let n = 1;
    while (used.has(`preset ${n}`)) {
        n += 1;
    }
    return `Preset ${n}`;
}
function summarizePreset(cfg, stock) {
    const parts = [];
    if (cfg["gpu.vddgfx_offset_mv"] !== stock["gpu.vddgfx_offset_mv"]) {
        parts.push(`${cfg["gpu.vddgfx_offset_mv"]}mV UV`);
    }
    if (cfg["gpu.sclk_max_mhz"] !== stock["gpu.sclk_max_mhz"]) {
        parts.push(`${cfg["gpu.sclk_max_mhz"]}MHz GPU`);
    }
    if (cfg["gpu.mclk_max_mhz"] !== stock["gpu.mclk_max_mhz"]) {
        parts.push(`${cfg["gpu.mclk_max_mhz"]}MHz VRAM`);
    }
    if (cfg["gpu.power_cap_w"] !== stock["gpu.power_cap_w"]) {
        parts.push(`${cfg["gpu.power_cap_w"]}W TGP`);
    }
    if (cfg["cpu.stapm_limit_w"] !== stock["cpu.stapm_limit_w"] ||
        cfg["cpu.slow_limit_w"] !== stock["cpu.slow_limit_w"] ||
        cfg["cpu.fast_limit_w"] !== stock["cpu.fast_limit_w"]) {
        parts.push(`CPU ${cfg["cpu.stapm_limit_w"]}/${cfg["cpu.slow_limit_w"]}/${cfg["cpu.fast_limit_w"]}W`);
    }
    if (cfg["cpu.scx_scheduler"] !== stock["cpu.scx_scheduler"]) {
        parts.push(`LAVD:${cfg["cpu.scx_scheduler"]}`);
    }
    if (cfg["fan.system_rpm"] !== stock["fan.system_rpm"]) {
        parts.push(`Fan ${cfg["fan.system_rpm"]}RPM`);
    }
    if (cfg["proton.vkd3d_8gb_vram"]) {
        parts.push("8GB-Guard");
    }
    if (cfg["proton.ntsync"]) {
        parts.push("NTSync");
    }
    if (parts.length === 0) {
        const diffCount = Object.keys(stock).filter((k) => (cfg[k] ?? stock[k]) !== stock[k]).length;
        return diffCount === 0 ? "Factory Stock values" : `${diffCount} custom setting(s)`;
    }
    return parts.slice(0, 5).join(" · ");
}
const DEFAULT_GAME_UPSCALER = {
    fsr4_rdna3: false,
    fsr4_hud: false,
    upscaler_dll_upgrade: false,
    dlss_nvapi: false,
    force_render_res: "native",
    gamescope_upscaler: "default",
    gamescope_sharpness: 5,
    cas_sharpen: 0,
    wine_fsr: "off",
    wine_fsr_strength: 2,
};
function countGameUpscalerMods(gs) {
    if (!gs)
        return 0;
    let n = 0;
    if (gs.fsr4_rdna3)
        n += 1;
    if (gs.upscaler_dll_upgrade)
        n += 1;
    if (gs.dlss_nvapi)
        n += 1;
    if (gs.force_render_res && gs.force_render_res !== "native")
        n += 1;
    if (gs.gamescope_upscaler && gs.gamescope_upscaler !== "default")
        n += 1;
    if (Number(gs.cas_sharpen ?? 0) > 0)
        n += 1;
    if (gs.wine_fsr && gs.wine_fsr !== "off")
        n += 1;
    return n;
}
function setSteamAppResolutionOverride(appId, resVal) {
    if (!appId || appId === "_default")
        return false;
    try {
        const sc = window.SteamClient;
        if (sc?.Apps?.SetAppResolutionOverride) {
            const target = !resVal || resVal === "native" ? "Default" : resVal;
            sc.Apps.SetAppResolutionOverride(Number(appId), target);
            return true;
        }
    }
    catch {
        // Ignore if SteamClient API unavailable
    }
    return false;
}
function getLiveRouterApp() {
    try {
        const mainApp = DFL.Router?.MainRunningApp;
        const rawId = mainApp?.appid ?? DFL.Router?.MainRunningAppID;
        if (rawId && Number(rawId) > 0) {
            return {
                app_id: String(rawId),
                name: String(mainApp?.display_name || mainApp?.sort_as || `App ${rawId}`),
            };
        }
    }
    catch {
        // Ignore if Router store is unavailable
    }
    return null;
}
function OptmlPanel() {
    const [activeTab, setActiveTab] = SP_REACT.useState("hardware");
    const [data, setData] = SP_REACT.useState(null);
    const [draft, setDraft] = SP_REACT.useState({});
    const [optimisticGameUpscalers, setOptimisticGameUpscalers] = SP_REACT.useState({});
    const [persistMode, setPersistMode] = SP_REACT.useState(true);
    const [instantApply, setInstantApply] = SP_REACT.useState(true);
    const [applying, setApplying] = SP_REACT.useState(false);
    // Custom preset UI state
    const [presetsOpen, setPresetsOpen] = SP_REACT.useState(false);
    const [saveFormOpen, setSaveFormOpen] = SP_REACT.useState(false);
    const [newPresetName, setNewPresetName] = SP_REACT.useState("");
    const [renamingId, setRenamingId] = SP_REACT.useState(null);
    const [renameText, setRenameText] = SP_REACT.useState("");
    const [confirmDeleteId, setConfirmDeleteId] = SP_REACT.useState(null);
    const rootRef = SP_REACT.useRef(null);
    const presetsTriggerRef = SP_REACT.useRef(null);
    const busyRef = SP_REACT.useRef(false);
    const prevGeStatusRef = SP_REACT.useRef("idle");
    const debounceTimer = SP_REACT.useRef(null);
    const pendingDraftRef = SP_REACT.useRef({});
    const syncFromResponse = (res, overwriteDraft) => {
        if (!res.ok || !res.state) {
            if (res.error) {
                toaster.toast({ title: "OPTML Error", body: res.error });
            }
            return;
        }
        setData(res.state);
        const prState = res.state.proton_runtime;
        if (prState?.game_upscalers) {
            setOptimisticGameUpscalers({ ...prState.game_upscalers });
        }
        if (overwriteDraft) {
            setDraft({ ...res.state.active_config });
            pendingDraftRef.current = { ...res.state.active_config };
        }
        if (res.warnings && res.warnings.length > 0) {
            toaster.toast({ title: "OPTML Warning", body: res.warnings[0] });
        }
    };
    const refreshState = async (overwriteDraft = false) => {
        if (busyRef.current)
            return;
        const res = await getStateRpc();
        syncFromResponse(res, overwriteDraft);
    };
    SP_REACT.useEffect(() => {
        let mounted = true;
        refreshState(true);
        const onVisChange = () => {
            if (mounted && !document.hidden) {
                refreshState(false);
            }
        };
        document.addEventListener("visibilitychange", onVisChange);
        return () => {
            mounted = false;
            document.removeEventListener("visibilitychange", onVisChange);
            if (debounceTimer.current)
                clearTimeout(debounceTimer.current);
        };
    }, []);
    const geStatus = data?.ge_install?.status ?? "idle";
    const geBusy = geStatus === "checking" ||
        geStatus === "downloading" ||
        geStatus === "verifying" ||
        geStatus === "extracting";
    // Poll progress strictly while a GE-Proton installation is actively running
    SP_REACT.useEffect(() => {
        const prev = prevGeStatusRef.current;
        if (prev !== geStatus) {
            prevGeStatusRef.current = geStatus;
            const wasActive = prev === "checking" ||
                prev === "downloading" ||
                prev === "verifying" ||
                prev === "extracting";
            if (wasActive && geStatus === "done") {
                const already = Boolean(data?.ge_install?.already_present);
                toaster.toast({
                    title: already
                        ? `Up to Date (${data?.ge_install?.tag || "GE-Proton"})`
                        : `GE-Proton Installed (${data?.ge_install?.tag || "Latest"})`,
                    body: data?.ge_install?.detail || "Installed into Steam compatibilitytools.d.",
                });
            }
            else if (wasActive && geStatus === "error") {
                toaster.toast({
                    title: "GE-Proton Install Failed",
                    body: data?.ge_install?.detail || "Unknown download error.",
                });
            }
        }
        if (!geBusy)
            return;
        let mounted = true;
        const iv = setInterval(async () => {
            if (!mounted || busyRef.current)
                return;
            const res = await getStateRpc();
            if (mounted)
                syncFromResponse(res, false);
        }, 1200);
        return () => {
            mounted = false;
            clearInterval(iv);
        };
    }, [geStatus, geBusy]);
    if (!data) {
        return (SP_JSX.jsx(DFL.PanelSection, { title: "OPTML Tuning", children: SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { fontSize: "12px", opacity: 0.8 }, children: "Loading configuration..." }) }) }));
    }
    const activeCfg = data.active_config;
    const stockCfg = data.stock;
    const userPresets = data.user_presets ?? [];
    const defaultNextName = nextDefaultPresetName(userPresets);
    const activeMatchingPreset = userPresets.find((p) => configsMatch(p.config, draft, stockCfg));
    const dirtyKeys = Object.keys(draft).filter((k) => draft[k] !== activeCfg[k]);
    const countModified = (prefix) => Object.keys(draft).filter((k) => k.startsWith(prefix) && draft[k] !== stockCfg[k]).length;
    const commitDraft = async (nextDraft, persist, showToast = true) => {
        if (busyRef.current)
            return;
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await applySettingsRpc(nextDraft, persist);
            syncFromResponse(res, false);
            if (res.ok && showToast) {
                toaster.toast({
                    title: persist ? "OPTML Applied & Saved" : "OPTML Applied (Temporary)",
                    body: persist
                        ? "Settings active now and persistent across reboots."
                        : "Temporary test active (zero SSD config writes; resets on reboot).",
                });
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const updateField = (key, value) => {
        const next = { ...draft, [key]: value };
        if (key === "gpu.sclk_min_mhz" && value > next["gpu.sclk_max_mhz"]) {
            next["gpu.sclk_max_mhz"] = value;
        }
        if (key === "gpu.sclk_max_mhz" && value < next["gpu.sclk_min_mhz"]) {
            next["gpu.sclk_min_mhz"] = value;
        }
        setDraft(next);
        pendingDraftRef.current = next;
        if (instantApply) {
            if (debounceTimer.current)
                clearTimeout(debounceTimer.current);
            debounceTimer.current = setTimeout(() => {
                commitDraft(pendingDraftRef.current, persistMode, false);
            }, 500);
        }
    };
    const closePresetsPanel = () => {
        const triggerEl = presetsTriggerRef.current;
        const scroller = findScrollParent(triggerEl);
        const savedTop = scroller ? scroller.scrollTop : null;
        setPresetsOpen(false);
        setRenamingId(null);
        setConfirmDeleteId(null);
        const restore = () => {
            if (scroller && savedTop !== null)
                scroller.scrollTop = savedTop;
            focusGamepadNode(triggerEl);
        };
        requestAnimationFrame(() => {
            restore();
            setTimeout(restore, 30);
        });
    };
    const onSaveNewPreset = async () => {
        if (busyRef.current)
            return;
        busyRef.current = true;
        setApplying(true);
        try {
            const chosenName = newPresetName.trim();
            const res = await savePresetRpc(draft, chosenName, null);
            syncFromResponse(res, false);
            if (res.ok) {
                const savedLabel = res.preset?.name || chosenName || defaultNextName;
                setNewPresetName("");
                setSaveFormOpen(false);
                toaster.toast({
                    title: `Preset Saved: ${savedLabel}`,
                    body: "Current settings stored in custom presets.",
                });
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const onOverwritePreset = async (preset) => {
        if (busyRef.current)
            return;
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await savePresetRpc(draft, preset.name, preset.id);
            syncFromResponse(res, false);
            if (res.ok) {
                toaster.toast({
                    title: `Updated: ${preset.name}`,
                    body: "Preset overwritten with current slider values.",
                });
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const onLoadPreset = async (preset) => {
        if (busyRef.current)
            return;
        if (debounceTimer.current)
            clearTimeout(debounceTimer.current);
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await loadPresetRpc(preset.id, persistMode);
            syncFromResponse(res, true);
            if (res.ok) {
                toaster.toast({
                    title: `Loaded: ${preset.name}`,
                    body: persistMode ? "Applied & saved persistently." : "Applied temporarily until reboot.",
                });
                closePresetsPanel();
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const onConfirmRename = async (presetId) => {
        if (busyRef.current)
            return;
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await renamePresetRpc(presetId, renameText.trim());
            syncFromResponse(res, false);
            if (res.ok) {
                setRenamingId(null);
                setRenameText("");
                toaster.toast({
                    title: "Preset Renamed",
                    body: res.preset?.name ? `Renamed to "${res.preset.name}".` : "Preset name updated.",
                });
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const onConfirmDelete = async (preset) => {
        if (busyRef.current)
            return;
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await deletePresetRpc(preset.id);
            syncFromResponse(res, false);
            if (res.ok) {
                setConfirmDeleteId(null);
                toaster.toast({
                    title: `Deleted: ${preset.name}`,
                    body: "Custom preset removed.",
                });
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const onResetStock = async () => {
        if (busyRef.current)
            return;
        if (debounceTimer.current)
            clearTimeout(debounceTimer.current);
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await resetStockRpc();
            syncFromResponse(res, true);
            if (res.ok) {
                toaster.toast({
                    title: "OPTML Reset to Stock",
                    body: "Active settings restored to factory defaults (saved custom presets kept).",
                });
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const onToggleBootFlag = async (flagKey, enable, msgOn, msgOff) => {
        if (busyRef.current)
            return;
        busyRef.current = true;
        setApplying(true);
        try {
            const res = await setBootFlagRpc(flagKey, enable);
            syncFromResponse(res, false);
            if (res.ok) {
                toaster.toast({
                    title: "Bootloader Updated [Reboot Required]",
                    body: enable ? msgOn : msgOff,
                });
            }
        }
        finally {
            busyRef.current = false;
            setApplying(false);
        }
    };
    const onInstallGeProton = async () => {
        if (geBusy)
            return;
        const res = await installGeProtonRpc();
        syncFromResponse(res, false);
    };
    const onRestartSteam = async () => {
        const res = await restartSteamClientRpc();
        if (res.ok) {
            toaster.toast({
                title: "Restarting Steam Client...",
                body: "Steam is reloading compatibilitytools.d so GE-Proton appears in Compatibility.",
            });
        }
        else if (res.error) {
            toaster.toast({ title: "Steam Restart Error", body: res.error });
        }
    };
    const onResetProtonTab = async () => {
        const next = { ...draft };
        for (const k of Object.keys(stockCfg)) {
            if (k.startsWith("proton.")) {
                next[k] = stockCfg[k];
            }
        }
        setDraft(next);
        pendingDraftRef.current = next;
        await commitDraft(next, persistMode, false);
        toaster.toast({
            title: "Global Proton Tweaks Reset",
            body: "Global Vulkan & Proton options restored to stock.",
        });
    };
    const g = data.gpu;
    const b = data.boot ?? {
        srso_off_active: false,
        grub_srso_off: false,
        reboot_required_for_srso: false,
        dcfeaturemask: "0x2",
        hdmi_frl_active: false,
        grub_hdmi_frl: false,
        reboot_required_for_hdmi_frl: false,
    };
    const pr = data.proton_runtime ?? {
        installed_protons: [],
        ge_protons: [],
        has_ge_or_custom: false,
        ntsync_available: true,
        mesa_anti_lag_available: true,
        running_app_id: null,
        running_app_name: "",
        game_upscaler_names: {},
        upscaler_defaults: DEFAULT_GAME_UPSCALER,
    };
    const geInfo = data.ge_install ?? { status: "idle", pct: 0, detail: ""};
    const routerApp = getLiveRouterApp();
    const savedNames = pr.game_upscaler_names ?? {};
    const liveRunningAppId = routerApp?.app_id || pr.running_app_id || null;
    const upscalerScopeKey = liveRunningAppId || "_default";
    const activeGameTitle = liveRunningAppId
        ? (routerApp && routerApp.app_id === liveRunningAppId ? routerApp.name : "") ||
            pr.running_app_name ||
            savedNames[liveRunningAppId] ||
            `App ${liveRunningAppId}`
        : "Global Default";
    const upscalerDefaults = pr.upscaler_defaults ?? DEFAULT_GAME_UPSCALER;
    const globalDefaultUpscaler = {
        ...upscalerDefaults,
        ...(optimisticGameUpscalers["_default"] ?? {}),
    };
    const hasGameSpecificOverride = Boolean(liveRunningAppId && optimisticGameUpscalers[liveRunningAppId] !== undefined);
    const activeGameUpscaler = liveRunningAppId
        ? hasGameSpecificOverride
            ? { ...upscalerDefaults, ...optimisticGameUpscalers[liveRunningAppId] }
            : { ...globalDefaultUpscaler }
        : { ...globalDefaultUpscaler };
    const updateScopedUpscaler = async (key, value) => {
        const nextCfg = { ...activeGameUpscaler, [key]: value };
        // Auto-select FSR 1 spatial filter when forcing a sub-native render resolution if filter is still on 'default'
        const updates = { [key]: value };
        if (key === "force_render_res" &&
            value !== "native" &&
            (!activeGameUpscaler.gamescope_upscaler || activeGameUpscaler.gamescope_upscaler === "default")) {
            nextCfg.gamescope_upscaler = "fsr";
            updates.gamescope_upscaler = "fsr";
        }
        if (key === "force_render_res" && liveRunningAppId) {
            const appliedInSteam = setSteamAppResolutionOverride(liveRunningAppId, String(value));
            if (appliedInSteam) {
                toaster.toast({
                    title: value === "native" ? "Native Resolution Restored" : `Render Res Set: ${value}`,
                    body: "Saved in Steam Game Properties — restart the game once for the new render resolution to take effect.",
                });
            }
        }
        setOptimisticGameUpscalers((prev) => ({
            ...prev,
            [upscalerScopeKey]: nextCfg,
        }));
        const res = await updateGameUpscalerRpc(upscalerScopeKey, updates, liveRunningAppId ? activeGameTitle : "Global Default");
        if (!res.ok && res.error) {
            toaster.toast({ title: "Upscaler Error", body: res.error });
        }
        else if (res.state) {
            setData(res.state);
            if (res.state.proton_runtime?.game_upscalers) {
                setOptimisticGameUpscalers({ ...res.state.proton_runtime.game_upscalers });
            }
        }
    };
    const resetCurrentGameToDefault = async () => {
        if (!liveRunningAppId)
            return;
        const defRes = String(globalDefaultUpscaler.force_render_res || "native");
        setSteamAppResolutionOverride(liveRunningAppId, defRes);
        setOptimisticGameUpscalers((prev) => {
            const copy = { ...prev };
            delete copy[liveRunningAppId];
            return copy;
        });
        const res = await resetGameUpscalerRpc(liveRunningAppId);
        if (res.ok && res.state) {
            setData(res.state);
            if (res.state.proton_runtime?.game_upscalers) {
                setOptimisticGameUpscalers({ ...res.state.proton_runtime.game_upscalers });
            }
            toaster.toast({
                title: "Reverted to Global Default",
                body: `${activeGameTitle} now uses your Global Default upscaler settings.`,
            });
        }
    };
    // Auto-apply Global Default's forced render resolution to newly opened games that have no per-game override
    SP_REACT.useEffect(() => {
        if (!liveRunningAppId || hasGameSpecificOverride)
            return;
        const defRes = String(globalDefaultUpscaler.force_render_res || "native");
        if (defRes !== "native") {
            try {
                const sc = window.SteamClient;
                if (sc?.Apps?.GetResolutionOverrideForApp && sc?.Apps?.SetAppResolutionOverride) {
                    sc.Apps.GetResolutionOverrideForApp(Number(liveRunningAppId)).then((cur) => {
                        if (!cur || cur === "Default") {
                            sc.Apps.SetAppResolutionOverride(Number(liveRunningAppId), defRes);
                        }
                    });
                }
            }
            catch {
                // Ignore
            }
        }
    }, [liveRunningAppId, hasGameSpecificOverride, globalDefaultUpscaler.force_render_res]);
    const currentGameUpscalerMods = countGameUpscalerMods(activeGameUpscaler);
    const hasGe = pr.has_ge_or_custom;
    const geReqHint = "Requires Step 1 above: Click 'Install Latest GE-Proton' first.";
    const hwModifiedCount = Object.keys(draft).filter((k) => !k.startsWith("proton.") && draft[k] !== stockCfg[k]).length;
    const protonVulkanCount = [
        "proton.vkd3d_8gb_vram",
        "proton.radv_nircache",
        "proton.radv_transfer_queue",
        "proton.shader_cache_gb",
        "proton.mesa_anti_lag",
    ].filter((k) => draft[k] !== stockCfg[k]).length;
    const protonSyncCount = [
        "proton.ntsync",
        "proton.wayland",
        "proton.wayland_hdr",
        "proton.dxvk_frame_pace",
    ].filter((k) => draft[k] !== stockCfg[k]).length;
    const protonTabBadgeCount = currentGameUpscalerMods + protonVulkanCount + protonSyncCount;
    const showHwApplyButton = !instantApply || dirtyKeys.length > 0 || (data.is_temp_active && persistMode);
    const manualSysFan = draft["fan.system_rpm"] !== "auto" && draft["fan.system_rpm"] !== undefined;
    const stapmTimeSlider = draft["cpu.stapm_time_s"] === "auto" ? 0 : Number(draft["cpu.stapm_time_s"]);
    const slowTimeSlider = draft["cpu.slow_time_s"] === "auto" ? 0 : Number(draft["cpu.slow_time_s"]);
    const presetBadgeText = activeMatchingPreset
        ? `● ${activeMatchingPreset.name} (${userPresets.length})`
        : userPresets.length > 0
            ? `${userPresets.length} saved`
            : "None saved";
    const diag = data.diagnostics ?? {
        hardware_items: [],
        game_items: [],
    };
    const diagWarningCount = diag.hardware_items.filter((i) => i.status === "inactive").length +
        diag.game_items.filter((i) => i.status === "inactive").length;
    const sliderCss = `
    .optml-tab-row {
      display: flex !important;
      gap: 4px !important;
      background: rgba(255, 255, 255, 0.06) !important;
      padding: 4px !important;
      border-radius: 8px !important;
    }
    .optml-tab-btn {
      flex: 1 1 0 !important;
      min-width: 0 !important;
      padding: 7px 4px !important;
      font-size: 11.5px !important;
      font-weight: 600 !important;
      text-align: center !important;
      white-space: nowrap !important;
      overflow: hidden !important;
      text-overflow: ellipsis !important;
      border-radius: 6px !important;
      border: 2px solid transparent !important;
      background: rgba(255, 255, 255, 0.04) !important;
      color: rgba(255, 255, 255, 0.72) !important;
      cursor: pointer !important;
      user-select: none !important;
      box-sizing: border-box !important;
      transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease, box-shadow 0.12s ease !important;
    }
    .optml-tab-btn.is-active {
      background: rgba(16, 185, 129, 0.22) !important;
      color: #6ee7b7 !important;
      border-bottom-color: #34d399 !important;
      font-weight: 700 !important;
    }
    .optml-tab-btn.optml-tab-focused,
    .optml-tab-btn.gpfocus,
    .optml-tab-btn:focus,
    .optml-tab-btn:focus-visible {
      background: #ffffff !important;
      color: #0f172a !important;
      border-color: #34d399 !important;
      box-shadow: 0 0 0 2px rgba(110, 231, 183, 0.65) !important;
      outline: none !important;
    }
    .optml-root .${DFL.gamepadDialogClasses.FieldLabelRow} {
      display: flex !important;
      align-items: baseline !important;
      justify-content: space-between !important;
      gap: 8px !important;
      width: 100% !important;
    }
    .optml-root .${DFL.gamepadDialogClasses.FieldLabel} {
      font-size: 13px !important;
      line-height: 1.25 !important;
      min-width: 0 !important;
      flex: 1 1 auto !important;
      overflow-wrap: break-word !important;
    }
    .optml-root .${DFL.gamepadDialogClasses.FieldLabelValue},
    .optml-root .${DFL.gamepadSliderClasses.DescriptionValue},
    .optml-root .${DFL.gamepadSliderClasses.EditableValue},
    .optml-root .${DFL.gamepadSliderClasses.FakeEditableValue} {
      flex: 0 0 auto !important;
      white-space: nowrap !important;
      font-size: 12.5px !important;
      font-weight: 600 !important;
      color: #6ee7b7 !important;
      margin-left: 6px !important;
    }
    .optml-root .${DFL.gamepadDialogClasses.FieldDescription} {
      font-size: 10.8px !important;
      line-height: 1.32 !important;
      margin-top: 3px !important;
    }
  `;
    return (SP_JSX.jsxs("div", { ref: rootRef, className: "optml-root", children: [SP_JSX.jsx("style", { children: sliderCss }), SP_JSX.jsx("div", { style: { padding: "6px 12px 4px 12px" }, children: SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", className: "optml-tab-row", children: [SP_JSX.jsx(DFL.Focusable, { tabIndex: 0, focusClassName: "optml-tab-focused", className: `optml-tab-btn${activeTab === "hardware" ? " is-active" : ""}`, onActivate: () => setActiveTab("hardware"), onClick: () => setActiveTab("hardware"), children: hwModifiedCount > 0 ? `Hardware • ${hwModifiedCount}` : "Hardware" }), SP_JSX.jsx(DFL.Focusable, { tabIndex: 0, focusClassName: "optml-tab-focused", className: `optml-tab-btn${activeTab === "proton" ? " is-active" : ""}`, onActivate: () => setActiveTab("proton"), onClick: () => setActiveTab("proton"), children: protonTabBadgeCount > 0 ? `Proton • ${protonTabBadgeCount}` : "Proton" }), SP_JSX.jsx(DFL.Focusable, { tabIndex: 0, focusClassName: "optml-tab-focused", className: `optml-tab-btn${activeTab === "status" ? " is-active" : ""}`, onActivate: () => {
                                setActiveTab("status");
                                refreshState(false);
                            }, onClick: () => {
                                setActiveTab("status");
                                refreshState(false);
                            }, children: diagWarningCount > 0 ? `Status ⚠ ${diagWarningCount}` : "Status" })] }) }), activeTab === "hardware" ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "Presets & Apply Mode", children: [data.last_safe_reason && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: {
                                        background: "rgba(248, 113, 113, 0.14)",
                                        border: "1px solid rgba(248, 113, 113, 0.45)",
                                        borderRadius: "6px",
                                        padding: "6px 8px",
                                        fontSize: "11px",
                                        color: "#fca5a5",
                                        width: "100%",
                                        boxSizing: "border-box",
                                    }, children: ["Safe-Mode Rollback: ", data.last_safe_reason] }) })), showHwApplyButton && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", disabled: applying, onClick: () => commitDraft(draft, persistMode, true), children: applying
                                        ? "Applying..."
                                        : dirtyKeys.length > 0
                                            ? `Apply ${dirtyKeys.length} Change(s) Now (${persistMode ? "Persistent" : "Temp"})`
                                            : data.is_temp_active && persistMode
                                                ? "Save Active Temp Settings Persistently"
                                                : `Apply Settings (${persistMode ? "Persistent" : "Temp"})` }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: { width: "100%" }, children: [SP_JSX.jsx(DFL.Field, { ref: presetsTriggerRef, label: "Saved Custom Presets", description: activeMatchingPreset
                                                ? `Active: ${activeMatchingPreset.name} — ${summarizePreset(activeMatchingPreset.config, stockCfg)}`
                                                : "Load, overwrite, rename, or delete your own saved presets", focusable: true, highlightOnFocus: true, childrenLayout: "below", bottomSeparator: presetsOpen ? "none" : "standard", onActivate: () => {
                                                if (presetsOpen)
                                                    closePresetsPanel();
                                                else
                                                    setPresetsOpen(true);
                                            }, onClick: () => {
                                                if (presetsOpen)
                                                    closePresetsPanel();
                                                else
                                                    setPresetsOpen(true);
                                            }, children: SP_JSX.jsxs("div", { style: {
                                                    display: "flex",
                                                    justifyContent: "space-between",
                                                    alignItems: "center",
                                                    background: presetsOpen ? "rgba(255,255,255,0.16)" : "rgba(255,255,255,0.09)",
                                                    borderRadius: "4px",
                                                    padding: "6px 10px",
                                                    fontSize: "12px",
                                                    fontWeight: 500,
                                                }, children: [SP_JSX.jsx("span", { children: presetBadgeText }), SP_JSX.jsx("span", { style: { opacity: 0.75, marginLeft: "8px" }, children: presetsOpen ? "▲" : "▼" })] }) }), presetsOpen && (SP_JSX.jsx(DFL.Focusable, { "flow-children": "column", onCancel: (e) => {
                                                e.stopPropagation();
                                                e.preventDefault();
                                                closePresetsPanel();
                                            }, style: {
                                                display: "flex",
                                                flexDirection: "column",
                                                gap: "8px",
                                                padding: "6px 0 10px 8px",
                                                borderLeft: "2px solid rgba(110, 231, 183, 0.55)",
                                                marginBottom: "6px",
                                            }, children: userPresets.length === 0 ? (SP_JSX.jsx("div", { style: { fontSize: "11px", opacity: 0.8, padding: "4px 6px" }, children: "No custom presets saved yet. Adjust any settings and click \"+ Save Current as Preset\" below." })) : (userPresets.map((p) => {
                                                const isMatched = configsMatch(p.config, draft, stockCfg);
                                                const isRenaming = renamingId === p.id;
                                                const isDeleting = confirmDeleteId === p.id;
                                                return (SP_JSX.jsxs("div", { style: {
                                                        background: "rgba(255,255,255,0.04)",
                                                        borderRadius: "6px",
                                                        padding: "6px",
                                                        display: "flex",
                                                        flexDirection: "column",
                                                        gap: "5px",
                                                    }, children: [SP_JSX.jsxs(DFL.DialogButton, { style: {
                                                                textAlign: "left",
                                                                padding: "7px 10px",
                                                                background: isMatched ? "rgba(110, 231, 183, 0.18)" : undefined,
                                                            }, onClick: (e) => {
                                                                e.stopPropagation();
                                                                onLoadPreset(p);
                                                            }, children: [SP_JSX.jsx("div", { style: { fontSize: "12px", fontWeight: 600 }, children: isMatched ? `● ${p.name}` : p.name }), SP_JSX.jsx("div", { style: {
                                                                        fontSize: "10.5px",
                                                                        opacity: 0.8,
                                                                        fontWeight: 400,
                                                                        lineHeight: "1.3",
                                                                        marginTop: "2px",
                                                                        whiteSpace: "normal",
                                                                    }, children: summarizePreset(p.config, stockCfg) })] }), isRenaming ? (SP_JSX.jsxs("div", { style: { display: "flex", flexDirection: "column", gap: "4px" }, children: [SP_JSX.jsx(DFL.TextField, { label: "New Name", placeholder: p.name, value: renameText, onChange: (e) => setRenameText(e?.target?.value ?? "") }), SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: "6px" }, children: [SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "5px 8px", fontSize: "11px", minWidth: 0 }, onClick: (e) => {
                                                                                e.stopPropagation();
                                                                                onConfirmRename(p.id);
                                                                            }, children: "Save Name" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "5px 8px", fontSize: "11px", minWidth: 0 }, onClick: (e) => {
                                                                                e.stopPropagation();
                                                                                setRenamingId(null);
                                                                            }, children: "Cancel" })] })] })) : isDeleting ? (SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: "6px" }, children: [SP_JSX.jsx(DFL.DialogButton, { style: {
                                                                        flex: 1,
                                                                        padding: "5px 8px",
                                                                        fontSize: "11px",
                                                                        minWidth: 0,
                                                                        background: "rgba(239, 68, 68, 0.32)",
                                                                    }, onClick: (e) => {
                                                                        e.stopPropagation();
                                                                        onConfirmDelete(p);
                                                                    }, children: "Confirm Delete" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "5px 8px", fontSize: "11px", minWidth: 0 }, onClick: (e) => {
                                                                        e.stopPropagation();
                                                                        setConfirmDeleteId(null);
                                                                    }, children: "Cancel" })] })) : (SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: "5px" }, children: [SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "4px 6px", fontSize: "10.5px", minWidth: 0 }, onClick: (e) => {
                                                                        e.stopPropagation();
                                                                        onOverwritePreset(p);
                                                                    }, children: "Overwrite" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "4px 6px", fontSize: "10.5px", minWidth: 0 }, onClick: (e) => {
                                                                        e.stopPropagation();
                                                                        setConfirmDeleteId(null);
                                                                        setRenamingId(p.id);
                                                                        setRenameText(p.name);
                                                                    }, children: "Rename" }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "4px 6px", fontSize: "10.5px", minWidth: 0 }, onClick: (e) => {
                                                                        e.stopPropagation();
                                                                        setRenamingId(null);
                                                                        setConfirmDeleteId(p.id);
                                                                    }, children: "Delete" })] }))] }, p.id));
                                            })) }))] }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: !saveFormOpen ? (SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => {
                                        setNewPresetName("");
                                        setSaveFormOpen(true);
                                    }, children: "+ Save Current as Preset..." })) : (SP_JSX.jsxs(DFL.Focusable, { "flow-children": "column", onCancel: (e) => {
                                        e.stopPropagation();
                                        e.preventDefault();
                                        setSaveFormOpen(false);
                                    }, style: {
                                        width: "100%",
                                        display: "flex",
                                        flexDirection: "column",
                                        gap: "6px",
                                        padding: "6px 0 8px 8px",
                                        borderLeft: "2px solid rgba(110, 231, 183, 0.55)",
                                    }, children: [SP_JSX.jsx(DFL.TextField, { label: "Preset Name (Optional)", description: `Leave empty to save automatically as "${defaultNextName}"`, placeholder: defaultNextName, value: newPresetName, onChange: (e) => setNewPresetName(e?.target?.value ?? "") }), SP_JSX.jsxs(DFL.Focusable, { "flow-children": "row", style: { display: "flex", gap: "6px" }, children: [SP_JSX.jsx(DFL.DialogButton, { style: {
                                                        flex: 2,
                                                        padding: "6px 8px",
                                                        fontSize: "11.5px",
                                                        minWidth: 0,
                                                        background: "rgba(110, 231, 183, 0.22)",
                                                    }, onClick: onSaveNewPreset, children: `Save "${newPresetName.trim() || defaultNextName}"` }), SP_JSX.jsx(DFL.DialogButton, { style: { flex: 1, padding: "6px 8px", fontSize: "11.5px", minWidth: 0 }, onClick: () => setSaveFormOpen(false), children: "Cancel" })] })] })) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Persist Across Reboots", description: "ON = saved across reboots (45s Crash-Guard). OFF = zero SSD writes, resets on reboot.", checked: persistMode, onChange: (val) => setPersistMode(val) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Instant Apply on Change", description: "ON = sliders & boxes apply after 0.5s. OFF = stage changes until you click Apply.", checked: instantApply, onChange: (val) => setInstantApply(val) }) })] }), SP_JSX.jsxs(AccordionSection, { title: "GPU OverDrive & Efficiency", modifiedCount: countModified("gpu."), defaultOpen: true, children: [!g.od_active && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { color: "#fbbf24", fontSize: "11px" }, children: "GPU OverDrive is inactive in kernel. Enable it in Bootloader below and reboot once." }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "GPU Undervolt", description: "Voltage curve offset (Stock: 0 mV). -25 to -40 mV gives higher boost OR ~15% lower watts.", value: Number(draft["gpu.vddgfx_offset_mv"] ?? 0), min: -100, max: 0, step: 5, valueSuffix: " mV", showValue: true, resetValue: 0, disabled: !g.od_active, onChange: (v) => updateField("gpu.vddgfx_offset_mv", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "GPU Max Clock", description: "OD Default: 2450 MHz. Up to 2550 MHz for OC, or cap at 2000\u20132150 MHz for high efficiency.", value: Number(draft["gpu.sclk_max_mhz"] ?? 2450), min: 500, max: 2550, step: 25, valueSuffix: " MHz", showValue: true, resetValue: 2450, disabled: !g.od_active, onChange: (v) => updateField("gpu.sclk_max_mhz", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "VRAM Clock", description: "Samsung GDDR6 (Stock: 1125 MHz = 18 Gbps). 1175\u20131200 MHz adds ~7% bandwidth at near-zero watts.", value: Number(draft["gpu.mclk_max_mhz"] ?? 1125), min: 456, max: 1200, step: 5, valueSuffix: " MHz", showValue: true, resetValue: 1125, disabled: !g.od_active, onChange: (v) => updateField("gpu.mclk_max_mhz", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "GPU Power Cap", description: "Stock/Max: 110 W. Lowering to 80\u201390 W with Undervolt saves 20\u201330 W heat at ~97% FPS.", value: Number(draft["gpu.power_cap_w"] ?? 110), min: 55, max: 110, step: 5, valueSuffix: " W", showValue: true, resetValue: 110, onChange: (v) => updateField("gpu.power_cap_w", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "GPU Workload Profile", options: GPU_PROFILE_OPTIONS, value: draft["gpu.power_profile"] ?? "default", onSelect: (val) => updateField("gpu.power_profile", val) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "GPU Min Clock", description: "Minimum active 3D clock (Stock: 255 MHz; does not block idle GFXOFF sleep).", value: Number(draft["gpu.sclk_min_mhz"] ?? 255), min: 255, max: 2550, step: 25, valueSuffix: " MHz", showValue: true, resetValue: 255, disabled: !g.od_active, onChange: (v) => updateField("gpu.sclk_min_mhz", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "GPU DPM Override", options: DPM_OPTIONS, value: draft["gpu.dpm_level"] ?? "auto", onSelect: (val) => updateField("gpu.dpm_level", val) }) })] }), SP_JSX.jsxs(AccordionSection, { title: "CPU, Scheduler & Hybrid", modifiedCount: countModified("cpu."), defaultOpen: false, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "Hybrid Scheduler (scx_lavd)", options: SCX_OPTIONS, value: draft["cpu.scx_scheduler"] ?? "off", onSelect: (val) => updateField("cpu.scx_scheduler", val) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Pin Background to Zen 4c", description: "Confines Steam browser, audio & OS daemons to 4x Zen 4c cores so 2x 4.86 GHz Zen 4 stay free for games.", checked: Boolean(draft["cpu.hybrid_pin_background"]), onChange: (v) => updateField("cpu.hybrid_pin_background", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Offload Hardware IRQs to Zen 4c", description: "Routes USB controller, network, GPU & NVMe-admin interrupts to Zen 4c to prevent mid-frame Zen 4 preemption.", checked: Boolean(draft["cpu.irq_pin_zen4c"]), onChange: (v) => updateField("cpu.irq_pin_zen4c", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "CPU Energy Pref (EPP)", options: EPP_OPTIONS, value: draft["cpu.epp"] ?? "balance_performance", onSelect: (val) => updateField("cpu.epp", val) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "CPU STAPM Limit", description: "Sustained CPU power (Stock: 28 W | Max: 30 W | 18\u201322 W for cool quiet efficiency).", value: Number(draft["cpu.stapm_limit_w"] ?? 28), min: 10, max: 30, step: 1, valueSuffix: " W", showValue: true, resetValue: 28, onChange: (v) => updateField("cpu.stapm_limit_w", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "CPU Slow PPT", description: "Medium-term CPU boost budget (Stock: 41 W | Max: 43 W).", value: Number(draft["cpu.slow_limit_w"] ?? 41), min: 10, max: 43, step: 1, valueSuffix: " W", showValue: true, resetValue: 41, onChange: (v) => updateField("cpu.slow_limit_w", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "CPU Fast PPT", description: "Short peak burst CPU power (Stock: 51 W | Max: 53 W).", value: Number(draft["cpu.fast_limit_w"] ?? 51), min: 15, max: 53, step: 1, valueSuffix: " W", showValue: true, resetValue: 51, onChange: (v) => updateField("cpu.fast_limit_w", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "STAPM Window", description: "0s = Auto (275s). Higher (e.g. 600\u20131800s) holds 43 W Slow PPT boost much longer.", value: stapmTimeSlider, min: 0, max: 3600, step: 60, valueSuffix: " s", showValue: true, resetValue: 0, onChange: (v) => updateField("cpu.stapm_time_s", v === 0 ? "auto" : String(Math.max(10, v))) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "Slow PPT Window", description: "0s = Auto (5s). Duration of short-to-medium CPU bursts.", value: slowTimeSlider, min: 0, max: 300, step: 5, valueSuffix: " s", showValue: true, resetValue: 0, onChange: (v) => updateField("cpu.slow_time_s", v === 0 ? "auto" : String(v)) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "CPU Core Boost", description: "ON = boosts up to 4.86 GHz. OFF = caps at ultra-efficient 3.20 GHz base clock.", checked: Boolean(draft["cpu.boost"]), onChange: (v) => updateField("cpu.boost", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "Zen 4 Max Clock", description: "2x Big Cores (Max: 4864 MHz). Capping at 4200\u20134400 MHz trims peak voltage spikes.", value: khzToZen4Mhz(Number(draft["cpu.zen4_max_khz"] ?? 4863535)), min: 1600, max: 4864, step: 50, valueSuffix: " MHz", showValue: true, resetValue: 4864, onChange: (v) => updateField("cpu.zen4_max_khz", zen4MhzToKhz(v)) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "Zen 4c Max Clock", description: "4x Dense Cores (HW Fmax: 3573 MHz).", value: khzToZen4cMhz(Number(draft["cpu.zen4c_max_khz"] ?? 4863535)), min: 1600, max: 3573, step: 50, valueSuffix: " MHz", showValue: true, resetValue: 3573, onChange: (v) => updateField("cpu.zen4c_max_khz", zen4cMhzToKhz(v)) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "CPU Temp Target", description: "Tctl limit (Stock: 100 \u00B0C). Set 80\u201385 \u00B0C to smoothly limit heat & fan noise.", value: Number(draft["cpu.thm_limit_c"] ?? 100), min: 65, max: 100, step: 1, valueSuffix: " \u00B0C", showValue: true, resetValue: 100, onChange: (v) => updateField("cpu.thm_limit_c", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "VRM Current (TDC)", description: "Sustained CPU VRM current ceiling (Stock: 54 A).", value: Number(draft["cpu.tdc_limit_a"] ?? 54), min: 20, max: 75, step: 1, valueSuffix: " A", showValue: true, resetValue: 54, onChange: (v) => updateField("cpu.tdc_limit_a", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "VRM Peak (EDC)", description: "Peak CPU VRM current (Stock: 105 A; 75\u201385 A trims transient spikes).", value: Number(draft["cpu.edc_limit_a"] ?? 105), min: 35, max: 130, step: 5, valueSuffix: " A", showValue: true, resetValue: 105, onChange: (v) => updateField("cpu.edc_limit_a", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "CPU SMU Bias", options: SMU_BIAS_OPTIONS, value: draft["cpu.smu_perf_mode"] ?? "auto", onSelect: (val) => updateField("cpu.smu_perf_mode", val) }) })] }), SP_JSX.jsxs(AccordionSection, { title: "SSD Lifespan & Memory", modifiedCount: countModified("ssd.") +
                            (draft["sys.swappiness"] !== stockCfg["sys.swappiness"] ? 1 : 0) +
                            (draft["sys.mem_latency_tune"] !== stockCfg["sys.mem_latency_tune"] ? 1 : 0) +
                            (draft["sys.thp"] !== stockCfg["sys.thp"] ? 1 : 0), defaultOpen: false, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Memory & I/O Anti-Stutter", description: "Disables proactive THP compaction spikes (compaction=0, page_lock=1) & bounds dirty writeback bursts (256/64 MB).", checked: Boolean(draft["sys.mem_latency_tune"]), onChange: (v) => updateField("sys.mem_latency_tune", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "SSD Wear Guard (noatime + TRIM)", description: "Stops SSD timestamp writes when reading game files & enables weekly NVMe fstrim (zero FPS loss).", checked: Boolean(draft["ssd.wear_guard"]), onChange: (v) => updateField("ssd.wear_guard", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Keep System & Fan Logs in RAM", description: "Redirects journald & fan logs (86,400+/day) into RAM (/run) instead of wearing out the NVMe SSD.", checked: Boolean(draft["ssd.ram_logs"]), onChange: (v) => updateField("ssd.ram_logs", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "SSD Writeback", description: "RAM write-cache flush interval (Stock: 5 s). 15\u201330 s merges small shader/save writes in RAM.", value: Number(draft["ssd.writeback_s"] ?? 5), min: 5, max: 60, step: 5, valueSuffix: " s", showValue: true, resetValue: 5, onChange: (v) => updateField("ssd.writeback_s", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "VM Swappiness", description: "How early Linux compresses RAM into ZRAM (Stock: 60). 15\u201320 keeps game data in fast DDR5 RAM longer.", value: Number(draft["sys.swappiness"] ?? 60), min: 0, max: 200, step: 5, showValue: true, resetValue: 60, onChange: (v) => updateField("sys.swappiness", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "Huge Pages (THP)", options: THP_OPTIONS, value: draft["sys.thp"] ?? "always", onSelect: (val) => updateField("sys.thp", val) }) })] }), SP_JSX.jsxs(AccordionSection, { title: "Cooling, PCIe & Latency", modifiedCount: countModified("fan.") +
                            (draft["sys.pcie_aspm"] !== stockCfg["sys.pcie_aspm"] ? 1 : 0) +
                            (draft["sys.nmi_watchdog"] !== stockCfg["sys.nmi_watchdog"] ? 1 : 0) +
                            (draft["sys.trim_bg_services"] !== stockCfg["sys.trim_bg_services"] ? 1 : 0) +
                            (draft["sys.cpu_power_sensor_fix"] !== stockCfg["sys.cpu_power_sensor_fix"] ? 1 : 0) +
                            (draft["sys.split_lock_mitigate"] !== stockCfg["sys.split_lock_mitigate"] ? 1 : 0), defaultOpen: false, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Manual Fan Speed", description: "OFF = automatic thermal curve (jupiter-fan-control). ON = fixed RPM override.", checked: manualSysFan, onChange: (v) => updateField("fan.system_rpm", v ? "1000" : "auto") }) }), manualSysFan && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "Fan Target RPM", description: "Unified CPU+GPU cooling fan (500 = quietest, 1800 = max cooling).", value: Number(draft["fan.system_rpm"] ?? 1000), min: 500, max: 1800, step: 50, valueSuffix: " RPM", showValue: true, resetValue: 1000, onChange: (v) => updateField("fan.system_rpm", String(v)) }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "PCIe Power (ASPM)", options: ASPM_OPTIONS, value: draft["sys.pcie_aspm"] ?? "default", onSelect: (val) => updateField("sys.pcie_aspm", val) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Disable NMI Watchdog", description: "ON (Recommended) stops periodic debug interrupts on all 12 threads for deeper CPU sleep & lower latency.", checked: Number(draft["sys.nmi_watchdog"] ?? 1) === 0, onChange: (v) => updateField("sys.nmi_watchdog", v ? 0 : 1) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Pause Debug & Print Daemons", description: "Stops non-essential background services (gpu-trace, devkit, log-submitter & CUPS print server) to save RAM & wakeups.", checked: Boolean(draft["sys.trim_bg_services"]), onChange: (v) => updateField("sys.trim_bg_services", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Fix SteamOS Overlay 0.0W CPU Sensor", description: "ON (Default) grants mangoapp read-only access to AMD RAPL energy_uj so the Steam Performance Overlay shows real CPU Wattage instead of 0.0W.", checked: Boolean(draft["sys.cpu_power_sensor_fix"] ?? true), onChange: (v) => updateField("sys.cpu_power_sensor_fix", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Split-Lock Mitigation", description: "Keep OFF (0) so unaligned instructions in Windows/Proton games aren't throttled.", checked: Number(draft["sys.split_lock_mitigate"] ?? 0) === 1, onChange: (v) => updateField("sys.split_lock_mitigate", v ? 1 : 0) }) })] }), SP_JSX.jsxs(AccordionSection, { title: "Bootloader [Reboot Req.]", modifiedCount: (g.grub_od_enabled ? 1 : 0) +
                            (b.grub_hdmi_frl ? 1 : 0) +
                            (b.grub_srso_off ? 1 : 0), defaultOpen: false, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "GPU OverDrive Unlock [Reboot Req.]", description: `Unlocks GPU UV/clock sliders via amdgpu.ppfeaturemask=0xfff7ffff in GRUB (Active: ${g.ppfeaturemask}).`, checked: g.grub_od_enabled, onChange: (en) => onToggleBootFlag("overdrive", en, "GPU OverDrive enabled in GRUB. Reboot to activate.", "GPU OverDrive removed from GRUB. Reboot for stock mask.") }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "HDMI 2.1 FRL >60Hz Unlock [Reboot Req.]", description: `Unlocks native HDMI 2.1 FRL 48 Gbps + DSC (120–360Hz at 1440p/4K/UWQHD) via amdgpu.dcfeaturemask=0x402 (Active: ${b.hdmi_frl_active ? "FRL Active" : `TMDS 600MHz (${b.dcfeaturemask ?? "0x2"})`}).`, checked: Boolean(b.grub_hdmi_frl), onChange: (en) => onToggleBootFlag("hdmi-frl", en, "HDMI 2.1 FRL + DSC unlocked in GRUB (amdgpu.dcfeaturemask=0x402). Reboot to unlock 120–360Hz!", "HDMI 2.1 FRL removed from GRUB. Reboot to return to stock TMDS.") }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Zen 4 SRSO Bypass [Reboot Req.]", description: `Disables Zen 4 Safe-RET thunk overhead (spec_rstack_overflow=off) for +2–6% CPU syscall/draw-call throughput (Active: ${b.srso_off_active ? "Bypassed" : "Safe RET"}).`, checked: b.grub_srso_off, onChange: (en) => onToggleBootFlag("srso", en, "Zen 4 SRSO bypass (spec_rstack_overflow=off) enabled in GRUB. Reboot to activate.", "Zen 4 SRSO bypass removed from GRUB. Reboot to restore Safe RET.") }) }), (g.reboot_required_for_od ||
                                b.reboot_required_for_hdmi_frl ||
                                b.reboot_required_for_srso) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => rebootSystemRpc(), children: "Reboot Now to Apply Bootloader Change" }) }))] }), SP_JSX.jsx(DFL.PanelSection, { title: "Factory Reset", children: SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: onResetStock, children: "Reset All to Factory Stock" }) }) })] })) : activeTab === "proton" ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "1. Proton Runtime (Prerequisite)", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: {
                                        background: !hasGe || pr.steam_restart_required_for_ge
                                            ? "rgba(251, 191, 36, 0.12)"
                                            : "rgba(16, 185, 129, 0.11)",
                                        border: `1px solid ${!hasGe || pr.steam_restart_required_for_ge
                                            ? "rgba(251, 191, 36, 0.42)"
                                            : "rgba(52, 211, 153, 0.35)"}`,
                                        borderRadius: "6px",
                                        padding: "7px 9px",
                                        fontSize: "10.8px",
                                        lineHeight: "1.4",
                                        width: "100%",
                                        boxSizing: "border-box",
                                    }, children: [hasGe ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsx("div", { style: {
                                                        color: pr.steam_restart_required_for_ge ? "#fbbf24" : "#6ee7b7",
                                                        fontWeight: 700,
                                                    }, children: pr.steam_restart_required_for_ge
                                                        ? `⚠ Steam Restart Needed for ${(pr.ge_protons ?? []).join(", ")}`
                                                        : `✓ GE-Proton Ready: ${(pr.ge_protons ?? []).join(", ")}` }), SP_JSX.jsx("div", { style: { opacity: 0.88, marginTop: "3px" }, children: pr.steam_restart_required_for_ge ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: ["GE-Proton is installed & verified on disk, but Steam only scans", " ", SP_JSX.jsx("code", { children: "compatibilitytools.d" }), " at startup. Click", " ", SP_JSX.jsx("b", { children: "Restart Steam Client" }), " below once so it appears in Compatibility!"] })) : (SP_JSX.jsxs(SP_JSX.Fragment, { children: ["How to activate per game: Library \u2192 Game ", SP_JSX.jsx("b", { children: "\u2699\uFE0F (Gear)" }), " \u2192", " ", SP_JSX.jsx("b", { children: "Properties\u2026" }), " \u2192 ", SP_JSX.jsx("b", { children: "Compatibility" }), " \u2192 check", " ", SP_JSX.jsx("i", { children: "Force the use of a specific Steam Play compatibility tool" }), " \u2192 select", " ", SP_JSX.jsx("b", { children: (pr.ge_protons ?? [])[0] || "GE-Proton" }), "."] })) }), !geBusy && geInfo.status === "done" && geInfo.detail && (SP_JSX.jsx("div", { style: { color: "#93c5fd", marginTop: "4px", fontSize: "10.4px" }, children: geInfo.detail }))] })) : (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsx("div", { style: { color: "#fbbf24", fontWeight: 700 }, children: "Step 1 Required: GE-Proton Not Installed" }), SP_JSX.jsxs("div", { style: { opacity: 0.88, marginTop: "2px" }, children: ["Currently only ", pr.installed_protons.join(", ") || "Valve Proton", " is installed. Install GE-Proton below to unlock FSR 4, CAS sharpening, DLL upgrades & Native Wayland."] })] })), geBusy && (SP_JSX.jsxs("div", { style: { marginTop: "6px" }, children: [SP_JSX.jsxs("div", { style: { fontSize: "10.5px", color: "#93c5fd", marginBottom: "3px" }, children: [geInfo.detail || "Installing GE-Proton...", " (", geInfo.pct, "%)"] }), SP_JSX.jsx("div", { style: {
                                                        width: "100%",
                                                        height: "5px",
                                                        background: "rgba(255,255,255,0.14)",
                                                        borderRadius: "3px",
                                                        overflow: "hidden",
                                                    }, children: SP_JSX.jsx("div", { style: {
                                                            width: `${Math.max(4, Math.min(100, geInfo.pct))}%`,
                                                            height: "100%",
                                                            background: "#34d399",
                                                            transition: "width 0.3s ease",
                                                        } }) })] })), geInfo.status === "error" && geInfo.detail && (SP_JSX.jsxs("div", { style: { color: "#fca5a5", marginTop: "5px", fontSize: "10.5px" }, children: ["Error: ", geInfo.detail] }))] }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", disabled: geBusy, onClick: onInstallGeProton, children: geBusy
                                        ? `Checking / Installing (${geInfo.pct}%)...`
                                        : hasGe
                                            ? "Verify / Check for GE-Proton Update"
                                            : "Install Latest GE-Proton (~500 MB)" }) }), hasGe && pr.steam_restart_required_for_ge && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: onRestartSteam, children: "Restart Steam Client Now (Load GE-Proton)" }) }))] }), SP_JSX.jsxs(AccordionSection, { title: "2. Upscaling (Game / Default)", modifiedCount: currentGameUpscalerMods, defaultOpen: true, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: {
                                        background: liveRunningAppId
                                            ? "rgba(16, 185, 129, 0.12)"
                                            : "rgba(255, 255, 255, 0.06)",
                                        border: `1px solid ${liveRunningAppId
                                            ? "rgba(52, 211, 153, 0.35)"
                                            : "rgba(255, 255, 255, 0.14)"}`,
                                        borderRadius: "6px",
                                        padding: "6px 9px",
                                        fontSize: "10.8px",
                                        lineHeight: "1.38",
                                        width: "100%",
                                        boxSizing: "border-box",
                                    }, children: liveRunningAppId ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs("div", { style: { color: "#6ee7b7", fontWeight: 700 }, children: ["Active Game: ", activeGameTitle] }), SP_JSX.jsx("div", { style: { opacity: 0.84, marginTop: "2px" }, children: hasGameSpecificOverride
                                                    ? "Custom settings saved for this game (applied automatically on game start)."
                                                    : "Currently using Global Default — toggle any option to customize only this game." })] })) : (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsx("div", { style: { color: "#e5e7eb", fontWeight: 700 }, children: "Scope: Global Default (No Game Open)" }), SP_JSX.jsx("div", { style: { opacity: 0.82, marginTop: "2px" }, children: "Applies automatically to every game where you haven't set game-specific overrides." })] })) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "Force Render Resolution (Any Game)", description: "Forces sub-native rendering in games WITHOUT built-in FSR/DLSS (e.g. Hades II) so Gamescope can upscale to full monitor resolution", options: FORCE_RENDER_RES_OPTIONS, value: activeGameUpscaler.force_render_res ?? "native", onSelect: (val) => updateScopedUpscaler("force_render_res", val) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "Universal Spatial Upscaler (Gamescope)", description: "Hardware spatial upscaler applied immediately whenever game renders below display resolution (works with ANY Proton)", options: GAMESCOPE_UPSCALER_OPTIONS, value: activeGameUpscaler.gamescope_upscaler ?? "default", onSelect: (val) => updateScopedUpscaler("gamescope_upscaler", val) }) }), activeGameUpscaler.gamescope_upscaler &&
                                ["fsr", "nis", "sgsr"].includes(String(activeGameUpscaler.gamescope_upscaler)) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "\u21B3 Gamescope Upscaler Sharpness", description: "0 = maximum sharpness, 5 = crisp default, 20 = softest.", value: Number(activeGameUpscaler.gamescope_sharpness ?? 5), min: 0, max: 20, step: 1, showValue: true, resetValue: 5, onChange: (v) => updateScopedUpscaler("gamescope_sharpness", v) }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "Universal FidelityFX CAS Sharpen", description: hasGe
                                        ? "Vulkan swapchain Contrast Adaptive Sharpening via vkBasalt — works in ANY game even at 100% native resolution (0% = Off, 40–60% = crisp; requires GE-Proton)."
                                        : `🔒 ${geReqHint}`, disabled: !hasGe, value: Number(activeGameUpscaler.cas_sharpen ?? 0), min: 0, max: 100, step: 10, valueSuffix: "%", showValue: true, resetValue: 0, onChange: (v) => updateScopedUpscaler("cas_sharpen", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "FSR 4 AI Upgrade (RDNA3 INT8)", description: hasGe
                                        ? "Only for DX12 games WITH built-in FSR 3.1: upgrades FSR 3.1 to AI FSR 4 on Navi 33 (requires GE-Proton + game restart)."
                                        : geReqHint, disabled: !hasGe, checked: Boolean(activeGameUpscaler.fsr4_rdna3), onChange: (v) => updateScopedUpscaler("fsr4_rdna3", v) }) }), hasGe && Boolean(activeGameUpscaler.fsr4_rdna3) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "\u21B3 Show FSR 4 Watermark", description: "Displays top-left confirmation overlay when FSR 4 is active in-game.", checked: Boolean(activeGameUpscaler.fsr4_hud), onChange: (v) => updateScopedUpscaler("fsr4_hud", v) }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Upgrade Game FSR 3.1 & XeSS DLLs", description: hasGe
                                        ? "Automatically replaces outdated game FSR 3.x & Intel XeSS DLLs with newest SDKs."
                                        : geReqHint, disabled: !hasGe, checked: Boolean(activeGameUpscaler.upscaler_dll_upgrade), onChange: (v) => updateScopedUpscaler("upscaler_dll_upgrade", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Unlock DLSS / NVAPI (OptiScaler Mods)", description: "Only enable if you installed OptiScaler or DLSS-to-FSR3 mod files inside that game's folder.", checked: Boolean(activeGameUpscaler.dlss_nvapi), onChange: (v) => updateScopedUpscaler("dlss_nvapi", v) }) }), hasGameSpecificOverride && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: resetCurrentGameToDefault, children: "Reset This Game to Global Default" }) }))] }), SP_JSX.jsxs(AccordionSection, { title: "3. Vulkan & 8 GB VRAM (Always Ready)", modifiedCount: protonVulkanCount, defaultOpen: true, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "8 GB VRAM ReBAR Spill Guard", description: "Works in all Proton versions: sets VKD3D_CONFIG=no_upload_hvv in DX12 to save 0.5\u20131.2 GB of your 8 GB VRAM.", checked: Boolean(draft["proton.vkd3d_8gb_vram"]), onChange: (v) => updateField("proton.vkd3d_8gb_vram", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "RADV NIR Shader Cache (nircache)", description: "Caches compiled Mesa 26 RADV shader intermediates to cut pipeline-compile stutters.", checked: Boolean(draft["proton.radv_nircache"]), onChange: (v) => updateField("proton.radv_nircache", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Async GPU DMA Queue (transfer_queue)", description: "Uses Navi 33's dedicated SDMA engines for background Vulkan texture streaming.", checked: Boolean(draft["proton.radv_transfer_queue"]), onChange: (v) => updateField("proton.radv_transfer_queue", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "Mesa Shader Cache Size", options: SHADER_CACHE_OPTIONS, value: draft["proton.shader_cache_gb"] ?? "default", onSelect: (val) => updateField("proton.shader_cache_gb", val) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "AMD Vulkan Anti-Lag 2", description: activeGameUpscaler.fsr4_rdna3 && hasGe
                                        ? "Auto-bypassed when FSR 4 is active to prevent Anti-Lag 2 + FSR 4 conflicts"
                                        : "System-wide Vulkan latency reduction", options: ANTI_LAG_OPTIONS, value: draft["proton.mesa_anti_lag"] ?? "auto", disabled: !pr.mesa_anti_lag_available, disabledReason: "VkLayer_MESA_anti_lag not found on system.", onSelect: (val) => updateField("proton.mesa_anti_lag", val) }) })] }), SP_JSX.jsxs(AccordionSection, { title: "4. Sync, Wayland & Frame Pacer", modifiedCount: protonSyncCount, defaultOpen: false, children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Kernel 7.2 NTSync", description: !pr.ntsync_available
                                        ? "Unavailable: /dev/ntsync kernel device not found."
                                        : "Works in Proton 11 & GE-Proton: uses SteamOS's native /dev/ntsync driver for lower CPU sync overhead.", disabled: !pr.ntsync_available, checked: Boolean(draft["proton.ntsync"]), onChange: (v) => updateField("proton.ntsync", v) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "Native Wine Wayland Driver", description: hasGe
                                        ? "Bypasses Xwayland translation via PROTON_ENABLE_WAYLAND=1 for lower display latency."
                                        : geReqHint, disabled: !hasGe, checked: Boolean(draft["proton.wayland"]), onChange: (v) => updateField("proton.wayland", v) }) }), hasGe && Boolean(draft["proton.wayland"]) && (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "\u21B3 Wayland Vulkan HDR", description: "Enables PROTON_ENABLE_HDR=1 when running under the native Wine Wayland driver.", checked: Boolean(draft["proton.wayland_hdr"]), onChange: (v) => updateField("proton.wayland_hdr", v) }) })), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(InlineSelectField, { label: "Driver Frame Pacing & Latency", description: "Works in all Proton versions (DXVK / VKD3D)", options: DXVK_PACE_OPTIONS, value: draft["proton.dxvk_frame_pace"] ?? "off", onSelect: (val) => updateField("proton.dxvk_frame_pace", val) }) })] }), (!instantApply && dirtyKeys.length > 0) && (SP_JSX.jsx(DFL.PanelSection, { children: SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", disabled: applying, onClick: () => commitDraft(draft, persistMode, true), children: applying
                                    ? "Applying..."
                                    : `Apply ${dirtyKeys.length} Global Change(s)` }) }) })), SP_JSX.jsx(DFL.PanelSection, { title: "Reset Global Proton", children: SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: onResetProtonTab, children: "Reset Steps 3 & 4 to Stock" }) }) })] })) : (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "Live Game & Runtime Overview", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: {
                                        background: diag.game_pid
                                            ? "rgba(16, 185, 129, 0.12)"
                                            : "rgba(255, 255, 255, 0.05)",
                                        border: `1px solid ${diag.game_pid
                                            ? "rgba(52, 211, 153, 0.35)"
                                            : "rgba(255, 255, 255, 0.14)"}`,
                                        borderRadius: "6px",
                                        padding: "8px 10px",
                                        fontSize: "10.8px",
                                        lineHeight: "1.42",
                                        width: "100%",
                                        boxSizing: "border-box",
                                    }, children: diag.game_pid ? (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs("div", { style: { color: "#6ee7b7", fontWeight: 700, fontSize: "11.5px" }, children: ["\u25CF Running: ", activeGameTitle, " (", diag.game_exe || `PID ${diag.game_pid}`, ")"] }), SP_JSX.jsxs("div", { style: { marginTop: "4px", opacity: 0.9 }, children: [SP_JSX.jsxs("div", { children: [SP_JSX.jsx("b", { children: "Proton:" }), " ", diag.proton_used || "Default Proton", " ", diag.is_ge_proton_used ? "(Custom/GE ✓)" : "(Stock Valve)"] }), SP_JSX.jsxs("div", { children: [SP_JSX.jsx("b", { children: "Graphics API:" }), " ", diag.graphics_api || "Vulkan"] }), (diag.window_res || diag.display_res) && (SP_JSX.jsxs("div", { children: [SP_JSX.jsx("b", { children: "Render \u2192 Display:" }), " ", diag.window_res || "?", " \u2192", " ", diag.display_res || "Auto"] }))] })] })) : (SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsx("div", { style: { color: "#e5e7eb", fontWeight: 700, fontSize: "11.3px" }, children: "\u25CB No Game Currently Running" }), SP_JSX.jsx("div", { style: { marginTop: "3px", opacity: 0.84 }, children: "Hardware settings below show live kernel/SMU state. Launch any game and open this tab to verify which Proton, Upscaler & Vulkan options are actively hooking the game process." })] })) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ButtonItem, { layout: "below", onClick: () => refreshState(false), children: "Refresh Live Diagnostics" }) })] }), SP_JSX.jsx(DFL.PanelSection, { title: "Proton, Upscaler & Game Effect", children: diag.game_items.map((item, idx) => {
                            const badgeColor = item.status === "active"
                                ? "#6ee7b7"
                                : item.status === "inactive"
                                    ? "#fbbf24"
                                    : item.status === "standby"
                                        ? "#93c5fd"
                                        : "rgba(255,255,255,0.45)";
                            const badgeText = item.status === "active"
                                ? "✓ ACTIVE"
                                : item.status === "inactive"
                                    ? "⚠ NOT ACTIVE"
                                    : item.status === "standby"
                                        ? "◷ ARMED"
                                        : "OFF";
                            const borderCol = item.status === "inactive"
                                ? "rgba(251, 191, 36, 0.4)"
                                : item.status === "active"
                                    ? "rgba(52, 211, 153, 0.3)"
                                    : "rgba(255, 255, 255, 0.1)";
                            return (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: {
                                        width: "100%",
                                        boxSizing: "border-box",
                                        background: item.status === "inactive"
                                            ? "rgba(251, 191, 36, 0.09)"
                                            : "rgba(255, 255, 255, 0.04)",
                                        border: `1px solid ${borderCol}`,
                                        borderRadius: "6px",
                                        padding: "6px 8px",
                                    }, children: [SP_JSX.jsxs("div", { style: {
                                                display: "flex",
                                                justifyContent: "space-between",
                                                alignItems: "center",
                                                gap: "6px",
                                                fontSize: "11.3px",
                                                fontWeight: 600,
                                            }, children: [SP_JSX.jsx("span", { style: { minWidth: 0, overflowWrap: "break-word" }, children: item.label }), SP_JSX.jsx("span", { style: {
                                                        color: badgeColor,
                                                        fontSize: "10px",
                                                        fontWeight: 700,
                                                        whiteSpace: "nowrap",
                                                        flexShrink: 0,
                                                    }, children: badgeText })] }), SP_JSX.jsx("div", { style: {
                                                fontSize: "10.3px",
                                                lineHeight: "1.35",
                                                opacity: item.status === "off" ? 0.6 : 0.88,
                                                marginTop: "3px",
                                            }, children: item.detail })] }) }, `gm-${idx}`));
                        }) }), SP_JSX.jsx(DFL.PanelSection, { title: "Hardware & OS Effect", children: diag.hardware_items.map((item, idx) => {
                            const badgeColor = item.status === "active"
                                ? "#6ee7b7"
                                : item.status === "inactive"
                                    ? "#fbbf24"
                                    : "rgba(255,255,255,0.45)";
                            const badgeText = item.status === "active"
                                ? "✓ ACTIVE"
                                : item.status === "inactive"
                                    ? "⚠ NOT ACTIVE"
                                    : "STOCK";
                            return (SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs("div", { style: {
                                        width: "100%",
                                        boxSizing: "border-box",
                                        background: item.status === "inactive"
                                            ? "rgba(251, 191, 36, 0.09)"
                                            : "rgba(255, 255, 255, 0.04)",
                                        border: `1px solid ${item.status === "inactive"
                                            ? "rgba(251, 191, 36, 0.4)"
                                            : item.status === "active"
                                                ? "rgba(52, 211, 153, 0.28)"
                                                : "rgba(255, 255, 255, 0.1)"}`,
                                        borderRadius: "6px",
                                        padding: "6px 8px",
                                    }, children: [SP_JSX.jsxs("div", { style: {
                                                display: "flex",
                                                justifyContent: "space-between",
                                                alignItems: "center",
                                                gap: "6px",
                                                fontSize: "11.3px",
                                                fontWeight: 600,
                                            }, children: [SP_JSX.jsx("span", { children: item.label }), SP_JSX.jsx("span", { style: {
                                                        color: badgeColor,
                                                        fontSize: "10px",
                                                        fontWeight: 700,
                                                        whiteSpace: "nowrap",
                                                    }, children: badgeText })] }), SP_JSX.jsx("div", { style: {
                                                fontSize: "10.3px",
                                                lineHeight: "1.35",
                                                opacity: item.status === "off" ? 0.6 : 0.88,
                                                marginTop: "3px",
                                            }, children: item.detail })] }) }, `hw-${idx}`));
                        }) })] }))] }));
}
var index = definePlugin(() => {
    return {
        name: "OPTML Tuning",
        titleView: SP_JSX.jsx("div", { className: DFL.staticClasses.Title, children: "OPTML Tuning" }),
        content: SP_JSX.jsx(OptmlPanel, {}),
        icon: SP_JSX.jsx(FaSlidersH, {}),
        onDismount() { },
    };
});

export { index as default };
//# sourceMappingURL=index.js.map

import {
  ButtonItem,
  DialogButton,
  Field,
  Focusable,
  PanelSection,
  PanelSectionRow,
  Router,
  SliderField,
  TextField,
  ToggleField,
  gamepadDialogClasses,
  gamepadSliderClasses,
  getGamepadNavigationTrees,
  staticClasses,
} from "@decky/ui";
import { callable, definePlugin, toaster } from "@decky/api";
import { useEffect, useRef, useState } from "react";
import { FaSlidersH } from "react-icons/fa";

type ConfigMap = Record<string, any>;
type Opt = [data: string, label: string, hint: string];

interface UserPreset { id: string; name: string; config: ConfigMap; }
interface DiagItem { label: string; status: "active" | "standby" | "inactive" | "na" | "tip" | "off"; detail: string; }
interface FullState {
  config: ConfigMap;
  active_config: ConfigMap;
  stock: ConfigMap;
  user_presets: UserPreset[];
  is_temp_active: boolean;
  last_safe_reason: string | null;
  ge_install?: { status: string; pct: number; detail: string; tag: string; already_present?: boolean };
  proton_runtime?: {
    installed_protons: string[];
    ge_protons?: string[];
    has_ge_or_custom: boolean;
    steam_restart_required_for_ge?: boolean;
    ntsync_available: boolean;
    mesa_anti_lag_available: boolean;
    running_app_id?: string | null;
    running_app_name?: string;
    game_upscalers?: Record<string, ConfigMap>;
    game_upscaler_names?: Record<string, string>;
    upscaler_defaults?: ConfigMap;
  };
  diagnostics?: {
    game_pid?: number | null;
    game_exe?: string;
    proton_used?: string;
    is_ge_proton_used?: boolean;
    graphics_api?: string;
    display_res?: string;
    window_res?: string;
    gamescope_filter?: string;
    gamescope_sharpness?: number | null;
    gamescope_fsr_feedback?: number | null;
    hw_telemetry?: {
      gpu_sclk_mhz?: number;
      gpu_mclk_mhz?: number;
      gpu_vddgfx_mv?: number;
      gpu_power_w?: number;
      gpu_edge_c?: number;
      gpu_hotspot_c?: number;
      gpu_mem_c?: number;
      cpu_temp_c?: number;
    };
    hardware_items: DiagItem[];
    game_items: DiagItem[];
    recommendations?: DiagItem[];
  };
  boot?: {
    srso_off_active: boolean;
    grub_srso_off: boolean;
    reboot_required_for_srso: boolean;
    mitigations_off_active?: boolean;
    grub_mitigations_off?: boolean;
    reboot_required_for_mitigations?: boolean;
    hdmi_frl_active?: boolean;
    grub_hdmi_frl?: boolean;
    reboot_required_for_hdmi_frl?: boolean;
  };
  gpu: { od_active: boolean; ppfeaturemask: string; grub_od_enabled: boolean; reboot_required_for_od: boolean };
}
interface RpcRes { ok: boolean; error?: string; warnings?: string[]; preset?: UserPreset; state?: FullState; }

const getStateRpc = callable<[], RpcRes>("get_state");
const applySettingsRpc = callable<[updates: ConfigMap, persist: boolean], RpcRes>("apply_settings");
const savePresetRpc = callable<[draft: ConfigMap, name: string, id?: string | null], RpcRes>("save_preset");
const loadPresetRpc = callable<[id: string, persist: boolean], RpcRes>("load_preset");
const renamePresetRpc = callable<[id: string, name: string], RpcRes>("rename_preset");
const deletePresetRpc = callable<[id: string], RpcRes>("delete_preset");
const resetStockRpc = callable<[resetBootloader?: boolean], RpcRes>("reset_stock");
const setBootFlagRpc = callable<[key: string, enable: boolean], RpcRes>("set_boot_flag");
const updateGameUpscalerRpc = callable<[appId: string, updates: ConfigMap, name: string], RpcRes>("update_game_upscaler");
const resetGameUpscalerRpc = callable<[appId: string], RpcRes>("reset_game_upscaler");
const installGeProtonRpc = callable<[], RpcRes>("install_ge_proton");
const restartSteamRpc = callable<[], { ok: boolean; error?: string }>("restart_steam_client");
const rebootRpc = callable<[], { ok: boolean; error?: string }>("reboot_system");

const OPTS: Record<string, Opt[]> = {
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

const DEFAULT_UPSCALER: ConfigMap = {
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
.optml-root .${gamepadDialogClasses.FieldLabelRow}{display:flex!important;align-items:baseline!important;justify-content:space-between!important;gap:8px!important;width:100%!important}
.optml-root .${gamepadDialogClasses.FieldLabel}{font-size:13px!important;line-height:1.25!important;min-width:0!important;flex:1 1 auto!important}
.optml-root .${gamepadDialogClasses.FieldLabelValue},.optml-root .${gamepadSliderClasses.DescriptionValue},.optml-root .${gamepadSliderClasses.EditableValue},.optml-root .${gamepadSliderClasses.FakeEditableValue}{flex:0 0 auto!important;white-space:nowrap!important;font-size:12.5px!important;font-weight:600!important;color:#6ee7b7!important;margin-left:6px!important}
.optml-root .${gamepadDialogClasses.FieldDescription}{font-size:10.8px!important;line-height:1.3!important;margin-top:2px!important}
`;

function findScroller(el: HTMLElement | null): HTMLElement | null {
  for (let c = el?.parentElement ?? null; c; c = c.parentElement) {
    if (/(auto|scroll)/.test(window.getComputedStyle(c).overflowY) && c.scrollHeight > c.clientHeight) return c;
  }
  return null;
}

function focusNode(el: HTMLElement | null) {
  if (!el) return;
  try {
    const visit = (n: any): any => {
      if (!n) return null;
      const d = n.m_element || n.Element;
      if (d === el) return n;
      for (const ch of n.m_rgChildren || []) { const hit = visit(ch); if (hit) return hit; }
      return d && el.contains(d) ? n : null;
    };
    for (const t of getGamepadNavigationTrees?.() ?? []) {
      const hit = visit(t?.Root || t?.m_Root);
      if (hit?.BTakeFocus) { hit.BTakeFocus(2); return; }
    }
  } catch {}
  el.focus({ preventScroll: true });
}

function restoreFocusWithScroll(el: HTMLElement | null, closeFn: () => void) {
  const sc = findScroller(el), top = sc ? sc.scrollTop : null;
  closeFn();
  const apply = () => { if (sc && top !== null) sc.scrollTop = top; focusNode(el); };
  requestAnimationFrame(() => { apply(); setTimeout(apply, 30); });
}

function SelectRow({ label, desc, opts, value, disabled, disabledReason, onSelect }: {
  label: string; desc?: string; opts: Opt[]; value?: string; disabled?: boolean; disabledReason?: string; onSelect: (v: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const trigRef = useRef<HTMLDivElement | null>(null);
  const actRef = useRef<HTMLDivElement | null>(null);
  const lastActRef = useRef(0);
  const cur = opts.find((o) => o[0] === value);

  useEffect(() => { if (disabled && open) setOpen(false); }, [disabled, open]);
  useEffect(() => {
    if (open && actRef.current) requestAnimationFrame(() => { focusNode(actRef.current); actRef.current?.scrollIntoView({ block: "nearest" }); });
  }, [open]);

  const close = () => restoreFocusWithScroll(trigRef.current, () => setOpen(false));
  const toggleOpen = () => {
    if (disabled) return;
    const now = Date.now();
    if (now - lastActRef.current < 120) return;
    lastActRef.current = now;
    if (open) close(); else setOpen(true);
  };
  const sub = disabled && disabledReason ? <span style={{ color: "#fbbf24" }}>{disabledReason}</span> : cur ? (desc ? `${desc} — ${cur[2]}` : cur[2]) : desc;

  return (
    <PanelSectionRow>
      <div style={{ width: "100%", opacity: disabled ? 0.48 : 1 }}>
        <Field
          ref={trigRef}
          label={label}
          description={sub}
          focusable={!disabled}
          highlightOnFocus={!disabled}
          childrenLayout="below"
          bottomSeparator={open && !disabled ? "none" : "standard"}
          onActivate={toggleOpen}
          onClick={toggleOpen}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", background: open ? "rgba(255,255,255,.16)" : "rgba(255,255,255,.09)", borderRadius: 4, padding: "6px 10px", fontSize: 12, fontWeight: 500 }}>
            <span>{cur ? cur[1] : "Select..."}</span>
            <span style={{ opacity: 0.75, marginLeft: 8 }}>{disabled ? "🔒" : open ? "▲" : "▼"}</span>
          </div>
        </Field>
        {open && !disabled && (
          <Focusable
            flow-children="column"
            onCancel={(e: CustomEvent) => { e.stopPropagation(); e.preventDefault(); close(); }}
            style={{ display: "flex", flexDirection: "column", gap: 4, padding: "4px 0 10px 8px", borderLeft: "2px solid rgba(110,231,183,.55)", marginBottom: 6 }}
          >
            {opts.map(([k, lbl, hint], i) => {
              const sel = k === value || (!cur && i === 0);
              return (
                <DialogButton
                  key={k}
                  ref={sel ? actRef : undefined}
                  style={{ textAlign: "left", padding: "7px 10px", background: k === value ? "rgba(110,231,183,.18)" : undefined }}
                  onClick={(e: MouseEvent) => { e.stopPropagation(); onSelect(k); close(); }}
                >
                  <div style={{ fontSize: 12, fontWeight: 600 }}>{k === value ? `● ${lbl}` : lbl}</div>
                  <div style={{ fontSize: 10.5, opacity: 0.8, fontWeight: 400, lineHeight: 1.3, marginTop: 2, whiteSpace: "normal" }}>{hint}</div>
                </DialogButton>
              );
            })}
          </Focusable>
        )}
      </div>
    </PanelSectionRow>
  );
}

function Accordion({ title, count = 0, defaultOpen = true, children }: { title: string; count?: number; defaultOpen?: boolean; children: any }) {
  const [open, setOpen] = useState(defaultOpen);
  const ref = useRef<HTMLDivElement | null>(null);
  const lastActRef = useRef(0);
  const toggle = () => {
    const now = Date.now();
    if (now - lastActRef.current < 120) return;
    lastActRef.current = now;
    restoreFocusWithScroll(ref.current, () => setOpen((p) => !p));
  };
  return (
    <div style={{ marginTop: 6 }}>
      <Field
        ref={ref}
        focusable
        highlightOnFocus
        padding="compact"
        bottomSeparator={open ? "thick" : "standard"}
        onActivate={toggle}
        onClick={toggle}
        label={
          <div style={{ display: "flex", justifyContent: "space-between", width: "100%", fontWeight: 700, fontSize: 12, letterSpacing: "0.03em", textTransform: "uppercase", color: "#e5e7eb" }}>
            <span>{title}{count > 0 && <span style={{ color: "#6ee7b7", marginLeft: 6 }}>• {count}</span>}</span>
            <span style={{ opacity: 0.75 }}>{open ? "▾" : "▸"}</span>
          </div>
        }
      />
      {open && <PanelSection>{children}</PanelSection>}
    </div>
  );
}

const SliderRow = (p: { label: string; desc: string; value: number; min: number; max: number; step: number; suffix?: string; reset: number; disabled?: boolean; onChange: (v: number) => void }) => (
  <PanelSectionRow>
    <SliderField label={p.label} description={p.desc} value={p.value} min={p.min} max={p.max} step={p.step} valueSuffix={p.suffix} showValue resetValue={p.reset} disabled={p.disabled} onChange={p.onChange} />
  </PanelSectionRow>
);

const ToggleRow = (p: { label: string; desc: string; checked: boolean; disabled?: boolean; onChange: (v: boolean) => void }) => (
  <PanelSectionRow>
    <ToggleField label={p.label} description={p.desc} checked={p.checked} disabled={p.disabled} onChange={p.onChange} />
  </PanelSectionRow>
);

function setSteamResOverride(appId: string | null, res: string): boolean {
  if (!appId || appId === "_default") return false;
  try {
    const apps = (window as any).SteamClient?.Apps;
    if (apps?.SetAppResolutionOverride) { apps.SetAppResolutionOverride(Number(appId), !res || res === "native" ? "Default" : res); return true; }
  } catch {}
  return false;
}

function getRouterApp(): { id: string; name: string } | null {
  try {
    const a: any = Router?.MainRunningApp;
    const id = a?.appid ?? Router?.MainRunningAppID;
    if (id && Number(id) > 0) return { id: String(id), name: String(a?.display_name || a?.sort_as || `App ${id}`) };
  } catch {}
  return null;
}

function configsEqual(a: ConfigMap, b: ConfigMap, stock: ConfigMap): boolean {
  return Object.keys(stock).every((k) => (a[k] ?? stock[k]) === (b[k] ?? stock[k]));
}

function summarizePreset(c: ConfigMap, s: ConfigMap): string {
  const p: string[] = [];
  if (c["gpu.vddgfx_offset_mv"] !== s["gpu.vddgfx_offset_mv"]) p.push(`${c["gpu.vddgfx_offset_mv"]}mV`);
  if (c["gpu.sclk_max_mhz"] !== s["gpu.sclk_max_mhz"]) p.push(`${c["gpu.sclk_max_mhz"]}MHz GPU`);
  if (c["gpu.mclk_max_mhz"] !== s["gpu.mclk_max_mhz"]) p.push(`${c["gpu.mclk_max_mhz"]}MHz VRAM`);
  if (c["gpu.power_cap_w"] !== s["gpu.power_cap_w"]) p.push(`${c["gpu.power_cap_w"]}W`);
  if (c["cpu.stapm_limit_w"] !== s["cpu.stapm_limit_w"] || c["cpu.fast_limit_w"] !== s["cpu.fast_limit_w"]) p.push(`CPU ${c["cpu.stapm_limit_w"]}/${c["cpu.slow_limit_w"]}/${c["cpu.fast_limit_w"]}W`);
  if (c["cpu.scx_scheduler"] !== s["cpu.scx_scheduler"]) p.push(`LAVD:${c["cpu.scx_scheduler"]}`);
  if (p.length) return p.slice(0, 5).join(" · ");
  const diffs = Object.keys(s).filter((k) => (c[k] ?? s[k]) !== s[k]).length;
  return diffs ? `${diffs} custom setting(s)` : "Factory Stock";
}

function DiagCard({ item, stockLabel = "OFF" }: { item: DiagItem; stockLabel?: string }) {
  const map = {
    active: ["#6ee7b7", "✓ ACTIVE", "rgba(52,211,153,.3)", "rgba(255,255,255,.04)"],
    inactive: ["#fbbf24", "⚠ NOT ACTIVE", "rgba(251,191,36,.4)", "rgba(251,191,36,.09)"],
    standby: ["#93c5fd", "◷ ARMED", "rgba(255,255,255,.1)", "rgba(255,255,255,.04)"],
    na: ["rgba(148,163,184,.9)", "— N/A", "rgba(255,255,255,.12)", "rgba(255,255,255,.03)"],
    tip: ["#38bdf8", "💡 TIP", "rgba(56,189,248,.35)", "rgba(56,189,248,.07)"],
    off: ["rgba(255,255,255,.45)", stockLabel, "rgba(255,255,255,.1)", "rgba(255,255,255,.04)"],
  }[item.status] ?? ["rgba(255,255,255,.45)", stockLabel, "rgba(255,255,255,.1)", "rgba(255,255,255,.04)"];
  return (
    <PanelSectionRow>
      <Focusable
        tabIndex={0}
        focusClassName="focused"
        className="optml-card"
        onActivate={() => {}}
        style={{ width: "100%", boxSizing: "border-box", background: map[3], border: `1px solid ${map[2]}`, borderRadius: 6, padding: "6px 8px" }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, fontSize: 11.3, fontWeight: 600 }}>
          <span>{item.label}</span>
          <span style={{ color: map[0], fontSize: 10, fontWeight: 700, whiteSpace: "nowrap" }}>{map[1]}</span>
        </div>
        <div style={{ fontSize: 10.3, lineHeight: 1.35, opacity: item.status === "off" ? 0.6 : 0.88, marginTop: 2 }}>{item.detail}</div>
      </Focusable>
    </PanelSectionRow>
  );
}

function OptmlPanel() {
  const [tab, setTab] = useState<"hardware" | "proton" | "status">("hardware");
  const [data, setData] = useState<FullState | null>(null);
  const [draft, setDraft] = useState<ConfigMap>({});
  const [upscalers, setUpscalers] = useState<Record<string, ConfigMap>>({});
  const [persist, setPersist] = useState(true);
  const [instant, setInstant] = useState(true);
  const [applying, setApplying] = useState(false);

  const [presetsOpen, setPresetsOpen] = useState(false);
  const [saveOpen, setSaveOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [renameId, setRenameId] = useState<string | null>(null);
  const [renameTxt, setRenameTxt] = useState("");
  const [delId, setDelId] = useState<string | null>(null);

  const presetsRef = useRef<HTMLDivElement | null>(null);
  const presetsActRef = useRef(0);
  const tabActRef = useRef(0);
  const busyRef = useRef(false);
  const prevGeRef = useRef("idle");
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingRef = useRef<ConfigMap>({});
  const upTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const upPendingRef = useRef<{ scope: string; title: string; updates: ConfigMap } | null>(null);
  const upSeqRef = useRef(0);

  const sync = (res: RpcRes, resetDraft = false, expectedUpSeq?: number) => {
    if (!res.ok || !res.state) {
      if (res.error) toaster.toast({ title: "OPTML Error", body: res.error });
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
    if (res.warnings?.length) toaster.toast({ title: "OPTML Notice", body: res.warnings[0] });
  };

  const refresh = async (resetDraft = false) => { if (!busyRef.current) sync(await getStateRpc(), resetDraft); };

  useEffect(() => {
    let live = true;
    refresh(true);
    const onVis = () => { if (live && !document.hidden) refresh(false); };
    document.addEventListener("visibilitychange", onVis);
    return () => {
      live = false;
      document.removeEventListener("visibilitychange", onVis);
      if (timerRef.current) clearTimeout(timerRef.current);
      if (upTimerRef.current) clearTimeout(upTimerRef.current);
    };
  }, []);

  const ge = data?.ge_install ?? { status: "idle", pct: 0, detail: "", tag: "" };
  const geBusy = ["checking", "downloading", "verifying", "extracting"].includes(ge.status);

  useEffect(() => {
    const prev = prevGeRef.current;
    if (prev !== ge.status) {
      prevGeRef.current = ge.status;
      if (["checking", "downloading", "verifying", "extracting"].includes(prev)) {
        if (ge.status === "done") toaster.toast({ title: ge.already_present ? "GE-Proton Up to Date" : "GE-Proton Installed", body: ge.detail });
        else if (ge.status === "error") toaster.toast({ title: "GE-Proton Failed", body: ge.detail });
      }
    }
    if (!geBusy) return;
    const iv = setInterval(() => refresh(false), 1200);
    return () => clearInterval(iv);
  }, [ge.status, geBusy]);

  const pr = data?.proton_runtime;
  const rApp = getRouterApp();
  const appId = rApp?.id || pr?.running_app_id || null;
  const scopeKey = appId || "_default";
  const gameTitle = appId ? (rApp?.id === appId ? rApp.name : "") || pr?.running_app_name || pr?.game_upscaler_names?.[appId] || `App ${appId}` : "Global Default";
  const upBase = pr?.upscaler_defaults ?? DEFAULT_UPSCALER;
  const globalUp: ConfigMap = { ...upBase, ...(upscalers["_default"] ?? {}) };
  const hasOverride = Boolean(appId && upscalers[appId] !== undefined);
  const curUp: ConfigMap = appId && hasOverride ? { ...upBase, ...upscalers[appId] } : { ...globalUp };

  useEffect(() => {
    if (!appId || hasOverride || !globalUp.force_render_res || globalUp.force_render_res === "native") return;
    try {
      const apps = (window as any).SteamClient?.Apps;
      apps?.GetResolutionOverrideForApp?.(Number(appId)).then((cur: string) => {
        if (!cur || cur === "Default") apps.SetAppResolutionOverride(Number(appId), String(globalUp.force_render_res));
      });
    } catch {}
  }, [appId, hasOverride, globalUp.force_render_res]);

  if (!data) {
    return <PanelSection title="OPTML Tuning"><PanelSectionRow><div style={{ fontSize: 12, opacity: 0.8 }}>Loading...</div></PanelSectionRow></PanelSection>;
  }

  const stock = data.stock;
  const presets = data.user_presets ?? [];
  const nextDefaultName = (() => {
    const used = new Set(presets.map((p) => p.name.trim().toLowerCase()));
    let n = 1; while (used.has(`preset ${n}`)) n++; return `Preset ${n}`;
  })();
  const matchedPreset = presets.find((p) => configsEqual(p.config, draft, stock));
  const dirty = Object.keys(draft).filter((k) => draft[k] !== data.active_config[k]);

  const runAction = async (fn: () => Promise<RpcRes>, resetDraft = false, toastTitle?: string, toastBody?: string) => {
    if (busyRef.current) return;
    busyRef.current = true; setApplying(true);
    try {
      const res = await fn();
      sync(res, resetDraft);
      if (res.ok && toastTitle) toaster.toast({ title: toastTitle, body: toastBody || "" });
    } finally { busyRef.current = false; setApplying(false); }
  };

  const commit = (next: ConfigMap, pMode: boolean, showToast = true) =>
    runAction(
      () => applySettingsRpc(next, pMode),
      false,
      showToast ? (pMode ? "Saved & Active" : "Applied Temporarily") : undefined,
      pMode ? "Persistent across reboots." : "Resets on next reboot."
    );

  const setField = (key: string, val: any) => {
    const next = { ...draft, [key]: val };
    if (key === "gpu.sclk_min_mhz" && val > next["gpu.sclk_max_mhz"]) next["gpu.sclk_max_mhz"] = val;
    if (key === "gpu.sclk_max_mhz" && val < next["gpu.sclk_min_mhz"]) next["gpu.sclk_min_mhz"] = val;
    setDraft(next);
    pendingRef.current = next;
    if (instant) {
      if (timerRef.current) clearTimeout(timerRef.current);
      timerRef.current = setTimeout(() => commit(pendingRef.current, persist, false), 450);
    }
  };

  const flushUpscaler = async (seq: number) => {
    const job = upPendingRef.current;
    if (!job) return;
    upPendingRef.current = null;
    sync(await updateGameUpscalerRpc(job.scope, job.updates, job.title), false, seq);
  };

  const setUpscaler = (key: string, val: any, debounceMs = 0) => {
    const upd: ConfigMap = { [key]: val };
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
    if (upTimerRef.current) clearTimeout(upTimerRef.current);
    if (debounceMs > 0) {
      upTimerRef.current = setTimeout(() => { flushUpscaler(seq); }, debounceMs);
    } else {
      flushUpscaler(seq);
    }
  };

  const onResetAll = (scrubGrub: boolean) => {
    if (timerRef.current) clearTimeout(timerRef.current);
    for (const id of Object.keys(upscalers)) if (id !== "_default") setSteamResOverride(id, "native");
    if (appId) setSteamResOverride(appId, "native");
    runAction(
      () => resetStockRpc(scrubGrub),
      true,
      scrubGrub ? "Stock + EFI Reset" : "Reset to Factory Stock",
      scrubGrub ? "All settings & A/B EFI GRUB flags scrubbed. Reboot once." : "Hardware, Proton & Upscalers restored to stock."
    );
  };

  const g = data.gpu;
  const b = data.boot ?? { srso_off_active: false, grub_srso_off: false, reboot_required_for_srso: false };
  const hasGe = Boolean(pr?.has_ge_or_custom);
  const geLockMsg = "Install GE-Proton in Step 1 above first.";

  const modCount = (pfx: string) => Object.keys(draft).filter((k) => k.startsWith(pfx) && draft[k] !== stock[k]).length;
  const hwMods = Object.keys(draft).filter((k) => !k.startsWith("proton.") && draft[k] !== stock[k]).length;
  const upMods = (curUp.fsr4_rdna3 ? 1 : 0) + (curUp.upscaler_dll_upgrade ? 1 : 0) + (curUp.dlss_nvapi ? 1 : 0) + (curUp.force_render_res && curUp.force_render_res !== "native" ? 1 : 0) + (curUp.gamescope_upscaler && curUp.gamescope_upscaler !== "default" ? 1 : 0) + (Number(curUp.cas_sharpen ?? 0) > 0 ? 1 : 0);
  const vkMods = ["proton.vkd3d_8gb_vram", "proton.radv_nircache", "proton.radv_transfer_queue", "proton.shader_cache_gb", "proton.mesa_anti_lag"].filter((k) => draft[k] !== stock[k]).length;
  const syncMods = ["proton.ntsync", "proton.wayland", "proton.wayland_hdr", "proton.dxvk_frame_pace"].filter((k) => draft[k] !== stock[k]).length;
  const diag = data.diagnostics ?? { hardware_items: [], game_items: [] };
  const warnCount = [...diag.hardware_items, ...diag.game_items].filter((i) => i.status === "inactive").length;
  const closePresets = () => restoreFocusWithScroll(presetsRef.current, () => { setPresetsOpen(false); setRenameId(null); setDelId(null); });

  return (
    <div className="optml-root">
      <style>{CSS}</style>

      <div style={{ padding: "6px 12px 4px" }}>
        <Focusable flow-children="row" className="optml-tabs">
          {(
            [
              ["hardware", hwMods ? `Hardware • ${hwMods}` : "Hardware"],
              ["proton", upMods + vkMods + syncMods ? `Proton • ${upMods + vkMods + syncMods}` : "Proton"],
              ["status", warnCount ? `Status ⚠ ${warnCount}` : "Status"],
            ] as const
          ).map(([id, lbl]) => {
            const pickTab = () => {
              const now = Date.now();
              if (now - tabActRef.current < 120) return;
              tabActRef.current = now;
              setTab(id);
              if (id === "status") refresh(false);
            };
            return (
              <Focusable
                key={id}
                tabIndex={0}
                focusClassName="focused"
                className={`optml-tab${tab === id ? " active" : ""}`}
                onActivate={pickTab}
                onClick={pickTab}
              >
                {lbl}
              </Focusable>
            );
          })}
        </Focusable>
      </div>

      {tab === "hardware" ? (
        <>
          <PanelSection title="Presets & Mode">
            {data.last_safe_reason && (
              <PanelSectionRow>
                <div style={{ background: "rgba(248,113,113,.14)", border: "1px solid rgba(248,113,113,.45)", borderRadius: 6, padding: "6px 8px", fontSize: 11, color: "#fca5a5", width: "100%", boxSizing: "border-box" }}>
                  {data.last_safe_reason}
                </div>
              </PanelSectionRow>
            )}

            {(!instant || dirty.length > 0 || (data.is_temp_active && persist)) && (
              <PanelSectionRow>
                <ButtonItem layout="below" disabled={applying} onClick={() => commit(draft, persist, true)}>
                  {applying ? "Applying..." : dirty.length ? `Apply ${dirty.length} Change(s) (${persist ? "Save" : "Temp"})` : "Save Active Settings"}
                </ButtonItem>
              </PanelSectionRow>
            )}

            <PanelSectionRow>
              <div style={{ width: "100%" }}>
                <Field
                  ref={presetsRef}
                  label="Custom Presets"
                  description={matchedPreset ? `${matchedPreset.name} — ${summarizePreset(matchedPreset.config, stock)}` : "Load, overwrite, rename or delete presets"}
                  focusable
                  highlightOnFocus
                  childrenLayout="below"
                  bottomSeparator={presetsOpen ? "none" : "standard"}
                  onActivate={() => { const n = Date.now(); if (n - presetsActRef.current < 120) return; presetsActRef.current = n; presetsOpen ? closePresets() : setPresetsOpen(true); }}
                  onClick={() => { const n = Date.now(); if (n - presetsActRef.current < 120) return; presetsActRef.current = n; presetsOpen ? closePresets() : setPresetsOpen(true); }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", background: presetsOpen ? "rgba(255,255,255,.16)" : "rgba(255,255,255,.09)", borderRadius: 4, padding: "6px 10px", fontSize: 12, fontWeight: 500 }}>
                    <span>{matchedPreset ? `● ${matchedPreset.name} (${presets.length})` : presets.length ? `${presets.length} saved` : "None saved"}</span>
                    <span style={{ opacity: 0.75 }}>{presetsOpen ? "▲" : "▼"}</span>
                  </div>
                </Field>

                {presetsOpen && (
                  <Focusable
                    flow-children="column"
                    onCancel={(e: CustomEvent) => { e.stopPropagation(); e.preventDefault(); closePresets(); }}
                    style={{ display: "flex", flexDirection: "column", gap: 8, padding: "6px 0 10px 8px", borderLeft: "2px solid rgba(110,231,183,.55)", marginBottom: 6 }}
                  >
                    {!presets.length ? (
                      <div style={{ fontSize: 11, opacity: 0.8, padding: "4px 6px" }}>No presets yet. Click "+ Save Preset" below.</div>
                    ) : (
                      presets.map((p) => {
                        const matched = configsEqual(p.config, draft, stock);
                        return (
                          <div key={p.id} style={{ background: "rgba(255,255,255,.04)", borderRadius: 6, padding: 6, display: "flex", flexDirection: "column", gap: 5 }}>
                            <DialogButton
                              style={{ textAlign: "left", padding: "7px 10px", background: matched ? "rgba(110,231,183,.18)" : undefined }}
                              onClick={(e: MouseEvent) => {
                                e.stopPropagation();
                                if (timerRef.current) clearTimeout(timerRef.current);
                                runAction(() => loadPresetRpc(p.id, persist), true, `Loaded: ${p.name}`).then(closePresets);
                              }}
                            >
                              <div style={{ fontSize: 12, fontWeight: 600 }}>{matched ? `● ${p.name}` : p.name}</div>
                              <div style={{ fontSize: 10.5, opacity: 0.8, marginTop: 2, whiteSpace: "normal" }}>{summarizePreset(p.config, stock)}</div>
                            </DialogButton>

                            {renameId === p.id ? (
                              <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                                <TextField label="New Name" placeholder={p.name} value={renameTxt} onChange={(e) => setRenameTxt((e?.target as HTMLInputElement)?.value ?? "")} />
                                <Focusable flow-children="row" style={{ display: "flex", gap: 6 }}>
                                  <DialogButton style={{ flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0 }} onClick={() => runAction(() => renamePresetRpc(p.id, renameTxt.trim()), false, "Renamed").then(() => setRenameId(null))}>Save</DialogButton>
                                  <DialogButton style={{ flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0 }} onClick={() => setRenameId(null)}>Cancel</DialogButton>
                                </Focusable>
                              </div>
                            ) : delId === p.id ? (
                              <Focusable flow-children="row" style={{ display: "flex", gap: 6 }}>
                                <DialogButton style={{ flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0, background: "rgba(239,68,68,.32)" }} onClick={() => runAction(() => deletePresetRpc(p.id), false, `Deleted: ${p.name}`).then(() => setDelId(null))}>Delete</DialogButton>
                                <DialogButton style={{ flex: 1, padding: "5px 8px", fontSize: 11, minWidth: 0 }} onClick={() => setDelId(null)}>Cancel</DialogButton>
                              </Focusable>
                            ) : (
                              <Focusable flow-children="row" style={{ display: "flex", gap: 5 }}>
                                <DialogButton style={{ flex: 1, padding: "4px 6px", fontSize: 10.5, minWidth: 0 }} onClick={() => runAction(() => savePresetRpc(draft, p.name, p.id), false, `Updated: ${p.name}`)}>Overwrite</DialogButton>
                                <DialogButton style={{ flex: 1, padding: "4px 6px", fontSize: 10.5, minWidth: 0 }} onClick={() => { setDelId(null); setRenameId(p.id); setRenameTxt(p.name); }}>Rename</DialogButton>
                                <DialogButton style={{ flex: 1, padding: "4px 6px", fontSize: 10.5, minWidth: 0 }} onClick={() => { setRenameId(null); setDelId(p.id); }}>Delete</DialogButton>
                              </Focusable>
                            )}
                          </div>
                        );
                      })
                    )}
                  </Focusable>
                )}
              </div>
            </PanelSectionRow>

            <PanelSectionRow>
              {!saveOpen ? (
                <ButtonItem layout="below" onClick={() => { setNewName(""); setSaveOpen(true); }}>+ Save Preset...</ButtonItem>
              ) : (
                <Focusable
                  flow-children="column"
                  onCancel={(e: CustomEvent) => { e.stopPropagation(); e.preventDefault(); setSaveOpen(false); }}
                  style={{ width: "100%", display: "flex", flexDirection: "column", gap: 6, padding: "6px 0 8px 8px", borderLeft: "2px solid rgba(110,231,183,.55)" }}
                >
                  <TextField label="Name (Optional)" description={`Empty = "${nextDefaultName}"`} placeholder={nextDefaultName} value={newName} onChange={(e) => setNewName((e?.target as HTMLInputElement)?.value ?? "")} />
                  <Focusable flow-children="row" style={{ display: "flex", gap: 6 }}>
                    <DialogButton style={{ flex: 2, padding: "6px 8px", fontSize: 11.5, minWidth: 0, background: "rgba(110,231,183,.22)" }} onClick={() => runAction(() => savePresetRpc(draft, newName.trim(), null), false, "Preset Saved").then(() => setSaveOpen(false))}>
                      {`Save "${newName.trim() || nextDefaultName}"`}
                    </DialogButton>
                    <DialogButton style={{ flex: 1, padding: "6px 8px", fontSize: 11.5, minWidth: 0 }} onClick={() => setSaveOpen(false)}>Cancel</DialogButton>
                  </Focusable>
                </Focusable>
              )}
            </PanelSectionRow>

            <ToggleRow label="Persist Across Reboots" desc="ON = saved (45s Crash-Guard). OFF = resets on reboot." checked={persist} onChange={setPersist} />
            <ToggleRow label="Instant Apply" desc="ON = applies 0.45s after change. OFF = manual Apply button." checked={instant} onChange={setInstant} />
          </PanelSection>

          <Accordion title="GPU OverDrive & Power" count={modCount("gpu.")} defaultOpen>
            {!g.od_active && <PanelSectionRow><div style={{ color: "#fbbf24", fontSize: 11 }}>Enable GPU OverDrive in Bootloader below & reboot once.</div></PanelSectionRow>}
            <SliderRow label="GPU Undervolt" desc="Stock 0 mV. -25 to -40 mV boosts higher or saves ~15% watts." value={Number(draft["gpu.vddgfx_offset_mv"] ?? 0)} min={-100} max={0} step={5} suffix=" mV" reset={0} disabled={!g.od_active} onChange={(v) => setField("gpu.vddgfx_offset_mv", v)} />
            <SliderRow label="GPU Max Clock" desc="Default 2450 MHz. 2550 MHz OC, or 2050 MHz for cool efficiency." value={Number(draft["gpu.sclk_max_mhz"] ?? 2450)} min={500} max={2550} step={25} suffix=" MHz" reset={2450} disabled={!g.od_active} onChange={(v) => setField("gpu.sclk_max_mhz", v)} />
            <SliderRow label="VRAM Clock" desc="Samsung GDDR6 (Stock 1125 MHz). 1175–1200 MHz = +7% bandwidth." value={Number(draft["gpu.mclk_max_mhz"] ?? 1125)} min={456} max={1200} step={5} suffix=" MHz" reset={1125} disabled={!g.od_active} onChange={(v) => setField("gpu.mclk_max_mhz", v)} />
            <SliderRow label="GPU Power Cap" desc="Stock 110 W. 80–90 W + UV saves 25 W heat at ~97% FPS." value={Number(draft["gpu.power_cap_w"] ?? 110)} min={55} max={110} step={5} suffix=" W" reset={110} onChange={(v) => setField("gpu.power_cap_w", v)} />
            <SelectRow label="Workload Profile" opts={OPTS.gpuProf} value={draft["gpu.power_profile"] ?? "default"} onSelect={(v) => setField("gpu.power_profile", v)} />
            <SliderRow label="GPU Min Clock" desc="Min active 3D clock (Stock 255 MHz; keeps idle GFXOFF)." value={Number(draft["gpu.sclk_min_mhz"] ?? 255)} min={255} max={2550} step={25} suffix=" MHz" reset={255} disabled={!g.od_active} onChange={(v) => setField("gpu.sclk_min_mhz", v)} />
            <SelectRow label="DPM Override" opts={OPTS.dpm} value={draft["gpu.dpm_level"] ?? "auto"} onSelect={(v) => setField("gpu.dpm_level", v)} />
          </Accordion>

          <Accordion title="CPU & Hybrid Zen 4 / 4c" count={modCount("cpu.")} defaultOpen={false}>
            <SelectRow label="Hybrid Scheduler (scx_lavd)" opts={OPTS.scx} value={draft["cpu.scx_scheduler"] ?? "off"} onSelect={(v) => setField("cpu.scx_scheduler", v)} />
            {draft["cpu.scx_scheduler"] && draft["cpu.scx_scheduler"] !== "off" && (
              <ToggleRow label="↳ LAVD 2 ms Low-Latency Slice" desc="Cuts max scheduling slice from 5 ms to 2 ms for tighter 1% lows." checked={Boolean(draft["cpu.scx_low_latency"])} onChange={(v) => setField("cpu.scx_low_latency", v)} />
            )}
            <ToggleRow label="Pin Background to Zen 4c" desc="Kernel cgroup v2 AllowedCPUs + steamwebhelper pinned off 4.86 GHz Zen 4." checked={Boolean(draft["cpu.hybrid_pin_background"])} onChange={(v) => setField("cpu.hybrid_pin_background", v)} />
            <ToggleRow label="Offload I/O IRQs to Zen 4c" desc="Routes USB, network & GPU interrupts to Zen 4c cores." checked={Boolean(draft["cpu.irq_pin_zen4c"])} onChange={(v) => setField("cpu.irq_pin_zen4c", v)} />
            <ToggleRow label="Disable Deep C3 Sleep" desc="Eliminates 350 µs C3 wake jitter (keeps C1/C2 1–18 µs; ~1–2 W idle)." checked={Boolean(draft["cpu.disable_c3"])} onChange={(v) => setField("cpu.disable_c3", v)} />
            <SelectRow label="Energy Pref (EPP)" opts={OPTS.epp} value={draft["cpu.epp"] ?? "balance_performance"} onSelect={(v) => setField("cpu.epp", v)} />
            <SliderRow label="STAPM Sustained" desc="Stock 28 W (Max 30 W; 18–22 W quiet eco)." value={Number(draft["cpu.stapm_limit_w"] ?? 28)} min={10} max={30} step={1} suffix=" W" reset={28} onChange={(v) => setField("cpu.stapm_limit_w", v)} />
            <SliderRow label="Slow PPT Boost" desc="Medium boost budget (Stock 41 W, Max 43 W)." value={Number(draft["cpu.slow_limit_w"] ?? 41)} min={10} max={43} step={1} suffix=" W" reset={41} onChange={(v) => setField("cpu.slow_limit_w", v)} />
            <SliderRow label="Fast PPT Burst" desc="Peak burst limit (Stock 51 W, Max 53 W)." value={Number(draft["cpu.fast_limit_w"] ?? 51)} min={15} max={53} step={1} suffix=" W" reset={51} onChange={(v) => setField("cpu.fast_limit_w", v)} />
            <SliderRow label="STAPM Window" desc="0s = Auto (275s). 600–1800s holds 43 W boost longer." value={draft["cpu.stapm_time_s"] === "auto" ? 0 : Number(draft["cpu.stapm_time_s"])} min={0} max={3600} step={60} suffix=" s" reset={0} onChange={(v) => setField("cpu.stapm_time_s", v === 0 ? "auto" : String(Math.max(10, v)))} />
            <SliderRow label="Slow PPT Window" desc="0s = Auto (5s). Short burst window." value={draft["cpu.slow_time_s"] === "auto" ? 0 : Number(draft["cpu.slow_time_s"])} min={0} max={300} step={5} suffix=" s" reset={0} onChange={(v) => setField("cpu.slow_time_s", v === 0 ? "auto" : String(v))} />
            <ToggleRow label="Core Boost" desc="ON = 4.86 GHz boost. OFF = 3.20 GHz ultra-efficient base." checked={Boolean(draft["cpu.boost"])} onChange={(v) => setField("cpu.boost", v)} />
            <SliderRow label="Zen 4 Max Clock" desc="2× Big Cores (Max 4864 MHz; 4300 MHz trims peak voltage)." value={Number(draft["cpu.zen4_max_khz"] ?? 4863535) >= 4850000 ? 4864 : Math.round(Number(draft["cpu.zen4_max_khz"]) / 1000)} min={1600} max={4864} step={50} suffix=" MHz" reset={4864} onChange={(v) => setField("cpu.zen4_max_khz", v >= 4850 ? 4863535 : v * 1000)} />
            <SliderRow label="Zen 4c Max Clock" desc="4× Dense Cores (Max 3573 MHz)." value={Number(draft["cpu.zen4c_max_khz"] ?? 4863535) >= 3570000 ? 3573 : Math.round(Number(draft["cpu.zen4c_max_khz"]) / 1000)} min={1600} max={3573} step={50} suffix=" MHz" reset={3573} onChange={(v) => setField("cpu.zen4c_max_khz", v >= 3570 ? 4863535 : v * 1000)} />
            <SliderRow label="Temp Target (Tctl)" desc="Stock 100 °C. 80–85 °C limits heat & fan speed." value={Number(draft["cpu.thm_limit_c"] ?? 100)} min={65} max={100} step={1} suffix=" °C" reset={100} onChange={(v) => setField("cpu.thm_limit_c", v)} />
            <SliderRow label="VRM Current (TDC)" desc="Sustained VRM current (Stock 54 A)." value={Number(draft["cpu.tdc_limit_a"] ?? 54)} min={20} max={75} step={1} suffix=" A" reset={54} onChange={(v) => setField("cpu.tdc_limit_a", v)} />
            <SliderRow label="VRM Peak (EDC)" desc="Peak VRM current (Stock 105 A)." value={Number(draft["cpu.edc_limit_a"] ?? 105)} min={35} max={130} step={5} suffix=" A" reset={105} onChange={(v) => setField("cpu.edc_limit_a", v)} />
            <SelectRow label="SMU Bias" opts={OPTS.smuBias} value={draft["cpu.smu_perf_mode"] ?? "auto"} onSelect={(v) => setField("cpu.smu_perf_mode", v)} />
          </Accordion>

          <Accordion title="Memory & SSD Guard" count={modCount("ssd.") + ["sys.swappiness", "sys.mem_latency_tune", "sys.thp"].filter((k) => draft[k] !== stock[k]).length} defaultOpen={false}>
            <ToggleRow label="Memory & I/O Anti-Stutter" desc="THP defrag=never, shmem hugepages, MGLRU 1s TTL, kswapd boost=0, timer pin & dirty caps." checked={Boolean(draft["sys.mem_latency_tune"])} onChange={(v) => setField("sys.mem_latency_tune", v)} />
            <ToggleRow label="NVMe Zero-Stutter I/O" desc="Sets NVMe APST QoS to 0 µs (stops 100 ms deep-sleep stutters) + rq_affinity=2, wbt=0, 256K RA." checked={Boolean(draft["ssd.nvme_low_latency"])} onChange={(v) => setField("ssd.nvme_low_latency", v)} />
            <ToggleRow label="SSD Wear Guard" desc="Enables noatime on /home & /var + weekly NVMe fstrim." checked={Boolean(draft["ssd.wear_guard"])} onChange={(v) => setField("ssd.wear_guard", v)} />
            <ToggleRow label="RAM System Logs" desc="Keeps journald & gpu-trace logs in RAM instead of SSD writes." checked={Boolean(draft["ssd.ram_logs"])} onChange={(v) => setField("ssd.ram_logs", v)} />
            <SliderRow label="SSD Writeback" desc="Dirty cache flush interval (Stock 5 s; 15–30 s merges small writes)." value={Number(draft["ssd.writeback_s"] ?? 5)} min={5} max={60} step={5} suffix=" s" reset={5} onChange={(v) => setField("ssd.writeback_s", v)} />
            <SliderRow label="VM Swappiness" desc="ZRAM swap eagerness (Stock 60; 15–20 keeps games in DDR5 RAM)." value={Number(draft["sys.swappiness"] ?? 60)} min={0} max={200} step={5} reset={60} onChange={(v) => setField("sys.swappiness", v)} />
            <SelectRow label="Huge Pages (THP)" opts={OPTS.thp} value={draft["sys.thp"] ?? "always"} onSelect={(v) => setField("sys.thp", v)} />
          </Accordion>

          <Accordion title="PCIe, Overlay & Latency" count={["sys.pcie_aspm", "sys.pcie_mrrs_4096", "sys.net_bbr", "sys.nmi_watchdog", "sys.trim_bg_services", "sys.cpu_power_sensor_fix", "sys.split_lock_mitigate"].filter((k) => draft[k] !== stock[k]).length} defaultOpen={false}>
            <ToggleRow label="PCIe 4096 B DMA Reads (MRRS)" desc="Raises GPU (PCIe 4.0 x8) & NVMe MaxReadReq from 512 B → 4096 B (8× larger ReBAR/GTT reads)." checked={Boolean(draft["sys.pcie_mrrs_4096"])} onChange={(v) => setField("sys.pcie_mrrs_4096", v)} />
            <SelectRow label="PCIe Power (ASPM)" opts={OPTS.aspm} value={draft["sys.pcie_aspm"] ?? "default"} onSelect={(v) => setField("sys.pcie_aspm", v)} />
            <ToggleRow label="TCP BBR + Fair Queue" desc="Switches Linux TCP from cubic → BBR + fq for lower ping jitter & faster Steam downloads." checked={Boolean(draft["sys.net_bbr"])} onChange={(v) => setField("sys.net_bbr", v)} />
            <ToggleRow label="Disable NMI Watchdog" desc="Stops periodic debug interrupts across all 12 threads." checked={Number(draft["sys.nmi_watchdog"] ?? 1) === 0} onChange={(v) => setField("sys.nmi_watchdog", v ? 0 : 1)} />
            <ToggleRow label="Pause Debug & Print Services" desc="Stops gpu-trace, devkit, log-submitter & CUPS spooler." checked={Boolean(draft["sys.trim_bg_services"])} onChange={(v) => setField("sys.trim_bg_services", v)} />
            <ToggleRow label="Fix Overlay 0.0W CPU Sensor" desc="Grants mangoapp read access to RAPL energy_uj." checked={Boolean(draft["sys.cpu_power_sensor_fix"] ?? true)} onChange={(v) => setField("sys.cpu_power_sensor_fix", v)} />
            <ToggleRow label="Split-Lock Mitigation" desc="Keep OFF so unaligned game instructions aren't throttled." checked={Number(draft["sys.split_lock_mitigate"] ?? 0) === 1} onChange={(v) => setField("sys.split_lock_mitigate", v ? 1 : 0)} />
          </Accordion>

          <Accordion title="Bootloader [Reboot Req.]" count={(g.grub_od_enabled ? 1 : 0) + (b.grub_srso_off ? 1 : 0) + (b.grub_mitigations_off ? 1 : 0)} defaultOpen={false}>
            <ToggleRow label="GPU OverDrive Unlock" desc={`Unlocks UV/clock sliders via ppfeaturemask (${g.ppfeaturemask}).`} checked={g.grub_od_enabled} onChange={(en) => runAction(() => setBootFlagRpc("overdrive", en), false, "GRUB Updated", "Reboot once to apply.")} />
            {(b.hdmi_frl_active || b.grub_hdmi_frl) && (
              <PanelSectionRow>
                <ButtonItem layout="below" onClick={() => runAction(() => setBootFlagRpc("hdmi-frl", false), false, "Removed Legacy HDMI FRL Flag", "Reboot once to restore VRR & fix 5 FPS stalls.")}>
                  ⚠ Remove Legacy HDMI FRL Flag (Fixes 5 FPS Stalls)
                </ButtonItem>
              </PanelSectionRow>
            )}
            <ToggleRow label="Disable All CPU Mitigations" desc={`mitigations=off: disables STIBP/IBPB/SRSO/VMSCAPE (+2–6% free CPU perf/watt, dedicated gaming console; ${b.mitigations_off_active ? "Active" : "Stock"}).`} checked={Boolean(b.grub_mitigations_off)} onChange={(en) => runAction(() => setBootFlagRpc("mitigations", en), false, "GRUB Updated", "Reboot once to apply.")} />
            <ToggleRow label="Zen 4 SRSO Bypass Only" desc={`Bypasses Safe-RET overhead only (superseded if Mitigations OFF is enabled; ${b.srso_off_active ? "Active" : "Safe RET"}).`} checked={b.grub_srso_off} onChange={(en) => runAction(() => setBootFlagRpc("srso", en), false, "GRUB Updated", "Reboot once to apply.")} />
            {(g.reboot_required_for_od || b.reboot_required_for_hdmi_frl || b.reboot_required_for_srso || b.reboot_required_for_mitigations) && (
              <PanelSectionRow><ButtonItem layout="below" onClick={() => rebootRpc()}>Reboot Now</ButtonItem></PanelSectionRow>
            )}
          </Accordion>

          <PanelSection title="Factory Reset">
            <PanelSectionRow><ButtonItem layout="below" onClick={() => onResetAll(false)}>Reset All to Factory Stock</ButtonItem></PanelSectionRow>
            <PanelSectionRow><ButtonItem layout="below" onClick={() => onResetAll(true)}>Reset Everything + Scrub GRUB / EFI</ButtonItem></PanelSectionRow>
          </PanelSection>
        </>
      ) : tab === "proton" ? (
        <>
          <PanelSection title="1. GE-Proton Runtime">
            <PanelSectionRow>
              <div style={{ background: !hasGe || pr?.steam_restart_required_for_ge ? "rgba(251,191,36,.12)" : "rgba(16,185,129,.11)", border: `1px solid ${!hasGe || pr?.steam_restart_required_for_ge ? "rgba(251,191,36,.42)" : "rgba(52,211,153,.35)"}`, borderRadius: 6, padding: "7px 9px", fontSize: 10.8, lineHeight: 1.38, width: "100%", boxSizing: "border-box" }}>
                <div style={{ color: !hasGe || pr?.steam_restart_required_for_ge ? "#fbbf24" : "#6ee7b7", fontWeight: 700 }}>
                  {!hasGe ? "GE-Proton Not Installed" : pr?.steam_restart_required_for_ge ? `Restart Steam to Load ${(pr.ge_protons ?? [])[0]}` : `✓ Ready: ${(pr?.ge_protons ?? []).join(", ")}`}
                </div>
                <div style={{ opacity: 0.86, marginTop: 2 }}>
                  {!hasGe ? "Install below to unlock FSR 4, CAS sharpening, DLL upgrades & Native Wayland." : pr?.steam_restart_required_for_ge ? "Steam scans compatibilitytools.d at startup." : "Per game: Gear ⚙️ → Properties → Compatibility → select GE-Proton."}
                </div>
                {geBusy && (
                  <div style={{ marginTop: 6 }}>
                    <div style={{ fontSize: 10.5, color: "#93c5fd", marginBottom: 3 }}>{ge.detail} ({ge.pct}%)</div>
                    <div style={{ width: "100%", height: 5, background: "rgba(255,255,255,.14)", borderRadius: 3, overflow: "hidden" }}>
                      <div style={{ width: `${Math.max(4, ge.pct)}%`, height: "100%", background: "#34d399" }} />
                    </div>
                  </div>
                )}
                {ge.status === "error" && ge.detail && <div style={{ color: "#fca5a5", marginTop: 4 }}>{ge.detail}</div>}
              </div>
            </PanelSectionRow>
            <PanelSectionRow>
              <ButtonItem layout="below" disabled={geBusy} onClick={ async () => sync(await installGeProtonRpc(), false) }>
                {geBusy ? `Installing (${ge.pct}%)...` : hasGe ? "Check for GE-Proton Update" : "Install Latest GE-Proton (~500 MB)"}
              </ButtonItem>
            </PanelSectionRow>
            {hasGe && pr?.steam_restart_required_for_ge && (
              <PanelSectionRow><ButtonItem layout="below" onClick={() => restartSteamRpc()}>Restart Steam Client Now</ButtonItem></PanelSectionRow>
            )}
          </PanelSection>

          <Accordion title="2. Upscaling (Per-Game / Default)" count={upMods} defaultOpen>
            <PanelSectionRow>
              <div style={{ background: appId ? "rgba(16,185,129,.12)" : "rgba(255,255,255,.06)", border: `1px solid ${appId ? "rgba(52,211,153,.35)" : "rgba(255,255,255,.14)"}`, borderRadius: 6, padding: "6px 9px", fontSize: 10.8, width: "100%", boxSizing: "border-box" }}>
                <b style={{ color: appId ? "#6ee7b7" : "#e5e7eb" }}>{appId ? `Active Game: ${gameTitle}` : "Scope: Global Default"}</b>
                <div style={{ opacity: 0.82, marginTop: 2 }}>{appId ? (hasOverride ? "Saved specifically for this game." : "Using Global Default — toggle any option to override for this game.") : "Inherited by all games without a per-game override."}</div>
              </div>
            </PanelSectionRow>
            <SelectRow label="Force Render Resolution" desc="Live via Gamescope + saved for next launch" opts={OPTS.res} value={curUp.force_render_res ?? "native"} onSelect={(v) => setUpscaler("force_render_res", v)} />
            <SelectRow label="Spatial Upscaler (Gamescope)" desc="Live on-the-fly upscaler when sub-native" opts={OPTS.gsFilter} value={curUp.gamescope_upscaler ?? "default"} onSelect={(v) => setUpscaler("gamescope_upscaler", v)} />
            {["fsr", "nis", "sgsr"].includes(String(curUp.gamescope_upscaler)) && (
              <SliderRow label="↳ Spatial Sharpness" desc="Live · 0 = sharpest, 5 = default, 20 = softest." value={Number(curUp.gamescope_sharpness ?? 5)} min={0} max={20} step={1} reset={5} onChange={(v) => setUpscaler("gamescope_sharpness", v, 120)} />
            )}
            <SliderRow label="FidelityFX CAS Sharpen" desc={hasGe ? "Next launch · Vulkan CAS via vkBasalt (Home toggles)." : `🔒 ${geLockMsg}`} disabled={!hasGe} value={Number(curUp.cas_sharpen ?? 0)} min={0} max={100} step={10} suffix="%" reset={0} onChange={(v) => setUpscaler("cas_sharpen", v, 140)} />
            <ToggleRow label="FSR 4 AI Upgrade (RDNA3)" desc={hasGe ? "Upgrades DX12 FSR 3.1 games to AI FSR 4 INT8." : geLockMsg} disabled={!hasGe} checked={Boolean(curUp.fsr4_rdna3)} onChange={(v) => setUpscaler("fsr4_rdna3", v)} />
            {hasGe && Boolean(curUp.fsr4_rdna3) && <ToggleRow label="↳ FSR 4 Watermark" desc="Top-left confirmation HUD." checked={Boolean(curUp.fsr4_hud)} onChange={(v) => setUpscaler("fsr4_hud", v)} />}
            <ToggleRow label="Upgrade FSR 3.1 & XeSS DLLs" desc={hasGe ? "Swaps bundled upscaler DLLs to newest SDK." : geLockMsg} disabled={!hasGe} checked={Boolean(curUp.upscaler_dll_upgrade)} onChange={(v) => setUpscaler("upscaler_dll_upgrade", v)} />
            <ToggleRow label="Unlock DLSS / NVAPI (OptiScaler)" desc="Only for games with OptiScaler / FG mod files." checked={Boolean(curUp.dlss_nvapi)} onChange={(v) => setUpscaler("dlss_nvapi", v)} />
            {hasOverride && (
              <PanelSectionRow>
                <ButtonItem layout="below" onClick={async () => {
                  if (!appId) return;
                  setSteamResOverride(appId, String(globalUp.force_render_res || "native"));
                  setUpscalers((p) => { const c = { ...p }; delete c[appId]; return c; });
                  sync(await resetGameUpscalerRpc(appId), false);
                }}>
                  Reset Game to Global Default
                </ButtonItem>
              </PanelSectionRow>
            )}
          </Accordion>

          <Accordion title="3. Vulkan & 8 GB VRAM" count={vkMods} defaultOpen>
            <ToggleRow label="8 GB VRAM Spill Guard" desc="VKD3D_CONFIG=no_upload_hvv saves 0.5–1.2 GB VRAM in DX12." checked={Boolean(draft["proton.vkd3d_8gb_vram"])} onChange={(v) => setField("proton.vkd3d_8gb_vram", v)} />
            <ToggleRow label="RADV NIR Shader Cache" desc="Caches compiled RADV NIR shaders to cut compile stutters." checked={Boolean(draft["proton.radv_nircache"])} onChange={(v) => setField("proton.radv_nircache", v)} />
            <ToggleRow label="Async GPU DMA Queue" desc="Uses dedicated SDMA engines for background texture uploads." checked={Boolean(draft["proton.radv_transfer_queue"])} onChange={(v) => setField("proton.radv_transfer_queue", v)} />
            <SelectRow label="Mesa Shader Cache Size" opts={OPTS.cache} value={draft["proton.shader_cache_gb"] ?? "default"} onSelect={(v) => setField("proton.shader_cache_gb", v)} />
            <SelectRow label="AMD Vulkan Anti-Lag 2" opts={OPTS.antiLag} value={draft["proton.mesa_anti_lag"] ?? "auto"} disabled={!pr?.mesa_anti_lag_available} disabledReason="VkLayer_MESA_anti_lag missing." onSelect={(v) => setField("proton.mesa_anti_lag", v)} />
          </Accordion>

          <Accordion title="4. Sync, Wayland & Pacing" count={syncMods} defaultOpen={false}>
            <ToggleRow label="Kernel 7.2 NTSync" desc="Fast native /dev/ntsync synchronization." disabled={!pr?.ntsync_available} checked={Boolean(draft["proton.ntsync"])} onChange={(v) => setField("proton.ntsync", v)} />
            <ToggleRow label="Native Wine Wayland" desc={hasGe ? "Desktop Mode only (Gaming Mode uses Gamescope WSI)." : geLockMsg} disabled={!hasGe} checked={Boolean(draft["proton.wayland"])} onChange={(v) => setField("proton.wayland", v)} />
            {hasGe && Boolean(draft["proton.wayland"]) && <ToggleRow label="↳ Wayland HDR" desc="Enables PROTON_ENABLE_HDR=1." checked={Boolean(draft["proton.wayland_hdr"])} onChange={(v) => setField("proton.wayland_hdr", v)} />}
            <SelectRow label="Driver Frame Pacing" opts={OPTS.pace} value={draft["proton.dxvk_frame_pace"] ?? "off"} onSelect={(v) => setField("proton.dxvk_frame_pace", v)} />
          </Accordion>

          <PanelSection title="Reset Global Proton">
            <PanelSectionRow>
              <ButtonItem layout="below" onClick={() => {
                const next = { ...draft };
                for (const k of Object.keys(stock)) if (k.startsWith("proton.")) next[k] = stock[k];
                setDraft(next); pendingRef.current = next; commit(next, persist, true);
              }}>
                Reset Steps 3 & 4 to Stock
              </ButtonItem>
            </PanelSectionRow>
          </PanelSection>
        </>
      ) : (
        <>
          <PanelSection title="Live Runtime Status">
            <PanelSectionRow>
              <Focusable
                tabIndex={0}
                focusClassName="focused"
                className="optml-card"
                onActivate={() => {}}
                style={{ background: diag.game_pid ? "rgba(16,185,129,.12)" : "rgba(255,255,255,.05)", border: `1px solid ${diag.game_pid ? "rgba(52,211,153,.35)" : "rgba(255,255,255,.14)"}`, borderRadius: 6, padding: "8px 10px", fontSize: 10.8, lineHeight: 1.4, width: "100%", boxSizing: "border-box" }}
              >
                {diag.game_pid ? (
                  <>
                    <b style={{ color: "#6ee7b7" }}>● {gameTitle} ({diag.game_exe || `PID ${diag.game_pid}`})</b>
                    <div>Proton: {diag.proton_used || "Default"} {diag.is_ge_proton_used ? "(GE/Custom ✓)" : "(Stock)"} · {diag.graphics_api}</div>
                    {(diag.window_res || diag.display_res) && (
                      <div>
                        Real Res: <b>{diag.window_res || "?"}</b> → <b>{diag.display_res || "?"}</b>
                        {diag.gamescope_filter ? ` · ${diag.gamescope_filter}${diag.gamescope_sharpness !== null && diag.gamescope_sharpness !== undefined && ["FSR", "NIS", "SGSR"].includes(diag.gamescope_filter) ? ` (Sharp ${diag.gamescope_sharpness})` : ""}` : ""}
                      </div>
                    )}
                  </>
                ) : (
                  <div><b>○ No Game Running</b> — launch a game to verify active Proton & Upscaler hooks.</div>
                )}
              </Focusable>
            </PanelSectionRow>
            {diag.hw_telemetry && (diag.hw_telemetry.gpu_power_w !== undefined || diag.hw_telemetry.gpu_edge_c !== undefined) && (
              <PanelSectionRow>
                <Focusable
                  tabIndex={0}
                  focusClassName="focused"
                  className="optml-card"
                  onActivate={() => {}}
                  style={{ background: "rgba(255,255,255,.04)", border: "1px solid rgba(255,255,255,.12)", borderRadius: 6, padding: "6px 9px", fontSize: 10.5, lineHeight: 1.45, width: "100%", boxSizing: "border-box" }}
                >
                  <div style={{ fontWeight: 700, color: "#93c5fd", marginBottom: 2 }}>Silicon Snapshot (On-Demand · 0% Polling)</div>
                  <div>
                    GPU: <b>{diag.hw_telemetry.gpu_sclk_mhz ?? 0} MHz</b> · VRAM: <b>{diag.hw_telemetry.gpu_mclk_mhz ?? 0} MHz</b> · {diag.hw_telemetry.gpu_vddgfx_mv ?? 0} mV · <b>{diag.hw_telemetry.gpu_power_w ?? 0} W</b>
                  </div>
                  <div>
                    Temps: Edge <b>{diag.hw_telemetry.gpu_edge_c ?? "?"}°C</b> · Hotspot <b>{diag.hw_telemetry.gpu_hotspot_c ?? "?"}°C</b> · VRAM <b>{diag.hw_telemetry.gpu_mem_c ?? "?"}°C</b>{diag.hw_telemetry.cpu_temp_c !== undefined ? <> · CPU <b>{diag.hw_telemetry.cpu_temp_c}°C</b></> : null}
                  </div>
                </Focusable>
              </PanelSectionRow>
            )}
            <PanelSectionRow><ButtonItem layout="below" onClick={() => refresh(false)}>Refresh Status</ButtonItem></PanelSectionRow>
          </PanelSection>

          {(diag.recommendations?.length ?? 0) > 0 && (
            <PanelSection title={`Optimization Tips (${diag.recommendations!.length})`}>
              {diag.recommendations!.map((it, i) => <DiagCard key={i} item={it} />)}
            </PanelSection>
          )}

          {diag.game_items.length > 0 && (
            <PanelSection title="Active Game & Proton Hooks">
              {diag.game_items.map((it, i) => <DiagCard key={i} item={it} />)}
            </PanelSection>
          )}

          <PanelSection title="Hardware & Kernel State">
            {diag.hardware_items.map((it, i) => <DiagCard key={i} item={it} stockLabel="STOCK" />)}
          </PanelSection>
        </>
      )}
    </div>
  );
}

export default definePlugin(() => ({
  name: "OPTML Tuning",
  titleView: <div className={staticClasses.Title}>OPTML Tuning</div>,
  content: <OptmlPanel />,
  icon: <FaSlidersH />,
  onDismount() {},
}));

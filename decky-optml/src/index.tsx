import {
  ButtonItem,
  DialogButton,
  Field,
  Focusable,
  PanelSection,
  PanelSectionRow,
  SliderField,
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

interface SelectOption {
  data: string;
  label: string;
  hint: string;
}

interface FullState {
  config: ConfigMap;
  active_config: ConfigMap;
  stock: ConfigMap;
  is_temp_active: boolean;
  unclean_boots: number;
  last_safe_reason: string | null;
  gpu: {
    od_active: boolean;
    ppfeaturemask: string;
    grub_od_enabled: boolean;
    reboot_required_for_od: boolean;
    dpm_level: string;
    power_avg_w?: number;
    power_cap_w?: number;
    temp_edge_c?: number;
    temp_hotspot_c?: number;
    temp_vram_c?: number;
    sclk_mhz?: number;
    curr_sclk_mhz?: number;
    avg_sclk_mhz?: number;
    gfx_activity_pct?: number;
    gfxoff_sleep?: boolean;
    mclk_mhz?: number;
    vddgfx_mv?: number;
    od_sclk_min_mhz?: number;
    od_sclk_max_mhz?: number;
    od_mclk_max_mhz?: number;
    od_vddgfx_offset_mv?: number;
    active_profile?: string;
  };
  cpu: {
    stapm_limit?: number;
    stapm_val?: number;
    slow_limit?: number;
    slow_val?: number;
    fast_limit?: number;
    fast_val?: number;
    tdc_limit?: number;
    tdc_val?: number;
    edc_limit?: number;
    edc_val?: number;
    thm_limit?: number;
    thm_val?: number;
    epp: string;
    scx_state?: string;
    boost: boolean;
    zen4_cpus: number[];
    zen4c_cpus: number[];
  };
  system: {
    fan_rpm: number;
    fan_target_rpm: number;
    pcie_aspm?: string;
    nmi_watchdog?: number;
    thp: string;
    swappiness: number;
    split_lock_mitigate: number;
  };
}

interface BackendResponse {
  ok: boolean;
  error?: string;
  warnings?: string[];
  state?: FullState;
}

const getStateRpc = callable<[], BackendResponse>("get_state");
const applySettingsRpc = callable<[updates: ConfigMap, persist: boolean], BackendResponse>("apply_settings");
const applyPresetRpc = callable<[presetName: string, persist: boolean], BackendResponse>("apply_preset");
const resetStockRpc = callable<[], BackendResponse>("reset_stock");
const setOverdriveBootRpc = callable<[enable: boolean], BackendResponse>("set_overdrive_boot");
const rebootSystemRpc = callable<[], { ok: boolean; error?: string }>("reboot_system");

const PRESET_OPTIONS: SelectOption[] = [
  {
    data: "stock",
    label: "Factory Stock",
    hint: "Restores all GPU, CPU, fan, PCIe, SSD & kernel values to Valve defaults.",
  },
  {
    data: "balanced-uv",
    label: "Balanced UV (Recommended)",
    hint: "-25mV GPU UV, 1175MHz VRAM, scx_lavd Autopilot, Zen 4c pinning & SSD Wear Guard.",
  },
  {
    data: "max-perf",
    label: "Max Performance",
    hint: "-35mV GPU UV, 2525MHz GPU, 1200MHz VRAM, 30/43/53W CPU + scx_lavd Performance.",
  },
  {
    data: "quiet-eff",
    label: "Quiet Efficiency (Sweet-Spot)",
    hint: "~97% FPS at ~25W less power: -30mV GPU, 85W TGP, 22W CPU, Dynamic EPP, ASPM & RAM Logs.",
  },
  {
    data: "ultra-eco",
    label: "Ultra Eco (2D / Indie / Media)",
    hint: "Max energy & SSD saving: 60W GPU, 15W CPU no-boost, Core Compaction, Super-ASPM & RAM Logs.",
  },
];

const GPU_PROFILE_OPTIONS: SelectOption[] = [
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

const DPM_OPTIONS: SelectOption[] = [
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

const SCX_OPTIONS: SelectOption[] = [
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

const EPP_OPTIONS: SelectOption[] = [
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

const SMU_BIAS_OPTIONS: SelectOption[] = [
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

const ASPM_OPTIONS: SelectOption[] = [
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

const THP_OPTIONS: SelectOption[] = [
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

function findScrollParent(el: HTMLElement | null): HTMLElement | null {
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

function focusGamepadNode(el: HTMLElement | null) {
  if (!el) return;
  try {
    const trees = getGamepadNavigationTrees?.() ?? [];
    const visit = (node: any): any => {
      if (!node) return null;
      const dom: HTMLElement | undefined = node.m_element || node.Element;
      if (dom && dom === el) return node;
      const children: any[] = node.m_rgChildren || [];
      for (const ch of children) {
        const exact = visit(ch);
        if (exact) return exact;
      }
      if (dom && el.contains(dom)) return node;
      return null;
    };
    for (const t of trees) {
      const hit = visit(t?.Root || t?.m_Root);
      if (hit && typeof hit.BTakeFocus === "function") {
        hit.BTakeFocus(2);
        return;
      }
    }
  } catch {
    // Fallback to DOM focus below
  }
  el.focus({ preventScroll: true });
}

interface InlineSelectProps {
  label: string;
  description?: string;
  options: SelectOption[];
  value?: string;
  placeholder?: string;
  onSelect: (val: string) => void;
}

function InlineSelectField({
  label,
  description,
  options,
  value,
  placeholder,
  onSelect,
}: InlineSelectProps) {
  const [open, setOpen] = useState(false);
  const triggerRef = useRef<HTMLDivElement | null>(null);
  const activeBtnRef = useRef<HTMLDivElement | null>(null);

  const current = options.find((o) => o.data === value);
  const buttonText = current ? current.label : placeholder || "Select...";
  const mergedDesc = current
    ? description
      ? `${description} — ${current.hint}`
      : current.hint
    : description;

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

  useEffect(() => {
    if (open && activeBtnRef.current) {
      const target = activeBtnRef.current;
      requestAnimationFrame(() => {
        focusGamepadNode(target);
        target.scrollIntoView({ block: "nearest" });
      });
    }
  }, [open]);

  return (
    <div style={{ width: "100%" }}>
      <Field
        ref={triggerRef}
        label={label}
        description={mergedDesc}
        focusable={true}
        highlightOnFocus={true}
        childrenLayout="below"
        bottomSeparator={open ? "none" : "standard"}
        onActivate={() => {
          if (open) closeAndRestoreFocus();
          else setOpen(true);
        }}
        onClick={() => {
          if (open) closeAndRestoreFocus();
          else setOpen(true);
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            background: open ? "rgba(255,255,255,0.16)" : "rgba(255,255,255,0.09)",
            borderRadius: "4px",
            padding: "6px 10px",
            fontSize: "12px",
            fontWeight: 500,
          }}
        >
          <span>{buttonText}</span>
          <span style={{ opacity: 0.75, marginLeft: "8px" }}>{open ? "▲" : "▼"}</span>
        </div>
      </Field>

      {open && (
        <Focusable
          flow-children="column"
          onCancel={(e: CustomEvent) => {
            e.stopPropagation();
            e.preventDefault();
            closeAndRestoreFocus();
          }}
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "4px",
            padding: "4px 0 10px 8px",
            borderLeft: "2px solid rgba(110, 231, 183, 0.55)",
            marginBottom: "6px",
          }}
        >
          {options.map((opt, idx) => {
            const isSelected = opt.data === value || (!current && idx === 0);
            return (
              <DialogButton
                key={opt.data}
                ref={isSelected ? activeBtnRef : undefined}
                style={{
                  textAlign: "left",
                  padding: "7px 10px",
                  background: opt.data === value ? "rgba(110, 231, 183, 0.18)" : undefined,
                }}
                onClick={(e: MouseEvent) => {
                  e.stopPropagation();
                  onSelect(opt.data);
                  closeAndRestoreFocus();
                }}
              >
                <div style={{ fontSize: "12px", fontWeight: 600 }}>
                  {opt.data === value ? `● ${opt.label}` : opt.label}
                </div>
                <div
                  style={{
                    fontSize: "10.5px",
                    opacity: 0.8,
                    fontWeight: 400,
                    lineHeight: "1.3",
                    marginTop: "2px",
                    whiteSpace: "normal",
                  }}
                >
                  {opt.hint}
                </div>
              </DialogButton>
            );
          })}
        </Focusable>
      )}
    </div>
  );
}

interface AccordionProps {
  title: string;
  modifiedCount?: number;
  defaultOpen?: boolean;
  children: any;
}

function AccordionSection({ title, modifiedCount = 0, defaultOpen = true, children }: AccordionProps) {
  const [expanded, setExpanded] = useState(defaultOpen);
  const hdrRef = useRef<HTMLDivElement | null>(null);

  const toggle = () => {
    const hdr = hdrRef.current;
    const scroller = findScrollParent(hdr);
    const savedTop = scroller ? scroller.scrollTop : null;
    setExpanded((prev) => !prev);
    requestAnimationFrame(() => {
      if (scroller && savedTop !== null) scroller.scrollTop = savedTop;
      focusGamepadNode(hdr);
    });
  };

  return (
    <div style={{ marginTop: "6px" }}>
      <Field
        ref={hdrRef}
        focusable={true}
        highlightOnFocus={true}
        padding="compact"
        bottomSeparator={expanded ? "thick" : "standard"}
        onActivate={toggle}
        onClick={toggle}
        label={
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              width: "100%",
              fontWeight: 700,
              fontSize: "12px",
              letterSpacing: "0.03em",
              textTransform: "uppercase",
              color: "#e5e7eb",
            }}
          >
            <span>
              {title}
              {modifiedCount > 0 && (
                <span style={{ color: "#6ee7b7", marginLeft: "6px", fontWeight: 600 }}>
                  • {modifiedCount}
                </span>
              )}
            </span>
            <span style={{ opacity: 0.75, marginLeft: "8px" }}>{expanded ? "▾" : "▸"}</span>
          </div>
        }
      />
      {expanded && <PanelSection>{children}</PanelSection>}
    </div>
  );
}

function khzToZen4Mhz(khz: number): number {
  return khz >= 4850000 ? 4864 : Math.round(khz / 1000);
}
function zen4MhzToKhz(mhz: number): number {
  return mhz >= 4850 ? 4863535 : mhz * 1000;
}
function khzToZen4cMhz(khz: number): number {
  return khz >= 3570000 ? 3573 : Math.round(khz / 1000);
}
function zen4cMhzToKhz(mhz: number): number {
  return mhz >= 3570 ? 4863535 : mhz * 1000;
}

function OptmlPanel() {
  const [data, setData] = useState<FullState | null>(null);
  const [draft, setDraft] = useState<ConfigMap>({});
  const [persistMode, setPersistMode] = useState<boolean>(true);
  const [instantApply, setInstantApply] = useState<boolean>(true);
  const [liveMonitor, setLiveMonitor] = useState<boolean>(false);
  const [panelVisible, setPanelVisible] = useState<boolean>(true);
  const [applying, setApplying] = useState<boolean>(false);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const busyRef = useRef<boolean>(false);
  const debounceTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingDraftRef = useRef<ConfigMap>({});

  const syncFromResponse = (res: BackendResponse, overwriteDraft: boolean) => {
    if (!res.ok || !res.state) {
      if (res.error) {
        toaster.toast({ title: "OPTML Error", body: res.error });
      }
      return;
    }
    setData(res.state);
    if (overwriteDraft) {
      setDraft({ ...res.state.active_config });
      pendingDraftRef.current = { ...res.state.active_config };
    }
    if (res.warnings && res.warnings.length > 0) {
      toaster.toast({ title: "OPTML Warning", body: res.warnings[0] });
    }
  };

  const refreshSnapshot = async (overwriteDraft = false) => {
    if (busyRef.current) return;
    const res = await getStateRpc();
    syncFromResponse(res, overwriteDraft);
  };

  // Detect strictly when QAM panel is actually visible on screen (zero polling during gameplay!)
  useEffect(() => {
    let mounted = true;
    refreshSnapshot(true);

    const el = rootRef.current;
    let obs: IntersectionObserver | null = null;
    if (el && typeof IntersectionObserver !== "undefined") {
      obs = new IntersectionObserver(
        (entries) => {
          const vis = entries.some((e) => e.isIntersecting) && !document.hidden;
          if (mounted) {
            setPanelVisible(vis);
            if (vis) {
              // Take one fresh snapshot when user opens QAM tab
              refreshSnapshot(false);
            }
          }
        },
        { threshold: 0.05 }
      );
      obs.observe(el);
    }

    const onVisChange = () => {
      if (!mounted) return;
      const vis = !document.hidden;
      setPanelVisible(vis);
      if (vis) refreshSnapshot(false);
    };
    document.addEventListener("visibilitychange", onVisChange);

    return () => {
      mounted = false;
      obs?.disconnect();
      document.removeEventListener("visibilitychange", onVisChange);
      if (debounceTimer.current) clearTimeout(debounceTimer.current);
    };
  }, []);

  // Optional live monitor ONLY runs when explicitly toggled ON AND the QAM menu is actively visible!
  useEffect(() => {
    if (!liveMonitor || !panelVisible) return;
    let mounted = true;
    const iv = setInterval(async () => {
      if (!mounted || busyRef.current || document.hidden) return;
      const res = await getStateRpc();
      if (mounted && res.ok && res.state && !busyRef.current) {
        setData(res.state);
      }
    }, 2500);
    return () => {
      mounted = false;
      clearInterval(iv);
    };
  }, [liveMonitor, panelVisible]);

  if (!data) {
    return (
      <PanelSection title="OPTML Tuning">
        <PanelSectionRow>
          <div style={{ fontSize: "12px", opacity: 0.8 }}>Loading hardware snapshot...</div>
        </PanelSectionRow>
      </PanelSection>
    );
  }

  const activeCfg = data.active_config;
  const stockCfg = data.stock;
  const dirtyKeys = Object.keys(draft).filter((k) => draft[k] !== activeCfg[k]);
  const countModified = (prefix: string) =>
    Object.keys(draft).filter((k) => k.startsWith(prefix) && draft[k] !== stockCfg[k]).length;

  const commitDraft = async (nextDraft: ConfigMap, persist: boolean, showToast = true) => {
    if (busyRef.current) return;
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
    } finally {
      busyRef.current = false;
      setApplying(false);
    }
  };

  const updateField = (key: string, value: any) => {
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
      if (debounceTimer.current) clearTimeout(debounceTimer.current);
      debounceTimer.current = setTimeout(() => {
        commitDraft(pendingDraftRef.current, persistMode, false);
      }, 500);
    }
  };

  const onResetStock = async () => {
    if (busyRef.current) return;
    if (debounceTimer.current) clearTimeout(debounceTimer.current);
    busyRef.current = true;
    setApplying(true);
    try {
      const res = await resetStockRpc();
      syncFromResponse(res, true);
      if (res.ok) {
        toaster.toast({
          title: "OPTML Reset to Stock",
          body: "All GPU, CPU, fan, PCIe, SSD & kernel settings restored to factory defaults.",
        });
      }
    } finally {
      busyRef.current = false;
      setApplying(false);
    }
  };

  const onSelectPreset = async (presetName: string) => {
    if (busyRef.current) return;
    if (debounceTimer.current) clearTimeout(debounceTimer.current);
    busyRef.current = true;
    setApplying(true);
    try {
      const res = await applyPresetRpc(presetName, persistMode);
      syncFromResponse(res, true);
      if (res.ok) {
        toaster.toast({
          title: `Preset: ${presetName}`,
          body: persistMode ? "Applied & saved persistently." : "Applied temporarily until reboot.",
        });
      }
    } finally {
      busyRef.current = false;
      setApplying(false);
    }
  };

  const onToggleOverdriveBoot = async (enable: boolean) => {
    if (busyRef.current) return;
    busyRef.current = true;
    setApplying(true);
    try {
      const res = await setOverdriveBootRpc(enable);
      syncFromResponse(res, false);
      if (res.ok) {
        toaster.toast({
          title: "Bootloader Updated [Reboot Required]",
          body: enable
            ? "GPU OverDrive enabled in GRUB. Reboot to activate."
            : "GPU OverDrive removed from GRUB. Reboot to return to stock mask.",
        });
      }
    } finally {
      busyRef.current = false;
      setApplying(false);
    }
  };

  const g = data.gpu;
  const c = data.cpu;
  const s = data.system;

  const manualSysFan = draft["fan.system_rpm"] !== "auto" && draft["fan.system_rpm"] !== undefined;
  const stapmTimeSlider = draft["cpu.stapm_time_s"] === "auto" ? 0 : Number(draft["cpu.stapm_time_s"]);
  const slowTimeSlider = draft["cpu.slow_time_s"] === "auto" ? 0 : Number(draft["cpu.slow_time_s"]);

  const sclkLabel =
    (g.sclk_mhz ?? 0) > 0
      ? g.gfxoff_sleep
        ? `${g.sclk_mhz} MHz (Idle)`
        : `${g.sclk_mhz} MHz`
      : "GFXOFF";
  const fmt1 = (v: number | undefined, fallback = 0) => Number(v ?? fallback).toFixed(1);
  const fmt0 = (v: number | undefined, fallback = 0) => Math.round(Number(v ?? fallback));

  const sliderCss = `
    .optml-root .${gamepadDialogClasses.FieldLabelRow} {
      display: flex !important;
      align-items: baseline !important;
      justify-content: space-between !important;
      gap: 8px !important;
      width: 100% !important;
    }
    .optml-root .${gamepadDialogClasses.FieldLabel} {
      font-size: 13px !important;
      line-height: 1.25 !important;
      min-width: 0 !important;
      flex: 1 1 auto !important;
      overflow-wrap: break-word !important;
    }
    .optml-root .${gamepadDialogClasses.FieldLabelValue},
    .optml-root .${gamepadSliderClasses.DescriptionValue},
    .optml-root .${gamepadSliderClasses.EditableValue},
    .optml-root .${gamepadSliderClasses.FakeEditableValue} {
      flex: 0 0 auto !important;
      white-space: nowrap !important;
      font-size: 12.5px !important;
      font-weight: 600 !important;
      color: #6ee7b7 !important;
      margin-left: 6px !important;
    }
    .optml-root .${gamepadDialogClasses.FieldDescription} {
      font-size: 10.8px !important;
      line-height: 1.32 !important;
      margin-top: 3px !important;
    }
  `;

  return (
    <div ref={rootRef} className="optml-root">
      <style>{sliderCss}</style>

      <PanelSection title="Hardware Snapshot">
        <PanelSectionRow>
          <div
            style={{
              background: "rgba(255, 255, 255, 0.06)",
              borderRadius: "6px",
              padding: "8px 10px",
              fontSize: "11px",
              lineHeight: "1.45",
              width: "100%",
              boxSizing: "border-box",
            }}
          >
            <div>
              <strong>GPU:</strong> {sclkLabel} | VRAM {g.mclk_mhz ?? 0} MHz |{" "}
              {g.vddgfx_mv ?? 0} mV | {fmt1(g.power_avg_w)}/{fmt0(g.power_cap_w, 110)}W
            </div>
            <div>
              <strong>GPU Temps:</strong> Edge {fmt0(g.temp_edge_c)}°C | Hot {fmt0(g.temp_hotspot_c)}°C | VRAM{" "}
              {fmt0(g.temp_vram_c)}°C
            </div>
            <div>
              <strong>CPU Power:</strong> STAPM {fmt1(c.stapm_val)}/{fmt0(c.stapm_limit, 28)}W | Slow{" "}
              {fmt1(c.slow_val)}/{fmt0(c.slow_limit, 41)}W | Fast {fmt1(c.fast_val)}/{fmt0(c.fast_limit, 51)}W
            </div>
            <div>
              <strong>Sys:</strong> CPU {fmt1(c.thm_val)}°C | Fan {s.fan_rpm} RPM |{" "}
              {data.is_temp_active ? (
                <span style={{ color: "#ffcc4d" }}>Temp Test</span>
              ) : (
                <span style={{ color: "#6ee7b7" }}>Persistent</span>
              )}
              {applying ? " (Applying...)" : ""}
            </div>
            {data.last_safe_reason && (
              <div style={{ color: "#f87171", marginTop: "4px" }}>
                Safe-Mode Rollback: {data.last_safe_reason}
              </div>
            )}
          </div>
        </PanelSectionRow>

        <PanelSectionRow>
          <ButtonItem layout="below" onClick={() => refreshSnapshot(false)}>
            Refresh Telemetry Snapshot
          </ButtonItem>
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="Live Monitor (While Menu Open)"
            description="OFF = zero polling (0% game overhead). ON = updates every 2.5s strictly while this menu is open."
            checked={liveMonitor}
            onChange={(val) => setLiveMonitor(val)}
          />
        </PanelSectionRow>
      </PanelSection>

      <PanelSection title="Quick Actions & Mode">
        <PanelSectionRow>
          <ButtonItem
            layout="below"
            onClick={() => commitDraft(draft, persistMode, true)}
          >
            {dirtyKeys.length > 0
              ? `Apply ${dirtyKeys.length} Change(s) Now (${persistMode ? "Persistent" : "Temp"})`
              : data.is_temp_active && persistMode
              ? "Save Active Temp Settings Persistently"
              : "Apply / Re-Verify Settings"}
          </ButtonItem>
        </PanelSectionRow>

        <PanelSectionRow>
          <InlineSelectField
            label="Load Tuning Preset"
            description="1-click performance, quiet-efficiency, or eco profile"
            options={PRESET_OPTIONS}
            placeholder="Choose Preset..."
            onSelect={onSelectPreset}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="Persist Across Reboots"
            description="ON = saved across reboots (45s Crash-Guard). OFF = zero SSD writes, resets on reboot."
            checked={persistMode}
            onChange={(val) => setPersistMode(val)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="Instant Apply on Change"
            description="ON = sliders & boxes apply after 0.5s. OFF = stage changes until you click Apply."
            checked={instantApply}
            onChange={(val) => setInstantApply(val)}
          />
        </PanelSectionRow>
      </PanelSection>

      <AccordionSection title="GPU OverDrive & Efficiency" modifiedCount={countModified("gpu.")} defaultOpen={true}>
        {!g.od_active && (
          <PanelSectionRow>
            <div style={{ color: "#fbbf24", fontSize: "11px" }}>
              GPU OverDrive is inactive in kernel. Enable it in Bootloader below and reboot once.
            </div>
          </PanelSectionRow>
        )}

        <PanelSectionRow>
          <SliderField
            label="GPU Undervolt"
            description="Voltage curve offset (Stock: 0 mV). -25 to -40 mV gives higher boost OR ~15% lower watts."
            value={Number(draft["gpu.vddgfx_offset_mv"] ?? 0)}
            min={-100}
            max={0}
            step={5}
            valueSuffix=" mV"
            showValue={true}
            resetValue={0}
            disabled={!g.od_active}
            onChange={(v) => updateField("gpu.vddgfx_offset_mv", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="GPU Max Clock"
            description="OD Default: 2450 MHz. Up to 2550 MHz for OC, or cap at 2000–2150 MHz for high efficiency."
            value={Number(draft["gpu.sclk_max_mhz"] ?? 2450)}
            min={500}
            max={2550}
            step={25}
            valueSuffix=" MHz"
            showValue={true}
            resetValue={2450}
            disabled={!g.od_active}
            onChange={(v) => updateField("gpu.sclk_max_mhz", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="VRAM Clock"
            description="Samsung GDDR6 (Stock: 1125 MHz = 18 Gbps). 1175–1200 MHz adds ~7% bandwidth at near-zero watts."
            value={Number(draft["gpu.mclk_max_mhz"] ?? 1125)}
            min={456}
            max={1200}
            step={5}
            valueSuffix=" MHz"
            showValue={true}
            resetValue={1125}
            disabled={!g.od_active}
            onChange={(v) => updateField("gpu.mclk_max_mhz", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="GPU Power Cap"
            description="Stock/Max: 110 W. Lowering to 80–90 W with Undervolt saves 20–30 W heat at ~97% FPS."
            value={Number(draft["gpu.power_cap_w"] ?? 110)}
            min={55}
            max={110}
            step={5}
            valueSuffix=" W"
            showValue={true}
            resetValue={110}
            onChange={(v) => updateField("gpu.power_cap_w", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <InlineSelectField
            label="GPU Workload Profile"
            options={GPU_PROFILE_OPTIONS}
            value={draft["gpu.power_profile"] ?? "default"}
            onSelect={(val) => updateField("gpu.power_profile", val)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="GPU Min Clock"
            description="Minimum active 3D clock (Stock: 255 MHz; does not block idle GFXOFF sleep)."
            value={Number(draft["gpu.sclk_min_mhz"] ?? 255)}
            min={255}
            max={2550}
            step={25}
            valueSuffix=" MHz"
            showValue={true}
            resetValue={255}
            disabled={!g.od_active}
            onChange={(v) => updateField("gpu.sclk_min_mhz", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <InlineSelectField
            label="GPU DPM Override"
            options={DPM_OPTIONS}
            value={draft["gpu.dpm_level"] ?? "auto"}
            onSelect={(val) => updateField("gpu.dpm_level", val)}
          />
        </PanelSectionRow>
      </AccordionSection>

      <AccordionSection title="CPU, Scheduler & Hybrid" modifiedCount={countModified("cpu.")} defaultOpen={true}>
        <PanelSectionRow>
          <InlineSelectField
            label="Hybrid Scheduler (scx_lavd)"
            options={SCX_OPTIONS}
            value={draft["cpu.scx_scheduler"] ?? "off"}
            onSelect={(val) => updateField("cpu.scx_scheduler", val)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="Pin Background to Zen 4c"
            description="Confines Steam browser, audio & OS daemons to 4x Zen 4c cores so 2x 4.86 GHz Zen 4 stay free for games."
            checked={Boolean(draft["cpu.hybrid_pin_background"])}
            onChange={(v) => updateField("cpu.hybrid_pin_background", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <InlineSelectField
            label="CPU Energy Pref (EPP)"
            options={EPP_OPTIONS}
            value={draft["cpu.epp"] ?? "balance_performance"}
            onSelect={(val) => updateField("cpu.epp", val)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="CPU STAPM Limit"
            description="Sustained CPU power (Stock: 28 W | Max: 30 W | 18–22 W for cool quiet efficiency)."
            value={Number(draft["cpu.stapm_limit_w"] ?? 28)}
            min={10}
            max={30}
            step={1}
            valueSuffix=" W"
            showValue={true}
            resetValue={28}
            onChange={(v) => updateField("cpu.stapm_limit_w", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="CPU Slow PPT"
            description="Medium-term CPU boost budget (Stock: 41 W | Max: 43 W)."
            value={Number(draft["cpu.slow_limit_w"] ?? 41)}
            min={10}
            max={43}
            step={1}
            valueSuffix=" W"
            showValue={true}
            resetValue={41}
            onChange={(v) => updateField("cpu.slow_limit_w", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="CPU Fast PPT"
            description="Short peak burst CPU power (Stock: 51 W | Max: 53 W)."
            value={Number(draft["cpu.fast_limit_w"] ?? 51)}
            min={15}
            max={53}
            step={1}
            valueSuffix=" W"
            showValue={true}
            resetValue={51}
            onChange={(v) => updateField("cpu.fast_limit_w", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="STAPM Window"
            description="0s = Auto (275s). Higher (e.g. 600–1800s) holds 43 W Slow PPT boost much longer."
            value={stapmTimeSlider}
            min={0}
            max={3600}
            step={60}
            valueSuffix=" s"
            showValue={true}
            resetValue={0}
            onChange={(v) => updateField("cpu.stapm_time_s", v === 0 ? "auto" : String(Math.max(10, v)))}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="Slow PPT Window"
            description="0s = Auto (5s). Duration of short-to-medium CPU bursts."
            value={slowTimeSlider}
            min={0}
            max={300}
            step={5}
            valueSuffix=" s"
            showValue={true}
            resetValue={0}
            onChange={(v) => updateField("cpu.slow_time_s", v === 0 ? "auto" : String(v))}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="CPU Core Boost"
            description="ON = boosts up to 4.86 GHz. OFF = caps at ultra-efficient 3.20 GHz base clock."
            checked={Boolean(draft["cpu.boost"])}
            onChange={(v) => updateField("cpu.boost", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="Zen 4 Max Clock"
            description="2x Big Cores (Max: 4864 MHz). Capping at 4200–4400 MHz trims peak voltage spikes."
            value={khzToZen4Mhz(Number(draft["cpu.zen4_max_khz"] ?? 4863535))}
            min={1600}
            max={4864}
            step={50}
            valueSuffix=" MHz"
            showValue={true}
            resetValue={4864}
            onChange={(v) => updateField("cpu.zen4_max_khz", zen4MhzToKhz(v))}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="Zen 4c Max Clock"
            description="4x Dense Cores (HW Fmax: 3573 MHz)."
            value={khzToZen4cMhz(Number(draft["cpu.zen4c_max_khz"] ?? 4863535))}
            min={1600}
            max={3573}
            step={50}
            valueSuffix=" MHz"
            showValue={true}
            resetValue={3573}
            onChange={(v) => updateField("cpu.zen4c_max_khz", zen4cMhzToKhz(v))}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="CPU Temp Target"
            description="Tctl limit (Stock: 100 °C). Set 80–85 °C to smoothly limit heat & fan noise."
            value={Number(draft["cpu.thm_limit_c"] ?? 100)}
            min={65}
            max={100}
            step={1}
            valueSuffix=" °C"
            showValue={true}
            resetValue={100}
            onChange={(v) => updateField("cpu.thm_limit_c", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="VRM Current (TDC)"
            description="Sustained CPU VRM current ceiling (Stock: 54 A)."
            value={Number(draft["cpu.tdc_limit_a"] ?? 54)}
            min={20}
            max={75}
            step={1}
            valueSuffix=" A"
            showValue={true}
            resetValue={54}
            onChange={(v) => updateField("cpu.tdc_limit_a", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="VRM Peak (EDC)"
            description="Peak CPU VRM current (Stock: 105 A; 75–85 A trims transient spikes)."
            value={Number(draft["cpu.edc_limit_a"] ?? 105)}
            min={35}
            max={130}
            step={5}
            valueSuffix=" A"
            showValue={true}
            resetValue={105}
            onChange={(v) => updateField("cpu.edc_limit_a", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <InlineSelectField
            label="CPU SMU Bias"
            options={SMU_BIAS_OPTIONS}
            value={draft["cpu.smu_perf_mode"] ?? "auto"}
            onSelect={(val) => updateField("cpu.smu_perf_mode", val)}
          />
        </PanelSectionRow>
      </AccordionSection>

      <AccordionSection
        title="SSD Lifespan & Memory"
        modifiedCount={
          countModified("ssd.") +
          (draft["sys.swappiness"] !== stockCfg["sys.swappiness"] ? 1 : 0) +
          (draft["sys.thp"] !== stockCfg["sys.thp"] ? 1 : 0)
        }
        defaultOpen={true}
      >
        <PanelSectionRow>
          <ToggleField
            label="SSD Wear Guard (noatime + TRIM)"
            description="Stops SSD timestamp writes when reading game files & enables weekly NVMe fstrim (zero FPS loss)."
            checked={Boolean(draft["ssd.wear_guard"])}
            onChange={(v) => updateField("ssd.wear_guard", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="Keep System & Fan Logs in RAM"
            description="Redirects journald & fan logs (86,400+/day) into RAM (/run) instead of wearing out the NVMe SSD."
            checked={Boolean(draft["ssd.ram_logs"])}
            onChange={(v) => updateField("ssd.ram_logs", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="SSD Writeback"
            description="RAM write-cache flush interval (Stock: 5 s). 15–30 s merges small shader/save writes in RAM."
            value={Number(draft["ssd.writeback_s"] ?? 5)}
            min={5}
            max={60}
            step={5}
            valueSuffix=" s"
            showValue={true}
            resetValue={5}
            onChange={(v) => updateField("ssd.writeback_s", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <SliderField
            label="VM Swappiness"
            description="How early Linux compresses RAM into ZRAM (Stock: 60). 15–20 keeps game data in fast DDR5 RAM longer."
            value={Number(draft["sys.swappiness"] ?? 60)}
            min={0}
            max={200}
            step={5}
            showValue={true}
            resetValue={60}
            onChange={(v) => updateField("sys.swappiness", v)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <InlineSelectField
            label="Huge Pages (THP)"
            options={THP_OPTIONS}
            value={draft["sys.thp"] ?? "always"}
            onSelect={(val) => updateField("sys.thp", val)}
          />
        </PanelSectionRow>
      </AccordionSection>

      <AccordionSection
        title="Cooling, PCIe & Latency"
        modifiedCount={
          countModified("fan.") +
          (draft["sys.pcie_aspm"] !== stockCfg["sys.pcie_aspm"] ? 1 : 0) +
          (draft["sys.nmi_watchdog"] !== stockCfg["sys.nmi_watchdog"] ? 1 : 0) +
          (draft["sys.split_lock_mitigate"] !== stockCfg["sys.split_lock_mitigate"] ? 1 : 0)
        }
        defaultOpen={true}
      >
        <PanelSectionRow>
          <ToggleField
            label="Manual Fan Speed"
            description="OFF = automatic thermal curve (jupiter-fan-control). ON = fixed RPM override."
            checked={manualSysFan}
            onChange={(v) => updateField("fan.system_rpm", v ? "1000" : "auto")}
          />
        </PanelSectionRow>

        {manualSysFan && (
          <PanelSectionRow>
            <SliderField
              label="Fan Target RPM"
              description="Unified CPU+GPU cooling fan (500 = quietest, 1800 = max cooling)."
              value={Number(draft["fan.system_rpm"] ?? 1000)}
              min={500}
              max={1800}
              step={50}
              valueSuffix=" RPM"
              showValue={true}
              resetValue={1000}
              onChange={(v) => updateField("fan.system_rpm", String(v))}
            />
          </PanelSectionRow>
        )}

        <PanelSectionRow>
          <InlineSelectField
            label="PCIe Power (ASPM)"
            options={ASPM_OPTIONS}
            value={draft["sys.pcie_aspm"] ?? "default"}
            onSelect={(val) => updateField("sys.pcie_aspm", val)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="Disable NMI Watchdog"
            description="ON (Recommended) stops periodic debug interrupts on all 12 threads for deeper CPU sleep & lower latency."
            checked={Number(draft["sys.nmi_watchdog"] ?? 1) === 0}
            onChange={(v) => updateField("sys.nmi_watchdog", v ? 0 : 1)}
          />
        </PanelSectionRow>

        <PanelSectionRow>
          <ToggleField
            label="Split-Lock Mitigation"
            description="Keep OFF (0) so unaligned instructions in Windows/Proton games aren't throttled."
            checked={Number(draft["sys.split_lock_mitigate"] ?? 0) === 1}
            onChange={(v) => updateField("sys.split_lock_mitigate", v ? 1 : 0)}
          />
        </PanelSectionRow>
      </AccordionSection>

      <AccordionSection title="Bootloader [Reboot Req.]" defaultOpen={false}>
        <PanelSectionRow>
          <ToggleField
            label="GPU OverDrive Unlock [Reboot Req.]"
            description={`Unlocks GPU UV/clock sliders via amdgpu.ppfeaturemask=0xfff7ffff in GRUB (Active: ${g.ppfeaturemask}).`}
            checked={g.grub_od_enabled}
            onChange={onToggleOverdriveBoot}
          />
        </PanelSectionRow>

        {g.reboot_required_for_od && (
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={() => rebootSystemRpc()}>
              Reboot Now to Apply Bootloader Change
            </ButtonItem>
          </PanelSectionRow>
        )}
      </AccordionSection>

      <PanelSection title="Factory Reset">
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={onResetStock}>
            Reset All to Factory Stock
          </ButtonItem>
        </PanelSectionRow>
      </PanelSection>
    </div>
  );
}

export default definePlugin(() => {
  return {
    name: "OPTML Tuning",
    titleView: <div className={staticClasses.Title}>OPTML Tuning</div>,
    content: <OptmlPanel />,
    icon: <FaSlidersH />,
    onDismount() {},
  };
});

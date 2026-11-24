#!/usr/bin/env python3
"""
optml - Persistent, Fail-Safe Performance & Tuning CLI for Valve Steam Machine ("Fremont")
Covers:
  - GPU (Navi 33 1002:7481, SMU 13.0.7): OverDrive Undervolt (VDDGFX Offset), SCLK, Samsung GDDR6 MCLK,
    TGP Power Cap, Workload Profile, DPM Force Level, GPU Fan PWM
  - CPU (AMD Custom CPU 1772 / Phoenix2 Hybrid 2x Zen4 + 4x Zen4c, SMU 76.3.0):
    STAPM, PPT Fast, PPT Slow, TDC, EDC, TjMax (Tctl), SMU Perf Mode, amd_pstate EPP,
    Core Performance Boost, separate Zen4/Zen4c max clocks, Hybrid Background-to-Zen4c Pinning
  - System / Cooling: System Fan RPM (steamdeck_hwmon), Transparent Huge Pages, vm.swappiness,
    kernel.split_lock_mitigate, Bootloader GPU OverDrive unlock (amdgpu.ppfeaturemask)
"""

from __future__ import annotations

import glob
import json
import mmap
import os
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Auto-elevate via passwordless sudo when invoked directly as CLI by non-root (e.g. user 'deck')
if __name__ == "__main__" and os.geteuid() != 0:
    os.execvp("sudo", ["sudo", "-n", sys.executable, os.path.realpath(__file__), *sys.argv[1:]])

ETC_DIR = Path("/etc/optml")
STATE_DIR = ETC_DIR / "state"
CONFIG_PATH = ETC_DIR / "config.json"
PRESETS_PATH = ETC_DIR / "presets.json"
GAME_UPSCALERS_PATH = ETC_DIR / "game_upscalers.json"
DEFAULT_UPSCALER_KEY = "_default"
FAILED_CONFIG_PATH = ETC_DIR / "config.failed.json"
UNCLEAN_COUNT_PATH = STATE_DIR / "unclean_boots"
LAST_SAFE_REASON_PATH = STATE_DIR / "last_safe_mode_reason"
TRIMMED_SERVICES_STATE = Path("/run/optml-trimmed-services.json")
SAFE_MODE_TRIGGERS = [Path("/home/deck/OPTML_SAFE_MODE"), Path("/efi/OPTML_SAFE_MODE")]
TRIM_SERVICES = (
    "gpu-trace.service",
    "steamos-log-submitter.service",
    "steamos-devkit-service.service",
    "cups.service",
)

# Phoenix2 SMU Mailbox addresses (PCI 0000:00:00.0 SMN index 0xB8 / data 0xBC)
MP1_BOX = (0x03B10528, 0x03B10578, 0x03B10998)
PSMU_BOX = (0x03B10A20, 0x03B10A80, 0x03B10A88)

GPU_PROFILES = {
    "default": 0,
    "3d_fullscreen": 1,
    "power_saving": 2,
    "video": 3,
    "vr": 4,
    "compute": 5,
    "window_3d": 7,
}

BACKGROUND_PROCS = {
    "steamwebhelper",
    "PluginLoader",
    "pipewire",
    "pipewire-pulse",
    "wireplumber",
    "NetworkManager",
    "wpa_supplicant",
    "bluetoothd",
    "systemd-journald",
    "udisksd",
    "polkitd",
    "avahi-daemon",
    "sshd",
    "gpu-trace",
    "cupsd",
    "fwupd",
    "steamos-log-submitter",
    "dmemcg-booster",
}

# Schema: key -> (type, default, validator_info, description)
SCHEMA: dict[str, tuple[str, Any, Any, str]] = {
    # GPU OverDrive & Power
    "gpu.vddgfx_offset_mv": ("int", 0, (-100, 0), "GPU Curve/Voltage Offset in mV (-100..0, negative = undervolt)"),
    "gpu.sclk_min_mhz": ("int", 255, (255, 2550), "GPU minimum SCLK clock in MHz (255..2550)"),
    "gpu.sclk_max_mhz": ("int", 2450, (500, 2550), "GPU maximum SCLK boost in MHz (500..2550, OD default 2450)"),
    "gpu.mclk_max_mhz": ("int", 1125, (456, 1200), "GPU Samsung GDDR6 VRAM clock in MHz (456..1200; 1125=18Gbps, 1200=19.2Gbps)"),
    "gpu.power_cap_w": ("int", 110, (55, 110), "GPU TGP power limit in Watts (55..110)"),
    "gpu.power_profile": ("enum", "default", tuple(GPU_PROFILES.keys()), "GPU SMU workload profile"),
    "gpu.dpm_level": ("enum", "auto", ("auto", "high", "low"), "GPU DPM performance level"),
    # CPU SMU & P-State & Hybrid Topology
    "cpu.stapm_limit_w": ("int", 28, (10, 30), "CPU sustained power limit STAPM in W (10..30, stock 28, SMU max 30)"),
    "cpu.slow_limit_w": ("int", 41, (10, 43), "CPU PPT Slow / APU Slow limit in W (10..43, stock 41, SMU max 43)"),
    "cpu.fast_limit_w": ("int", 51, (15, 53), "CPU PPT Fast peak limit in W (15..53, stock 51, SMU max 53)"),
    "cpu.stapm_time_s": ("str_int_or_auto", "auto", (10, 3600), "STAPM time constant in s ('auto'=275s or 10..3600s for longer 43W boost)"),
    "cpu.slow_time_s": ("str_int_or_auto", "auto", (1, 300), "Slow PPT time constant in s ('auto'=5s or 1..300s)"),
    "cpu.tdc_limit_a": ("int", 54, (20, 75), "CPU VRM sustained current TDC VDD in A (stock 54)"),
    "cpu.edc_limit_a": ("int", 105, (35, 130), "CPU VRM peak current EDC VDD in A (stock 105)"),
    "cpu.thm_limit_c": ("int", 100, (65, 100), "CPU temperature limit Tctl/TjMax in C (65..100, stock 100)"),
    "cpu.smu_perf_mode": ("enum", "auto", ("auto", "max_performance", "power_saving"), "CPU SMU internal performance bias"),
    "cpu.epp": ("enum", "balance_performance", ("performance", "balance_performance", "dynamic", "balance_power", "power"), "amd_pstate Energy Performance Preference ('dynamic' = auto workload scaling)"),
    "cpu.scx_scheduler": ("enum", "off", ("off", "autopilot", "performance", "balanced", "powersave"), "Valve scx_lavd hybrid BPF scheduler (frametimes & core-compaction power saving)"),
    "cpu.boost": ("bool", True, None, "Enable CPU Core Performance Boost (true/false)"),
    "cpu.zen4_max_khz": ("int", 4863535, (421838, 4863535), "Max clock for 2x Zen 4 cores (CPU 0,4,6,10) in kHz"),
    "cpu.zen4c_max_khz": ("int", 4863535, (421838, 4863535), "Max clock cap for 4x Zen 4c cores (HW Fmax ~3573210 kHz) in kHz"),
    "cpu.hybrid_pin_background": ("bool", False, None, "Pin background daemons (SteamWebHelper/Audio/OS) to Zen 4c cores"),
    "cpu.irq_pin_zen4c": ("bool", False, None, "Offload hardware I/O interrupts (USB/Net/GPU/NVMe-Admin) to Zen 4c cores"),
    # System, Power Saving, SSD Lifespan & Unified Cooling Fan
    "fan.system_rpm": ("str_int_or_auto", "auto", (500, 1800), "Unified cooling fan ('auto'=jupiter-fan-control or manual 500..1800 RPM)"),
    "sys.pcie_aspm": ("enum", "default", ("default", "performance", "powersave", "powersupersave"), "PCIe Gen4 Active State Power Management link policy"),
    "sys.nmi_watchdog": ("int", 1, (0, 1), "Kernel PMU NMI watchdog (0 = lower latency & deeper CPU sleep, 1 = stock)"),
    "sys.thp": ("enum", "always", ("always", "madvise", "never"), "Transparent Huge Pages mode"),
    "sys.swappiness": ("int", 60, (0, 200), "Kernel vm.swappiness (0..200, stock 60; 15..20 keeps game data in RAM)"),
    "sys.mem_latency_tune": ("bool", False, None, "Memory & I/O anti-stutter (compaction_proactiveness=0, page_lock_unfairness=1, 256M/64M dirty limits)"),
    "sys.trim_bg_services": ("bool", False, None, "Pause non-essential debug/print daemons (gpu-trace, devkit, log-submitter, cups)"),
    "sys.cpu_power_sensor_fix": ("bool", True, None, "Fix SteamOS Performance Overlay 0.0W CPU bug by granting read-only RAPL energy_uj access to mangoapp"),
    "sys.split_lock_mitigate": ("int", 0, (0, 1), "Kernel split_lock_mitigate (0 = best gaming latency, 1 = enabled)"),
    "ssd.wear_guard": ("bool", False, None, "SSD lifespan guard: enables noatime on /home & /var + weekly NVMe fstrim.timer"),
    "ssd.ram_logs": ("bool", False, None, "Keep system & fan logs in RAM tmpfs (/run) instead of continuous /var/log SSD writes"),
    "ssd.writeback_s": ("int", 5, (5, 60), "RAM dirty writeback interval in s (5..60, stock 5; 15s coalesces small SSD writes)"),
    # Global Vulkan, RADV & Proton Engine Performance Options (non-upscaler)
    "proton.vkd3d_8gb_vram": ("bool", False, None, "8 GB VRAM ReBAR spill guard in DX12 (VKD3D_CONFIG=no_upload_hvv saves 0.5-1.2 GB VRAM)"),
    "proton.radv_nircache": ("bool", False, None, "Mesa RADV NIR shader cache (RADV_PERFTEST=nircache reduces shader compile stutters)"),
    "proton.radv_transfer_queue": ("bool", False, None, "Mesa RADV async SDMA DMA transfer queue (RADV_PERFTEST=transfer_queue)"),
    "proton.shader_cache_gb": ("enum", "default", ("default", "4g", "10g", "20g"), "Mesa on-disk shader cache limit (MESA_SHADER_CACHE_MAX_SIZE)"),
    "proton.mesa_anti_lag": ("enum", "auto", ("auto", "force_on", "force_off"), "AMD Vulkan Anti-Lag 2 layer policy (VK_LAYER_MESA_anti_lag)"),
    "proton.ntsync": ("bool", False, None, "Enable Linux 7.2 /dev/ntsync fast NT sync primitives (PROTON_USE_NTSYNC=1)"),
    "proton.wayland": ("bool", False, None, "Enable native Wine Wayland driver instead of Xwayland (PROTON_ENABLE_WAYLAND=1)"),
    "proton.wayland_hdr": ("bool", False, None, "Enable Proton Vulkan HDR under Native Wine Wayland (PROTON_ENABLE_HDR=1)"),
    "proton.dxvk_frame_pace": ("enum", "off", ("off", "low_latency", "30", "40", "60", "120"), "Driver-level DXVK/VKD3D latency sleep & internal FPS limiter"),
}

# Per-game upscaler settings stored in /etc/optml/game_upscalers.json (keyed by Steam AppID; never global)
GAME_UPSCALER_SCHEMA: dict[str, tuple[str, Any, Any, str]] = {
    "fsr4_rdna3": ("bool", False, None, "Upgrade DX12 FSR 3.1 to AI FSR 4 (INT8) on RDNA3 (PROTON_FSR4_UPGRADE=1 + wmma_rdna3_workaround)"),
    "fsr4_hud": ("bool", False, None, "Show FSR 4 on-screen status watermark (PROTON_FSR4_INDICATOR=1)"),
    "upscaler_dll_upgrade": ("bool", False, None, "Auto-upgrade bundled FSR 3.1 & Intel XeSS DLLs to latest SDK in GE-Proton"),
    "dlss_nvapi": ("bool", False, None, "Expose NVAPI & DLSS inputs for OptiScaler / FG mods in this game only"),
    "force_render_res": ("enum", "native", ("native", "2560x1440", "2560x1080", "1920x1080", "1600x900", "1280x720"), "Force sub-native render resolution via Steam/Gamescope so any game (e.g. Hades II) can be upscaled"),
    "gamescope_upscaler": ("enum", "default", ("default", "fsr", "nis", "sgsr", "nearest"), "Universal Gamescope hardware spatial upscaler filter (FSR 1 / NIS / SGSR) when rendering sub-native"),
    "gamescope_sharpness": ("int", 5, (0, 20), "Gamescope spatial upscaler sharpness (0=max sharpness .. 20=softest, default 5)"),
    "cas_sharpen": ("int", 0, (0, 100), "Universal AMD FidelityFX CAS Vulkan post-process sharpening % via vkBasalt (GE-Proton, works even at native res)"),
    "wine_fsr": ("enum", "off", ("off", "ultra_quality", "quality", "balanced", "performance"), "Legacy Wine spatial Fullscreen FSR 1 upscaling for Proton-CachyOS / older GE-Proton"),
    "wine_fsr_strength": ("int", 2, (0, 5), "Fullscreen FSR 1 sharpening strength (0=sharpest .. 5=softest, default 2)"),
}


def stock_config() -> dict[str, Any]:
    return {k: v[1] for k, v in SCHEMA.items()}


def normalize_config_dict(raw_cfg: dict[str, Any]) -> dict[str, Any]:
    cfg = stock_config()
    for k, val in raw_cfg.items():
        if k in SCHEMA:
            cfg[k] = parse_value(k, val)
    if cfg["gpu.sclk_min_mhz"] > cfg["gpu.sclk_max_mhz"]:
        cfg["gpu.sclk_min_mhz"] = cfg["gpu.sclk_max_mhz"]
    return cfg


def load_user_presets() -> list[dict[str, Any]]:
    if not PRESETS_PATH.exists():
        return []
    try:
        raw = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
        items = raw.get("presets", []) if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            return []
        out: list[dict[str, Any]] = []
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            pid = str(item.get("id") or f"preset_{idx + 1}").strip()
            pname = str(item.get("name") or f"Preset {idx + 1}").strip()[:48] or f"Preset {idx + 1}"
            pcfg_raw = item.get("config")
            if not isinstance(pcfg_raw, dict):
                continue
            out.append(
                {
                    "id": pid,
                    "name": pname,
                    "config": normalize_config_dict(pcfg_raw),
                    "updated_at": str(item.get("updated_at") or ""),
                }
            )
        return out
    except Exception as exc:
        print(f"[WARN] Could not parse {PRESETS_PATH} ({exc}).", file=sys.stderr)
        return []


def save_user_presets(presets: list[dict[str, Any]]) -> None:
    ensure_dirs()
    payload = json.dumps({"presets": presets}, indent=2, sort_keys=False) + "\n"
    tmp = PRESETS_PATH.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, PRESETS_PATH)


def next_default_preset_name(presets: list[dict[str, Any]], exclude_id: str | None = None) -> str:
    used = {
        str(p.get("name", "")).strip().lower()
        for p in presets
        if p.get("id") != exclude_id
    }
    n = 1
    while f"preset {n}" in used:
        n += 1
    return f"Preset {n}"


def find_user_preset(identifier: str, presets: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    plist = presets if presets is not None else load_user_presets()
    needle = identifier.strip()
    if not needle:
        return None
    for p in plist:
        if p["id"] == needle:
            return p
    for p in plist:
        if p["name"] == needle:
            return p
    nl = needle.lower()
    for p in plist:
        if p["name"].lower() == nl:
            return p
    return None


def save_user_preset(
    cfg: dict[str, Any],
    name: str | None = None,
    preset_id: str | None = None,
    overwrite_by_name: bool = False,
) -> dict[str, Any]:
    norm_cfg = normalize_config_dict(cfg)
    presets = load_user_presets()
    clean_name = (name or "").strip()[:48]
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    if preset_id:
        for p in presets:
            if p["id"] == preset_id:
                if clean_name:
                    p["name"] = clean_name
                p["config"] = norm_cfg
                p["updated_at"] = now_str
                save_user_presets(presets)
                return p
        raise ValueError(f"Preset '{preset_id}' nicht gefunden.")

    if overwrite_by_name and clean_name:
        existing = find_user_preset(clean_name, presets)
        if existing is not None:
            existing["name"] = clean_name
            existing["config"] = norm_cfg
            existing["updated_at"] = now_str
            save_user_presets(presets)
            return existing

    if not clean_name:
        clean_name = next_default_preset_name(presets)

    existing_ids = {p["id"] for p in presets}
    base_id = f"p_{int(time.time() * 1000)}"
    new_id = base_id
    suffix = 1
    while new_id in existing_ids:
        suffix += 1
        new_id = f"{base_id}_{suffix}"

    entry = {
        "id": new_id,
        "name": clean_name,
        "config": norm_cfg,
        "updated_at": now_str,
    }
    presets.append(entry)
    save_user_presets(presets)
    return entry


def rename_user_preset(identifier: str, new_name: str) -> dict[str, Any]:
    presets = load_user_presets()
    target = find_user_preset(identifier, presets)
    if target is None:
        raise ValueError(f"Preset '{identifier}' nicht gefunden.")
    clean = (new_name or "").strip()[:48]
    if not clean:
        clean = next_default_preset_name(presets, exclude_id=target["id"])
    target["name"] = clean
    target["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_user_presets(presets)
    return target


def delete_user_preset(identifier: str) -> dict[str, Any]:
    presets = load_user_presets()
    target = find_user_preset(identifier, presets)
    if target is None:
        raise ValueError(f"Preset '{identifier}' nicht gefunden.")
    presets = [p for p in presets if p["id"] != target["id"]]
    save_user_presets(presets)
    return target


def ensure_dirs() -> None:
    if not ETC_DIR.exists():
        ETC_DIR.mkdir(parents=True, exist_ok=True)
    if not STATE_DIR.exists():
        STATE_DIR.mkdir(parents=True, exist_ok=True)
    usr_local = Path("/usr/local/bin/optml")
    target = Path(os.path.realpath(__file__))
    try:
        if not usr_local.exists() or os.path.realpath(usr_local) != str(target):
            usr_local.unlink(missing_ok=True)
            usr_local.symlink_to(target)
    except OSError:
        pass


def load_config() -> dict[str, Any]:
    cfg = stock_config()
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for k, val in loaded.items():
                    if k in SCHEMA:
                        cfg[k] = parse_value(k, val)
        except Exception as exc:
            print(f"[WARN] Could not parse {CONFIG_PATH} ({exc}), falling back to stock.", file=sys.stderr)
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    ensure_dirs()
    data = json.dumps(cfg, indent=2, sort_keys=True) + "\n"
    if CONFIG_PATH.exists():
        try:
            if CONFIG_PATH.read_text(encoding="utf-8") == data:
                return
        except OSError:
            pass
    tmp = CONFIG_PATH.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, CONFIG_PATH)


def _parse_from_schema(
    key: str,
    raw: Any,
    schema_map: dict[str, tuple[str, Any, Any, str]],
) -> Any:
    if key not in schema_map:
        raise ValueError(f"Unbekannte Option '{key}'. Siehe 'optml options'.")
    kind, _, bounds, _ = schema_map[key]
    s = str(raw).strip()
    if kind == "int":
        val = int(s, 10)
        lo, hi = bounds
        if not (lo <= val <= hi):
            raise ValueError(f"Wert für '{key}' ({val}) außerhalb des erlaubten Bereichs [{lo}..{hi}].")
        return val
    if kind == "bool":
        sl = s.lower()
        if sl in ("1", "true", "yes", "on"):
            return True
        if sl in ("0", "false", "no", "off"):
            return False
        raise ValueError(f"Ungültiger Bool-Wert '{raw}' für '{key}' (erwartet: true/false).")
    if kind == "enum":
        sl = s.lower()
        if sl not in bounds:
            raise ValueError(f"Ungültiger Wert '{raw}' für '{key}'. Erlaubt: {', '.join(bounds)}")
        return sl
    if kind == "str_int_or_auto":
        sl = s.lower()
        if sl == "auto":
            return "auto"
        val = int(sl, 10)
        lo, hi = bounds
        if not (lo <= val <= hi):
            raise ValueError(f"Wert für '{key}' ({val}) außerhalb von 'auto' oder [{lo}..{hi}].")
        return str(val)
    raise ValueError(f"Interner Typfehler für {key}")


def parse_value(key: str, raw: Any) -> Any:
    return _parse_from_schema(key, raw, SCHEMA)


def gpu_dev_path() -> Path:
    pci = Path("/sys/bus/pci/devices/0000:03:00.0")
    if pci.exists():
        return pci
    for card in sorted(glob.glob("/sys/class/drm/card[0-9]/device")):
        p = Path(card)
        if _read_str(p / "vendor") == "0x1002":
            return p
    raise RuntimeError("AMD GPU Device-Pfad nicht gefunden.")


def gpu_hwmon_path() -> Path | None:
    g = glob.glob(str(gpu_dev_path() / "hwmon" / "hwmon*"))
    return Path(g[0]) if g else None


def sys_fan_hwmon_path() -> Path | None:
    for h in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        p = Path(h)
        if _read_str(p / "name") == "steamdeck_hwmon":
            return p
    return None


def read_k10temp_c() -> float | None:
    for h in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        p = Path(h)
        if _read_str(p / "name") == "k10temp":
            raw = _read_str(p / "temp1_input")
            if raw.isdigit():
                return round(int(raw) / 1000.0, 1)
    return None


def read_gpu_metrics_sclk(gdev: Path) -> tuple[int, int]:
    """Returns (avg_gfxclk_mhz, avg_gfx_activity_pct) from gpu_metrics v1.3."""
    try:
        raw = (gdev / "gpu_metrics").read_bytes()
        if len(raw) >= 60:
            avg_act = struct.unpack_from("<H", raw, 16)[0]
            avg_sclk = struct.unpack_from("<H", raw, 40)[0]
            if avg_sclk != 0xFFFF and avg_act != 0xFFFF:
                return int(avg_sclk), int(avg_act)
    except OSError:
        pass
    return 0, 0


def _read_str(p: Path, default: str = "") -> str:
    try:
        return p.read_text(encoding="utf-8").strip()
    except OSError:
        return default


def _write_str(p: Path, val: str) -> None:
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"{val}\n")


def smu_req(box: tuple[int, int, int], msg: int, arg0: int = 0) -> tuple[int, list[int]]:
    cmd_reg, rsp_reg, arg_reg = box
    with open("/sys/bus/pci/devices/0000:00:00.0/config", "r+b", buffering=0) as cfg:
        def r32(addr: int) -> int:
            cfg.seek(0xB8)
            cfg.write(struct.pack("<I", addr))
            cfg.seek(0xBC)
            return struct.unpack("<I", cfg.read(4))[0]

        def w32(addr: int, val: int) -> None:
            cfg.seek(0xB8)
            cfg.write(struct.pack("<I", addr))
            cfg.seek(0xBC)
            cfg.write(struct.pack("<I", val & 0xFFFFFFFF))

        cfg.seek(0xB8)
        orig = cfg.read(4)
        try:
            w32(rsp_reg, 0)
            for i in range(6):
                w32(arg_reg + i * 4, arg0 if i == 0 else 0)
            w32(cmd_reg, msg)
            rsp = 0
            for _ in range(2500):
                rsp = r32(rsp_reg)
                if rsp != 0:
                    break
                time.sleep(0.001)
            args = [r32(arg_reg + i * 4) for i in range(6)]
            return rsp, args
        finally:
            cfg.seek(0xB8)
            cfg.write(orig)


def read_cpu_pm_table() -> dict[str, float]:
    try:
        rsp_a, args_a = smu_req(PSMU_BOX, 0x66)
        taddr = (args_a[1] << 32) | args_a[0]
        rsp_t, _ = smu_req(PSMU_BOX, 0x65)
        if rsp_t == 0xFD:
            time.sleep(0.05)
            rsp_t, _ = smu_req(PSMU_BOX, 0x65)
        if rsp_a != 1 or rsp_t != 1 or not taddr:
            return {}
        fd = os.open("/dev/mem", os.O_RDONLY | os.O_SYNC)
        try:
            mm = mmap.mmap(fd, 0x2000, mmap.MAP_SHARED, mmap.PROT_READ, offset=taddr & ~0xFFF)
            try:
                v = struct.unpack_from("<20f", mm, taddr & 0xFFF)
                return {
                    "stapm_limit": v[0],
                    "stapm_val": v[1],
                    "fast_limit": v[2],
                    "fast_val": v[3],
                    "slow_limit": v[4],
                    "slow_val": v[5],
                    "apu_slow_limit": v[6],
                    "tdc_limit": v[8],
                    "tdc_val": v[9],
                    "edc_limit": v[12],
                    "edc_val": v[13],
                    "thm_limit": v[16],
                    "thm_val": v[17],
                }
            finally:
                mm.close()
        finally:
            os.close(fd)
    except Exception:
        return {}


def classify_hybrid_cpus() -> tuple[set[int], set[int], set[int]]:
    prefs: dict[int, int] = {}
    for cpudir in sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*")):
        p = Path(cpudir)
        name = p.name[3:]
        if not name.isdigit():
            continue
        cid = int(name)
        pr = _read_str(p / "cpufreq" / "amd_pstate_prefcore_ranking")
        prefs[cid] = int(pr) if pr.isdigit() else 196
    if not prefs:
        all_c = set(range(12))
        z4 = {0, 4, 6, 10}
        return all_c, z4, all_c - z4
    max_p = max(prefs.values())
    all_c = set(prefs.keys())
    z4 = {c for c, pr in prefs.items() if pr == max_p}
    z4c = {c for c, pr in prefs.items() if pr < max_p}
    if not z4c:
        z4 = {0, 4, 6, 10} & all_c
        z4c = all_c - z4
    return all_c, z4, z4c


OPTML_USER_SETTINGS_MARKER = "# OPTML_MANAGED_USER_SETTINGS = 1"


def _deck_user_info() -> tuple[int, int, Path]:
    import pwd

    for uname in ("deck", os.environ.get("SUDO_USER") or ""):
        if uname:
            try:
                pw = pwd.getpwnam(uname)
                return pw.pw_uid, pw.pw_gid, Path(pw.pw_dir)
            except KeyError:
                pass
    return 1000, 1000, Path("/home/deck")


def stock_game_upscaler_config() -> dict[str, Any]:
    return {k: v[1] for k, v in GAME_UPSCALER_SCHEMA.items()}


def parse_upscaler_value(key: str, raw: Any) -> Any:
    return _parse_from_schema(key, raw, GAME_UPSCALER_SCHEMA)


def normalize_game_upscaler_dict(raw_cfg: dict[str, Any]) -> dict[str, Any]:
    cfg = stock_game_upscaler_config()
    for k, val in raw_cfg.items():
        if k in GAME_UPSCALER_SCHEMA:
            cfg[k] = parse_upscaler_value(k, val)
    return cfg


def is_default_game_upscaler(cfg: dict[str, Any]) -> bool:
    defaults = stock_game_upscaler_config()
    for k, def_v in defaults.items():
        if k == "wine_fsr_strength" and cfg.get("wine_fsr", "off") == "off":
            continue
        if k == "gamescope_sharpness" and cfg.get("gamescope_upscaler", "default") in ("default", "nearest"):
            continue
        if k == "fsr4_hud" and not cfg.get("fsr4_rdna3"):
            continue
        if cfg.get(k, def_v) != def_v:
            return False
    return True


def load_game_upscalers() -> dict[str, dict[str, Any]]:
    if not GAME_UPSCALERS_PATH.exists():
        return {}
    try:
        raw = json.loads(GAME_UPSCALERS_PATH.read_text(encoding="utf-8"))
        games = raw.get("games", raw) if isinstance(raw, dict) else {}
        if not isinstance(games, dict):
            return {}
        out: dict[str, dict[str, Any]] = {}
        for app_id, entry in games.items():
            aid = str(app_id).strip()
            if not aid or not isinstance(entry, dict):
                continue
            settings_raw = entry.get("settings", entry)
            if not isinstance(settings_raw, dict):
                continue
            norm = normalize_game_upscaler_dict(settings_raw)
            if aid == DEFAULT_UPSCALER_KEY and is_default_game_upscaler(norm):
                continue
            out[aid] = {
                "name": str(entry.get("name") or "").strip()[:80],
                "settings": norm,
            }
        return out
    except Exception:
        return {}


def save_game_upscalers(games: dict[str, dict[str, Any]]) -> None:
    ensure_dirs()
    cleaned: dict[str, dict[str, Any]] = {}
    for aid, entry in games.items():
        key = str(aid).strip()
        if not key:
            continue
        norm = normalize_game_upscaler_dict(entry.get("settings", {}))
        if key == DEFAULT_UPSCALER_KEY and is_default_game_upscaler(norm):
            continue
        cleaned[key] = {
            "name": str(entry.get("name") or "").strip()[:80],
            "settings": norm,
        }
    payload = json.dumps({"games": cleaned}, indent=2, sort_keys=True) + "\n"
    tmp = GAME_UPSCALERS_PATH.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, 0o644)
    os.replace(tmp, GAME_UPSCALERS_PATH)


def apply_gamescope_upscaler_live(gs_cfg: dict[str, Any] | None = None) -> None:
    uid, _, _ = _deck_user_info()
    runtime_dir = Path(f"/run/user/{uid}")
    wl_sock = runtime_dir / "gamescope-0"
    if not wl_sock.exists():
        return
    if gs_cfg is None:
        running_id, _ = detect_running_app()
        saved = load_game_upscalers()
        entry = (
            saved.get(running_id)
            if (running_id and running_id != "0" and running_id in saved)
            else saved.get(DEFAULT_UPSCALER_KEY)
        )
        gs_cfg = (entry or {}).get("settings") or {}

    flt = str(gs_cfg.get("gamescope_upscaler") or "default")
    sharp = int(gs_cfg.get("gamescope_sharpness", 5))
    env = dict(os.environ)
    env["XDG_RUNTIME_DIR"] = str(runtime_dir)
    env["WAYLAND_DISPLAY"] = "gamescope-0"
    env["DISPLAY"] = ":0"

    def _run_gs(cmd_args: list[str]) -> None:
        full = ["sudo", "-n", "-u", "deck", "env", f"XDG_RUNTIME_DIR={runtime_dir}", "WAYLAND_DISPLAY=gamescope-0", "/usr/bin/gamescopectl", *cmd_args] if os.geteuid() == 0 else ["/usr/bin/gamescopectl", *cmd_args]
        subprocess.run(full, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if Path("/usr/bin/gamescopectl").is_file():
        target_filter = "linear" if flt == "default" else flt
        _run_gs(["scaling_filter", target_filter])
        if flt in ("fsr", "nis", "sgsr"):
            _run_gs(["scaling_sharpness", str(max(0, min(20, sharp)))])


def set_game_upscaler(app_id: str, updates: dict[str, Any], game_name: str = "") -> dict[str, Any]:
    aid = str(app_id).strip()
    if not aid or aid == "0":
        raise ValueError("Gültige AppID oder '_default' erforderlich.")
    games = load_game_upscalers()
    default_base = dict(games.get(DEFAULT_UPSCALER_KEY, {}).get("settings") or stock_game_upscaler_config())
    if aid in games:
        cur_entry = games[aid]
        merged = dict(cur_entry["settings"])
    else:
        cur_entry = {"name": "", "settings": default_base}
        merged = dict(default_base) if aid != DEFAULT_UPSCALER_KEY else stock_game_upscaler_config()
    for k, raw_v in updates.items():
        if k in GAME_UPSCALER_SCHEMA:
            merged[k] = parse_upscaler_value(k, raw_v)
    norm = normalize_game_upscaler_dict(merged)
    resolved_name = ("Global Default" if aid == DEFAULT_UPSCALER_KEY else (game_name or cur_entry.get("name") or "")).strip()[:80]
    if aid == DEFAULT_UPSCALER_KEY and is_default_game_upscaler(norm):
        games.pop(aid, None)
    else:
        games[aid] = {"name": resolved_name, "settings": norm}
    save_game_upscalers(games)
    apply_proton_settings(load_config())
    running_id, _ = detect_running_app()
    if aid == running_id or (aid == DEFAULT_UPSCALER_KEY and (not running_id or running_id not in games)):
        apply_gamescope_upscaler_live(norm)
    return norm


def reset_game_upscaler(app_id: str) -> None:
    aid = str(app_id).strip()
    games = load_game_upscalers()
    if aid in games:
        games.pop(aid, None)
        save_game_upscalers(games)
        apply_proton_settings(load_config())
        apply_gamescope_upscaler_live()


def discover_steam_roots() -> list[Path]:
    import re as _re

    _, _, home = _deck_user_info()
    steam_root = home / ".local" / "share" / "Steam"
    roots = [steam_root]
    vdf = steam_root / "steamapps" / "libraryfolders.vdf"
    if vdf.exists():
        try:
            for m in _re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                p = Path(m.group(1))
                if p.exists() and p not in roots:
                    roots.append(p)
        except OSError:
            pass
    return roots


def resolve_app_title(app_id: str) -> str:
    import re as _re

    for r in discover_steam_roots():
        acf = r / "steamapps" / f"appmanifest_{app_id}.acf"
        if acf.is_file():
            m = _re.search(r'"name"\s+"([^"]+)"', _read_str(acf))
            if m:
                return m.group(1).strip()
    return ""


def detect_running_app() -> tuple[str | None, str]:
    import re as _re

    for proc in glob.glob("/proc/[0-9]*"):
        p = Path(proc)
        if _read_str(p / "comm") == "reaper":
            try:
                raw_cmd = (p / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", errors="ignore")
                m = _re.search(r"AppId=(\d+)", raw_cmd)
                if m and m.group(1) != "0":
                    aid = m.group(1)
                    return aid, resolve_app_title(aid)
            except OSError:
                pass
    return None, ""


def discover_proton_dirs() -> list[Path]:
    _, _, home = _deck_user_info()
    steam_root = home / ".local" / "share" / "Steam"
    roots = discover_steam_roots()

    found: list[Path] = []
    seen: set[str] = set()
    candidates: list[Path] = []
    for r in roots:
        common = r / "steamapps" / "common"
        if common.is_dir():
            candidates.extend(sorted(common.glob("Proton*")))
    compat_d = steam_root / "compatibilitytools.d"
    if compat_d.is_dir():
        candidates.extend(sorted(compat_d.iterdir()))

    for c in candidates:
        if c.is_dir() and (c / "proton").is_file():
            rp = os.path.realpath(c)
            if rp not in seen:
                seen.add(rp)
                found.append(c)
    return found


def is_ge_registered_in_steam(ge_names: list[str]) -> bool:
    if not ge_names:
        return False
    _, _, home = _deck_user_info()
    compat_log = home / ".local" / "share" / "Steam" / "logs" / "compat_log.txt"
    if not compat_log.is_file():
        return True
    try:
        # Read tail of compat_log.txt and check after the latest Steam startup scan
        txt = compat_log.read_text(encoding="utf-8", errors="ignore")[-65536:]
        last_scan_idx = txt.rfind("Processing local tool list at")
        # Find the start of the latest startup block (LegacyRuntime is always scanned at Steam startup)
        legacy_idx = txt.rfind("LegacyRuntime/compatibilitytool.vdf")
        window = txt[max(0, min(idx for idx in (last_scan_idx, legacy_idx) if idx >= 0) - 512):] if (last_scan_idx >= 0 or legacy_idx >= 0) else txt
        return any(gn in window for gn in ge_names)
    except OSError:
        return True


def get_proton_runtime_info() -> dict[str, Any]:
    dirs = discover_proton_dirs()
    names = [d.name for d in dirs]
    ge_names = [
        n for n in names
        if any(tag in n.lower() for tag in ("ge-proton", "cachyos", "proton-em", "tkg"))
    ]
    running_app_id, running_app_name = detect_running_app()
    saved_upscalers = load_game_upscalers()
    steam_needs_restart = len(ge_names) > 0 and not is_ge_registered_in_steam(ge_names)
    return {
        "installed_protons": names,
        "ge_protons": ge_names,
        "has_ge_or_custom": len(ge_names) > 0,
        "steam_restart_required_for_ge": steam_needs_restart,
        "ntsync_available": Path("/dev/ntsync").exists(),
        "mesa_anti_lag_available": Path("/usr/share/vulkan/implicit_layer.d/VkLayer_MESA_anti_lag.json").exists(),
        "gamescopectl_available": Path("/usr/bin/gamescopectl").is_file(),
        "running_app_id": running_app_id,
        "running_app_name": running_app_name,
        "game_upscalers": {aid: entry["settings"] for aid, entry in saved_upscalers.items()},
        "game_upscaler_names": {aid: entry["name"] for aid, entry in saved_upscalers.items() if entry.get("name")},
        "upscaler_defaults": stock_game_upscaler_config(),
    }


def build_proton_env(cfg: dict[str, Any]) -> dict[str, str]:
    env: dict[str, str] = {}

    if cfg.get("proton.vkd3d_8gb_vram"):
        env["VKD3D_CONFIG"] = "no_upload_hvv"

    radv_flags: list[str] = []
    if cfg.get("proton.radv_nircache"):
        radv_flags.append("nircache")
    if cfg.get("proton.radv_transfer_queue"):
        radv_flags.append("transfer_queue")
    if radv_flags:
        env["RADV_PERFTEST"] = ",".join(radv_flags)

    scache = cfg.get("proton.shader_cache_gb", "default")
    if scache != "default":
        env["MESA_SHADER_CACHE_MAX_SIZE"] = scache.upper()

    anti_lag = cfg.get("proton.mesa_anti_lag", "auto")
    if anti_lag == "force_on":
        env["ENABLE_LAYER_MESA_ANTI_LAG"] = "1"
    elif anti_lag == "force_off":
        env["DISABLE_LAYER_MESA_ANTI_LAG"] = "1"

    if cfg.get("proton.ntsync"):
        env["PROTON_USE_NTSYNC"] = "1"

    if cfg.get("proton.wayland"):
        env["PROTON_ENABLE_WAYLAND"] = "1"
        if cfg.get("proton.wayland_hdr"):
            env["PROTON_ENABLE_HDR"] = "1"

    fpace = cfg.get("proton.dxvk_frame_pace", "off")
    if fpace != "off":
        env["DXVK_LATENCY_SLEEP"] = "1"
        if fpace in ("30", "40", "60", "120"):
            env["DXVK_FRAME_RATE"] = fpace
            env["VKD3D_FRAME_RATE"] = fpace

    return env


def apply_proton_settings(cfg: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    env = build_proton_env(cfg)
    saved_upscalers = load_game_upscalers()
    any_fsr4_game = any(
        bool(entry.get("settings", {}).get("fsr4_rdna3"))
        for entry in saved_upscalers.values()
    )
    uid, gid, home = _deck_user_info()
    pdirs = discover_proton_dirs()

    cached_ffx_dll: Path | None = None
    upscaler_cache = home / ".cache" / "protonfixes" / "upscalers"
    if upscaler_cache.is_dir():
        hits = sorted(upscaler_cache.rglob("amdxcffx64.dll"))
        if hits:
            cached_ffx_dll = hits[0]

    # Install lightweight Proton hook whenever global Proton tweaks OR per-game upscalers exist (or always keep ready so last-app & per-game upscalers apply seamlessly)
    keep_hook = True
    for pdir in pdirs:
        us_file = pdir / "user_settings.py"
        bak_file = pdir / "user_settings.optml-stock.py"
        pycache = pdir / "__pycache__"

        try:
            st = pdir.stat()
            owner_uid, owner_gid = st.st_uid, st.st_gid
        except OSError:
            owner_uid, owner_gid = uid, gid

        if us_file.exists():
            cur_txt = _read_str(us_file)
            if OPTML_USER_SETTINGS_MARKER not in cur_txt and not bak_file.exists():
                try:
                    shutil.copy2(us_file, bak_file)
                except OSError:
                    pass

        if keep_hook:
            lines = [
                OPTML_USER_SETTINGS_MARKER,
                "# Auto-generated by OPTML Tuning. Applies global Vulkan/Proton tweaks + per-game upscaler settings by SteamAppId.",
                "import importlib.util as _ilu",
                "import json as _json",
                "import os as _os",
                "import subprocess as _sp",
                "from pathlib import Path as _Path",
                "",
                "user_settings = {}",
                "_bak = _Path(__file__).with_name('user_settings.optml-stock.py')",
                "if _bak.is_file():",
                "    try:",
                "        _spec = _ilu.spec_from_file_location('_optml_stock_us', str(_bak))",
                "        if _spec and _spec.loader:",
                "            _mod = _ilu.module_from_spec(_spec)",
                "            _spec.loader.exec_module(_mod)",
                "            user_settings.update(getattr(_mod, 'user_settings', {}))",
                "    except Exception:",
                "        pass",
                "",
                f"_optml_global_env = {json.dumps(env, indent=4, sort_keys=True)}",
                "_eff_env = dict(_optml_global_env)",
                "",
                "_app_id = (_os.environ.get('SteamAppId') or _os.environ.get('SteamGameId') or '').strip()",
                "_gu_path = _Path('/etc/optml/game_upscalers.json')",
                "if _gu_path.is_file():",
                "    try:",
                "        _gu_all = _json.loads(_gu_path.read_text(encoding='utf-8')).get('games', {})",
                "        _entry = _gu_all.get(_app_id) if (_app_id and _app_id != '0' and _app_id in _gu_all) else _gu_all.get('_default')",
                "        _gs = (_entry or {}).get('settings') or {}",
                "        if _gs.get('fsr4_rdna3'):",
                "            _eff_env['PROTON_FSR4_UPGRADE'] = '1'",
                "            _eff_env['PROTON_FSR4_RDNA3_UPGRADE'] = '1'",
                "            _eff_env['DXIL_SPIRV_CONFIG'] = 'wmma_rdna3_workaround'",
                "            _eff_env['DISABLE_LAYER_MESA_ANTI_LAG'] = '1'",
                "            _eff_env.pop('ENABLE_LAYER_MESA_ANTI_LAG', None)",
                "            if _gs.get('fsr4_hud'):",
                "                _eff_env['PROTON_FSR4_INDICATOR'] = '1'",
                "                _eff_env['FSR4_WATERMARK'] = '1'",
                "        if _gs.get('upscaler_dll_upgrade'):",
                "            _eff_env['PROTON_FSR3_UPGRADE'] = '1'",
                "            _eff_env['PROTON_XESS_UPGRADE'] = '1'",
                "        if _gs.get('dlss_nvapi'):",
                "            _eff_env['PROTON_FORCE_NVAPI'] = '1'",
                "            _eff_env['DXVK_ENABLE_NVAPI'] = '1'",
                "            _eff_env['DXVK_NVAPI_ALLOW_OTHER_DRIVERS'] = '1'",
                "            _eff_env['PROTON_DLSS_UPGRADE'] = '1'",
                "        _cas = int(_gs.get('cas_sharpen') or 0)",
                "        if _cas > 0:",
                "            _cas_dir = _Path(_os.path.expanduser('~')) / '.cache' / 'optml-vkbasalt'",
                "            _cas_dir.mkdir(parents=True, exist_ok=True)",
                "            _cas_f = _cas_dir / f'vkBasalt_{_app_id or \"default\"}.conf'",
                "            _cas_val = max(0.05, min(1.0, round(_cas / 100.0, 2)))",
                "            _cas_f.write_text(f'effects = cas\\ncasSharpness = {_cas_val:.2f}\\ntoggleKey = Home\\nenableOnLaunch = True\\n', encoding='utf-8')",
                "            _eff_env['ENABLE_VKBASALT'] = '1'",
                "            _eff_env['VKBASALT_CONFIG_FILE'] = str(_cas_f)",
                "        _gs_flt = _gs.get('gamescope_upscaler', 'default')",
                "        if _Path('/usr/bin/gamescopectl').is_file() and _gs_flt != 'default':",
                "            _gs_env = dict(_os.environ)",
                "            _gs_env.setdefault('XDG_RUNTIME_DIR', f'/run/user/{_os.getuid()}')",
                "            _gs_env.setdefault('WAYLAND_DISPLAY', 'gamescope-0')",
                "            _sp.Popen(['/usr/bin/gamescopectl', 'scaling_filter', _gs_flt], env=_gs_env, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)",
                "            if _gs_flt in ('fsr', 'nis', 'sgsr'):",
                "                _sp.Popen(['/usr/bin/gamescopectl', 'scaling_sharpness', str(int(_gs.get('gamescope_sharpness', 5)))], env=_gs_env, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)",
                "        _wfsr = _gs.get('wine_fsr', 'off')",
                "        if _wfsr and _wfsr != 'off':",
                "            _mmap = {'ultra_quality': 'ultra', 'quality': 'quality', 'balanced': 'balanced', 'performance': 'performance'}",
                "            _eff_env['WINE_FULLSCREEN_FSR'] = '1'",
                "            _eff_env['WINE_FULLSCREEN_FSR_MODE'] = _mmap.get(_wfsr, 'quality')",
                "            _eff_env['WINE_FULLSCREEN_FSR_STRENGTH'] = str(_gs.get('wine_fsr_strength', 2))",
                "    except Exception:",
                "        pass",
                "",
                "# When Anti-Lag is forced, pair with DXVK/VKD3D latency sleep + frame-latency cap so non-VK_AMD_anti_lag games (e.g. Hades II) also get lower input lag",
                "if _eff_env.get('ENABLE_LAYER_MESA_ANTI_LAG') == '1':",
                "    _eff_env.setdefault('DXVK_LATENCY_SLEEP', '1')",
                "    _eff_env.setdefault('VKD3D_SWAPCHAIN_LATENCY_FRAMES', '1')",
                "",
                "user_settings.update(_eff_env)",
                "for _k, _v in _eff_env.items():",
                "    _os.environ.setdefault(_k, _v)",
                "",
            ]
            new_txt = "\n".join(lines)
            if not us_file.exists() or _read_str(us_file) != new_txt.strip():
                tmp = us_file.with_suffix(".py.tmp")
                try:
                    tmp.write_text(new_txt, encoding="utf-8")
                    os.chown(tmp, owner_uid, owner_gid)
                    os.chmod(tmp, 0o644)
                    os.replace(tmp, us_file)
                    if pycache.is_dir():
                        for pyc in pycache.glob("user_settings*.pyc"):
                            pyc.unlink(missing_ok=True)
                except OSError as exc:
                    warnings.append(f"Proton user_settings error in {pdir.name}: {exc}")

        contrib_dir = pdir / "contrib"
        contrib_dll = contrib_dir / "amdxcffx64.dll"
        contrib_marker = contrib_dir / ".optml-managed-ffx"
        if any_fsr4_game and cached_ffx_dll and not contrib_dll.exists():
            try:
                contrib_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cached_ffx_dll, contrib_dll)
                contrib_marker.write_text("1\n", encoding="utf-8")
                os.chown(contrib_dir, owner_uid, owner_gid)
                os.chown(contrib_dll, owner_uid, owner_gid)
                os.chown(contrib_marker, owner_uid, owner_gid)
            except OSError:
                pass
        elif not any_fsr4_game and contrib_marker.exists():
            contrib_dll.unlink(missing_ok=True)
            contrib_marker.unlink(missing_ok=True)

    envd_dir = home / ".config" / "environment.d"
    envd_file = envd_dir / "90-optml-proton.conf"
    vulkan_global_keys = (
        "RADV_PERFTEST",
        "MESA_SHADER_CACHE_MAX_SIZE",
        "ENABLE_LAYER_MESA_ANTI_LAG",
        "DISABLE_LAYER_MESA_ANTI_LAG",
    )
    global_pairs = [(k, env[k]) for k in vulkan_global_keys if k in env]
    try:
        if global_pairs:
            envd_dir.mkdir(parents=True, exist_ok=True)
            os.chown(home / ".config", uid, gid)
            os.chown(envd_dir, uid, gid)
            content = "\n".join(f'{k}="{v}"' for k, v in global_pairs) + "\n"
            envd_file.write_text(content, encoding="utf-8")
            os.chown(envd_file, uid, gid)
        else:
            envd_file.unlink(missing_ok=True)
    except OSError:
        pass

    return warnings


def _system_ssl_context():
    import ssl

    for ca_path in (
        "/etc/ssl/certs/ca-certificates.crt",
        "/etc/ca-certificates/extracted/tls-ca-bundle.pem",
        "/etc/pki/tls/certs/ca-bundle.crt",
    ):
        if Path(ca_path).is_file():
            return ssl.create_default_context(cafile=ca_path)
    return ssl.create_default_context()


def install_latest_ge_proton(progress_cb: Any = None) -> dict[str, Any]:
    import hashlib
    import tarfile
    import urllib.request

    def _report(status: str, pct: int, detail: str, tag: str = "") -> None:
        if callable(progress_cb):
            try:
                progress_cb(status, pct, detail, tag)
            except Exception:
                pass

    ssl_ctx = _system_ssl_context()
    uid, gid, home = _deck_user_info()
    compat_dir = home / ".local" / "share" / "Steam" / "compatibilitytools.d"
    compat_dir.mkdir(parents=True, exist_ok=True)
    os.chown(compat_dir, uid, gid)

    _report("checking", 2, "Checking latest GE-Proton release on GitHub...", "")
    api_url = "https://api.github.com/repos/GloriousEggroll/proton-ge-custom/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "OPTML-SteamMachine/1.0"})
    with urllib.request.urlopen(req, timeout=20, context=ssl_ctx) as resp:
        rel = json.loads(resp.read().decode("utf-8"))

    tag = str(rel.get("tag_name") or "").strip()
    if not tag:
        raise RuntimeError("Could not determine latest GE-Proton release tag from GitHub.")

    assets = rel.get("assets") or []
    tar_asset = None
    sha_asset = None
    for a in assets:
        name = str(a.get("name") or "")
        if name.endswith("-x86_64.tar.gz"):
            tar_asset = a
        elif name.endswith("-x86_64.sha512sum"):
            sha_asset = a
    if tar_asset is None:
        for a in assets:
            name = str(a.get("name") or "")
            if name.endswith(".tar.gz") and "aarch64" not in name and "arm64" not in name:
                tar_asset = a
            elif name.endswith(".sha512sum") and "aarch64" not in name and "arm64" not in name:
                sha_asset = a

    asset_stem = ""
    if tar_asset is not None:
        aname = str(tar_asset.get("name") or "")
        for suf in (".tar.gz", ".tar.xz", ".tar.zst"):
            if aname.endswith(suf):
                asset_stem = aname[: -len(suf)]
                break

    candidate_names = [n for n in dict.fromkeys([asset_stem, f"{tag}-x86_64", tag]) if n]
    existing_dir: Path | None = None
    for cname in candidate_names:
        cdir = compat_dir / cname
        if (
            cdir.is_dir()
            and (cdir / "proton").is_file()
            and (cdir / "compatibilitytool.vdf").is_file()
            and (cdir / "files" / "bin" / "wine").is_file()
        ):
            existing_dir = cdir
            break

    if existing_dir is not None:
        for root_p, dirs_p, files_p in os.walk(existing_dir):
            os.chown(root_p, uid, gid)
            for d in dirs_p:
                p = os.path.join(root_p, d)
                if not os.path.islink(p):
                    os.chown(p, uid, gid)
            for fn in files_p:
                p = os.path.join(root_p, fn)
                if not os.path.islink(p):
                    os.chown(p, uid, gid)
        apply_proton_settings(load_config())
        installed_name = existing_dir.name
        needs_restart = not is_ge_registered_in_steam([installed_name])
        msg = (
            f"Up to date & verified: {installed_name} is valid (no new release on GitHub). Restart Steam once so it appears in Compatibility!"
            if needs_restart
            else f"Up to date & verified: {installed_name} is already the latest release and valid."
        )
        _report("done", 100, msg, installed_name)
        return {"installed": installed_name, "already_present": True, "steam_restart_required": needs_restart}

    if tar_asset is None:
        raise RuntimeError(f"No x86_64 archive found for {tag}.")

    stage = home / ".cache" / "optml-ge-stage"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True, exist_ok=True)
    os.chown(home / ".cache", uid, gid)
    os.chown(stage, uid, gid)
    tar_path = stage / str(tar_asset["name"])
    try:
        total_bytes = int(tar_asset.get("size") or 0)
        dl_req = urllib.request.Request(
            str(tar_asset["browser_download_url"]),
            headers={"User-Agent": "OPTML-SteamMachine/1.0"},
        )
        h = hashlib.sha512()
        downloaded = 0
        last_pct = -1
        _report("downloading", 5, f"Downloading {tag}...", tag)
        with urllib.request.urlopen(dl_req, timeout=300, context=ssl_ctx) as dl, open(tar_path, "wb") as out:
            if not total_bytes:
                total_bytes = int(dl.headers.get("Content-Length") or 0)
            while True:
                chunk = dl.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                h.update(chunk)
                downloaded += len(chunk)
                if total_bytes > 0:
                    pct = min(85, max(5, int(downloaded * 80 / total_bytes) + 5))
                    if pct != last_pct:
                        last_pct = pct
                        mb_done = downloaded // (1024 * 1024)
                        mb_tot = total_bytes // (1024 * 1024)
                        _report("downloading", pct, f"Downloading {tag} ({mb_done}/{mb_tot} MB)...", tag)

        if sha_asset is not None:
            _report("verifying", 87, f"Verifying SHA-512 checksum for {tag}...", tag)
            sha_req = urllib.request.Request(
                str(sha_asset["browser_download_url"]),
                headers={"User-Agent": "OPTML-SteamMachine/1.0"},
            )
            with urllib.request.urlopen(sha_req, timeout=20, context=ssl_ctx) as sr:
                expected = sr.read().decode("utf-8", errors="ignore").strip().split()[0].lower()
            if expected and h.hexdigest().lower() != expected:
                raise RuntimeError(f"SHA-512 checksum mismatch for {tar_asset['name']}!")

        _report("extracting", 92, f"Extracting {tag} into Steam compatibilitytools.d...", tag)
        with tarfile.open(tar_path, "r:gz") as tf:
            for member in tf.getmembers():
                mpath = (compat_dir / member.name).resolve()
                if not str(mpath).startswith(str(compat_dir.resolve())):
                    raise RuntimeError(f"Unsafe archive path in GE-Proton tarball: {member.name}")
            tf.extractall(path=compat_dir)

        extracted: Path | None = None
        for cname in candidate_names:
            cdir = compat_dir / cname
            if cdir.exists():
                extracted = cdir
                break
        if extracted is not None and extracted.exists():
            for root_p, dirs_p, files_p in os.walk(extracted):
                os.chown(root_p, uid, gid)
                for d in dirs_p:
                    p = os.path.join(root_p, d)
                    if not os.path.islink(p):
                        os.chown(p, uid, gid)
                for fn in files_p:
                    p = os.path.join(root_p, fn)
                    if not os.path.islink(p):
                        os.chown(p, uid, gid)

        installed_name = extracted.name if extracted is not None else (asset_stem or tag)
        apply_proton_settings(load_config())
        _report("done", 100, f"{installed_name} installed & verified! Click 'Restart Steam Client' below once so Steam lists it in Compatibility.", installed_name)
        return {"installed": installed_name, "already_present": False, "steam_restart_required": True}
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def apply_hybrid_pinning(enable: bool, all_cpus: set[int], zen4c_cpus: set[int]) -> int:
    target_mask = zen4c_cpus if enable else all_cpus
    touched = 0
    for proc in glob.glob("/proc/[0-9]*"):
        p = Path(proc)
        comm = _read_str(p / "comm")
        if comm in BACKGROUND_PROCS:
            for tdir in glob.glob(f"{proc}/task/[0-9]*"):
                tid = int(Path(tdir).name)
                try:
                    os.sched_setaffinity(tid, target_mask)
                    touched += 1
                except OSError:
                    pass
    return touched


def apply_irq_pinning(enable: bool, all_cpus: set[int], zen4c_cpus: set[int]) -> int:
    target_cpus = zen4c_cpus if enable and zen4c_cpus else all_cpus
    target_list = ",".join(str(c) for c in sorted(target_cpus))
    io_prefixes = ("xhci_hcd", "amdgpu", "nvme0q0", "enp", "eth", "wlan", "mt79", "rtw", "ath", "iwl")
    touched = 0
    intr_txt = _read_str(Path("/proc/interrupts"))
    for line in intr_txt.splitlines():
        parts = line.strip().split()
        if len(parts) < 2 or not parts[0].endswith(":"):
            continue
        irq_num = parts[0][:-1]
        if not irq_num.isdigit():
            continue
        dev_label = parts[-1]
        if any(dev_label.startswith(pfx) for pfx in io_prefixes):
            aff_p = Path(f"/proc/irq/{irq_num}/smp_affinity_list")
            if aff_p.exists():
                try:
                    _write_str(aff_p, target_list)
                    touched += 1
                except OSError:
                    pass
    return touched


def apply_config(cfg: dict[str, Any], force_od_reset: bool = False) -> list[str]:
    warnings: list[str] = []
    if cfg["gpu.sclk_min_mhz"] > cfg["gpu.sclk_max_mhz"]:
        raise ValueError("gpu.sclk_min_mhz darf nicht größer als gpu.sclk_max_mhz sein.")

    # 1. GPU settings
    gdev = gpu_dev_path()
    ghw = gpu_hwmon_path()

    # DPM level first (set 'auto' after OD or before)
    od_file = gdev / "pp_od_clk_voltage"
    is_stock_od = (
        cfg["gpu.vddgfx_offset_mv"] == 0
        and cfg["gpu.sclk_min_mhz"] == 255
        and cfg["gpu.sclk_max_mhz"] == 2450
        and cfg["gpu.mclk_max_mhz"] == 1125
    )
    if od_file.exists():
        try:
            if force_od_reset or is_stock_od:
                _write_str(od_file, "r")
                _write_str(od_file, "c")
            if not is_stock_od:
                _write_str(od_file, "r")
                _write_str(od_file, f"s 0 {cfg['gpu.sclk_min_mhz']}")
                _write_str(od_file, f"s 1 {cfg['gpu.sclk_max_mhz']}")
                _write_str(od_file, f"m 1 {cfg['gpu.mclk_max_mhz']}")
                _write_str(od_file, f"vo {cfg['gpu.vddgfx_offset_mv']}")
                _write_str(od_file, "c")
        except OSError as exc:
            warnings.append(f"GPU OverDrive konnte nicht gesetzt werden: {exc}")
    elif not is_stock_od:
        warnings.append("pp_od_clk_voltage fehlt (Bootparameter 'optml overdrive-boot enable' + Reboot nötig).")

    if ghw and (ghw / "power1_cap").exists():
        try:
            _write_str(ghw / "power1_cap", str(cfg["gpu.power_cap_w"] * 1_000_000))
        except OSError as exc:
            warnings.append(f"GPU Power-Cap Fehler: {exc}")

    prof_file = gdev / "pp_power_profile_mode"
    if prof_file.exists():
        try:
            _write_str(prof_file, str(GPU_PROFILES[cfg["gpu.power_profile"]]))
        except OSError as exc:
            warnings.append(f"GPU Power-Profile Fehler: {exc}")

    dpm_file = gdev / "power_dpm_force_performance_level"
    if dpm_file.exists():
        try:
            _write_str(dpm_file, cfg["gpu.dpm_level"])
        except OSError as exc:
            warnings.append(f"GPU DPM-Level error: {exc}")

    # 2. CPU SMU Limits (MP1)
    stapm_t = 275 if cfg["cpu.stapm_time_s"] == "auto" else int(cfg["cpu.stapm_time_s"])
    slow_t = 5 if cfg["cpu.slow_time_s"] == "auto" else int(cfg["cpu.slow_time_s"])
    smu_cmds = [
        ("STAPM", MP1_BOX, 0x14, cfg["cpu.stapm_limit_w"] * 1000),
        ("PPT_FAST", MP1_BOX, 0x15, cfg["cpu.fast_limit_w"] * 1000),
        ("PPT_SLOW", MP1_BOX, 0x16, cfg["cpu.slow_limit_w"] * 1000),
        ("APU_SLOW", MP1_BOX, 0x23, cfg["cpu.slow_limit_w"] * 1000),
        ("STAPM_TIME", MP1_BOX, 0x18, stapm_t),
        ("SLOW_TIME", MP1_BOX, 0x17, slow_t),
        ("TDC_VDD", MP1_BOX, 0x1A, cfg["cpu.tdc_limit_a"] * 1000),
        ("EDC_VDD", MP1_BOX, 0x1C, cfg["cpu.edc_limit_a"] * 1000),
        ("THM_TCTL", MP1_BOX, 0x19, cfg["cpu.thm_limit_c"]),
    ]
    if cfg["cpu.smu_perf_mode"] == "max_performance":
        smu_cmds.append(("SMU_MAX_PERF", MP1_BOX, 0x11, 0))
    elif cfg["cpu.smu_perf_mode"] == "power_saving":
        smu_cmds.append(("SMU_PWR_SAVE", MP1_BOX, 0x12, 0))

    for label, box, cmd, val in smu_cmds:
        rsp, _ = smu_req(box, cmd, val)
        if rsp != 1:
            warnings.append(f"CPU SMU {label} antwortete mit Code 0x{rsp:02x}")

    # 3. CPU Boost, Dynamic/Manual EPP, scx_lavd Scheduler, Hybrid Frequency Caps & Background Pinning
    boost_file = Path("/sys/devices/system/cpu/cpufreq/boost")
    if boost_file.exists():
        try:
            _write_str(boost_file, "1" if cfg["cpu.boost"] else "0")
        except OSError as exc:
            warnings.append(f"CPU Boost error: {exc}")

    dyn_epp_file = Path("/sys/devices/system/cpu/amd_pstate/dynamic_epp")
    if cfg["cpu.epp"] == "dynamic":
        if dyn_epp_file.exists() and _read_str(dyn_epp_file) != "enabled":
            try:
                _write_str(dyn_epp_file, "enabled")
            except OSError as exc:
                warnings.append(f"Dynamic EPP error: {exc}")
    else:
        if dyn_epp_file.exists() and _read_str(dyn_epp_file) != "disabled":
            try:
                _write_str(dyn_epp_file, "disabled")
            except OSError:
                pass

    all_cpus, zen4_cpus, zen4c_cpus = classify_hybrid_cpus()
    for cid in sorted(all_cpus):
        cpufreq = Path(f"/sys/devices/system/cpu/cpu{cid}/cpufreq")
        epp_p = cpufreq / "energy_performance_preference"
        max_p = cpufreq / "scaling_max_freq"
        if cfg["cpu.epp"] != "dynamic" and epp_p.exists():
            try:
                _write_str(epp_p, cfg["cpu.epp"])
            except OSError:
                pass
        if max_p.exists():
            target_khz = cfg["cpu.zen4_max_khz"] if cid in zen4_cpus else cfg["cpu.zen4c_max_khz"]
            try:
                _write_str(max_p, str(target_khz))
            except OSError:
                pass

    apply_hybrid_pinning(cfg["cpu.hybrid_pin_background"], all_cpus, zen4c_cpus)
    apply_irq_pinning(cfg["cpu.irq_pin_zen4c"], all_cpus, zen4c_cpus)

    # Manage scx_lavd BPF scheduler via scx.service drop-in (non-blocking start)
    scx_mode = cfg["cpu.scx_scheduler"]
    scx_dropin_dir = Path("/etc/systemd/system/scx.service.d")
    scx_dropin = scx_dropin_dir / "optml.conf"
    if Path("/usr/bin/scx_lavd").exists():
        if scx_mode == "off":
            if scx_dropin.exists() or _read_str(Path("/sys/kernel/sched_ext/state")) == "enabled":
                subprocess.run(["systemctl", "stop", "scx.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                scx_dropin.unlink(missing_ok=True)
                subprocess.run(["systemctl", "daemon-reload"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            desired_dropin = (
                "[Unit]\nStartLimitIntervalSec=0\n\n"
                f'[Service]\nEnvironment="SCX_FLAGS_OVERRIDE=--{scx_mode}"\n'
            )
            cur_dropin = _read_str(scx_dropin) + "\n" if scx_dropin.exists() else ""
            scx_active = subprocess.run(
                ["systemctl", "is-active", "--quiet", "scx.service"]
            ).returncode == 0
            if cur_dropin != desired_dropin or not scx_active:
                scx_dropin_dir.mkdir(parents=True, exist_ok=True)
                scx_dropin.write_text(desired_dropin, encoding="utf-8")
                subprocess.run(["systemctl", "daemon-reload"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["systemctl", "reset-failed", "scx.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["systemctl", "restart", "--no-block", "scx.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 4. Unified Cooling Fan (smart handoff with jupiter-fan-control.service) & PCIe/Kernel Tunables
    sfan = sys_fan_hwmon_path()
    if sfan and (sfan / "fan1_target").exists():
        try:
            jfc_active = subprocess.run(
                ["systemctl", "is-active", "--quiet", "jupiter-fan-control.service"]
            ).returncode == 0
            if cfg["fan.system_rpm"] == "auto":
                if not jfc_active:
                    _write_str(sfan / "fan1_target", "0")
                    subprocess.run(
                        ["systemctl", "start", "jupiter-fan-control.service"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
            else:
                if jfc_active:
                    subprocess.run(
                        ["systemctl", "stop", "jupiter-fan-control.service"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                _write_str(sfan / "fan1_target", str(cfg["fan.system_rpm"]))
        except OSError as exc:
            warnings.append(f"System fan error: {exc}")

    aspm_file = Path("/sys/module/pcie_aspm/parameters/policy")
    if aspm_file.exists():
        cur_aspm_raw = _read_str(aspm_file)
        if f"[{cfg['sys.pcie_aspm']}]" not in cur_aspm_raw:
            try:
                _write_str(aspm_file, cfg["sys.pcie_aspm"])
            except OSError as exc:
                warnings.append(f"PCIe ASPM error: {exc}")

    thp_file = Path("/sys/kernel/mm/transparent_hugepage/enabled")
    if thp_file.exists():
        if f"[{cfg['sys.thp']}]" not in _read_str(thp_file):
            try:
                _write_str(thp_file, cfg["sys.thp"])
            except OSError as exc:
                warnings.append(f"THP error: {exc}")

    for sysctl_p, val in [
        (Path("/proc/sys/vm/swappiness"), str(cfg["sys.swappiness"])),
        (Path("/proc/sys/kernel/split_lock_mitigate"), str(cfg["sys.split_lock_mitigate"])),
        (Path("/proc/sys/kernel/nmi_watchdog"), str(cfg["sys.nmi_watchdog"])),
        (Path("/proc/sys/vm/dirty_writeback_centisecs"), str(cfg["ssd.writeback_s"] * 100)),
        (Path("/proc/sys/vm/compaction_proactiveness"), "0" if cfg["sys.mem_latency_tune"] else "20"),
        (Path("/proc/sys/vm/page_lock_unfairness"), "1" if cfg["sys.mem_latency_tune"] else "5"),
    ]:
        if sysctl_p.exists() and _read_str(sysctl_p) != val:
            try:
                _write_str(sysctl_p, val)
            except OSError as exc:
                warnings.append(f"Sysctl {sysctl_p.name} error: {exc}")

    dirty_bytes_p = Path("/proc/sys/vm/dirty_bytes")
    dirty_bg_bytes_p = Path("/proc/sys/vm/dirty_background_bytes")
    dirty_ratio_p = Path("/proc/sys/vm/dirty_ratio")
    dirty_bg_ratio_p = Path("/proc/sys/vm/dirty_background_ratio")
    if cfg["sys.mem_latency_tune"]:
        for p, v in [(dirty_bg_bytes_p, "67108864"), (dirty_bytes_p, "268435456")]:
            if p.exists() and _read_str(p) != v:
                try:
                    _write_str(p, v)
                except OSError as exc:
                    warnings.append(f"Sysctl {p.name} error: {exc}")
    else:
        if dirty_bytes_p.exists() and _read_str(dirty_bytes_p) != "0":
            for p, v in [(dirty_bg_ratio_p, "10"), (dirty_ratio_p, "20")]:
                if p.exists():
                    try:
                        _write_str(p, v)
                    except OSError:
                        pass

    if cfg["sys.trim_bg_services"]:
        stopped_now: set[str] = set()
        if TRIMMED_SERVICES_STATE.exists():
            try:
                stopped_now.update(json.loads(TRIMMED_SERVICES_STATE.read_text(encoding="utf-8")))
            except Exception:
                pass
        for svc in TRIM_SERVICES:
            is_act = subprocess.run(["systemctl", "is-active", "--quiet", svc]).returncode == 0
            if is_act:
                subprocess.run(["systemctl", "stop", svc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                stopped_now.add(svc)
        if stopped_now:
            try:
                TRIMMED_SERVICES_STATE.write_text(json.dumps(sorted(stopped_now)), encoding="utf-8")
            except OSError:
                pass
    elif TRIMMED_SERVICES_STATE.exists():
        try:
            to_restore = json.loads(TRIMMED_SERVICES_STATE.read_text(encoding="utf-8"))
            if isinstance(to_restore, list):
                for svc in to_restore:
                    if svc in TRIM_SERVICES:
                        subprocess.run(
                            ["systemctl", "start", "--no-block", svc],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
        except Exception:
            pass
        TRIMMED_SERVICES_STATE.unlink(missing_ok=True)

    # 4b. SteamOS Performance Overlay CPU Wattage Fix (RAPL energy_uj permissions + mangoapp reload)
    rapl_files = [
        Path(p)
        for pat in (
            "/sys/class/powercap/intel-rapl:*/energy_uj",
            "/sys/class/powercap/intel-rapl:*/*/energy_uj",
        )
        for p in glob.glob(pat)
    ]
    want_rapl_fix = bool(cfg.get("sys.cpu_power_sensor_fix", True))
    target_mode = 0o444 if want_rapl_fix else 0o400
    changed_rapl = False
    for rf in rapl_files:
        try:
            cur_mode = rf.stat().st_mode & 0o777
            if cur_mode != target_mode:
                os.chmod(rf, target_mode)
                changed_rapl = True
        except OSError:
            pass

    # Restart mangoapp if RAPL permissions changed OR if fix is ON and running mangoapp hasn't opened energy_uj yet
    uid, _, _ = _deck_user_info()
    user_rt = Path(f"/run/user/{uid}")
    if user_rt.is_dir():
        need_mango_restart = changed_rapl
        if want_rapl_fix and not need_mango_restart and rapl_files:
            for proc in glob.glob("/proc/[0-9]*"):
                if _read_str(Path(proc) / "comm") == "mangoapp":
                    try:
                        has_rapl = any(
                            "energy_uj" in os.readlink(fdp)
                            for fdp in glob.glob(f"{proc}/fd/*")
                            if os.path.islink(fdp)
                        )
                        if not has_rapl:
                            need_mango_restart = True
                    except OSError:
                        pass
                    break
        if need_mango_restart:
            subprocess.run(
                [
                    "sudo",
                    "-n",
                    "-u",
                    "deck",
                    "env",
                    f"XDG_RUNTIME_DIR={user_rt}",
                    f"DBUS_SESSION_BUS_ADDRESS=unix:path={user_rt}/bus",
                    "systemctl",
                    "--user",
                    "try-restart",
                    "gamescope-mangoapp.service",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    # 5. SSD Lifespan Protections (noatime + fstrim.timer + volatile RAM logs)
    mounts_txt = _read_str(Path("/proc/mounts"))
    want_noatime = bool(cfg["ssd.wear_guard"])
    for mnt in ("/home", "/var"):
        for line in mounts_txt.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[1] == mnt:
                opts = parts[3].split(",")
                has_noatime = "noatime" in opts
                if want_noatime and not has_noatime:
                    subprocess.run(["mount", "-o", "remount,noatime", mnt], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                elif not want_noatime and has_noatime:
                    subprocess.run(["mount", "-o", "remount,relatime", mnt], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                break

    fstrim_enabled = subprocess.run(
        ["systemctl", "is-enabled", "--quiet", "fstrim.timer"]
    ).returncode == 0
    if want_noatime and not fstrim_enabled:
        subprocess.run(["systemctl", "enable", "--now", "fstrim.timer"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif not want_noatime and fstrim_enabled:
        subprocess.run(["systemctl", "disable", "--now", "fstrim.timer"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    j_dropin_dir = Path("/etc/systemd/journald.conf.d")
    j_dropin = j_dropin_dir / "optml-ramlog.conf"
    fan_log = Path("/var/log/jupiter-fan-control.log")
    gpu_log = Path("/var/log/gpu-trace-daemon.log")
    if cfg["ssd.ram_logs"]:
        if not j_dropin.exists():
            j_dropin_dir.mkdir(parents=True, exist_ok=True)
            j_dropin.write_text("[Journal]\nStorage=volatile\nRuntimeMaxUse=32M\n", encoding="utf-8")
            subprocess.run(["systemctl", "reload-or-restart", "systemd-journald"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        restarted_fan = False
        for log_p, ram_p in [(fan_log, Path("/run/jupiter-fan-control.log")), (gpu_log, Path("/run/gpu-trace-daemon.log"))]:
            if not log_p.is_symlink() or os.readlink(log_p) != str(ram_p):
                try:
                    log_p.unlink(missing_ok=True)
                    ram_p.touch(exist_ok=True)
                    log_p.symlink_to(ram_p)
                    if log_p == fan_log:
                        restarted_fan = True
                except OSError:
                    pass
        if restarted_fan:
            subprocess.run(["systemctl", "try-restart", "jupiter-fan-control.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        if j_dropin.exists():
            j_dropin.unlink(missing_ok=True)
            subprocess.run(["systemctl", "reload-or-restart", "systemd-journald"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        restarted_fan = False
        for log_p in (fan_log, gpu_log):
            if log_p.is_symlink():
                try:
                    log_p.unlink(missing_ok=True)
                    if log_p == fan_log:
                        restarted_fan = True
                except OSError:
                    pass
        if restarted_fan:
            subprocess.run(["systemctl", "try-restart", "jupiter-fan-control.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 6. Proton, Upscalers (FSR 4 / XeSS / DLSS-NVAPI / FSR 1) & Vulkan/RADV Stack
    warnings.extend(apply_proton_settings(cfg))

    return warnings


def read_unclean_count() -> int:
    try:
        return int(UNCLEAN_COUNT_PATH.read_text(encoding="utf-8").strip())
    except Exception:
        return 0


def write_unclean_count(val: int) -> None:
    if UNCLEAN_COUNT_PATH.exists() and read_unclean_count() == val:
        return
    ensure_dirs()
    with open(UNCLEAN_COUNT_PATH, "w", encoding="utf-8") as f:
        f.write(f"{val}\n")
        f.flush()
        os.fsync(f.fileno())


def get_active_diagnostics(cfg_override: dict[str, Any] | None = None) -> dict[str, Any]:
    import re as _re

    cfg = cfg_override if cfg_override is not None else load_config()
    stock = stock_config()
    gdev = gpu_dev_path()
    boot_info, gpu_base = get_boot_flags_state(gdev)
    app_id, app_name = detect_running_app()
    saved_upscalers = load_game_upscalers()

    # Locate the actual game .exe process and Proton launcher for the running Steam AppID
    game_pid: int | None = None
    game_exe = ""
    proton_used = ""
    proc_env: dict[str, str] = {}
    loaded_libs: set[str] = set()
    has_ntsync_fd = False
    is_ge_proton_used = False

    if app_id:
        candidates: list[tuple[int, int, str, dict[str, str]]] = []
        for proc in glob.glob("/proc/[0-9]*"):
            p = Path(proc)
            try:
                pid = int(p.name)
                raw_env = (p / "environ").read_bytes()
                if f"SteamAppId={app_id}".encode() not in raw_env and f"SteamGameId={app_id}".encode() not in raw_env:
                    continue
                raw_cmd = (p / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", errors="ignore").strip()
                if not proton_used:
                    m_pr = _re.search(r"/(?:common|compatibilitytools\.d)/([^/]+)/proton\b", raw_cmd)
                    if m_pr:
                        proton_used = m_pr.group(1)
                low_cmd = raw_cmd.lower()
                if ".exe" not in low_cmd:
                    continue
                if any(skip in low_cmd for skip in ("steam.exe", "crashpad", "services.exe", "plugplay.exe", "svchost.exe", "rpcss.exe", "conhost.exe", "winedevice.exe", "tabtip.exe")):
                    continue
                env_map: dict[str, str] = {}
                for kv in raw_env.split(b"\x00"):
                    if b"=" in kv:
                        k_b, v_b = kv.split(b"=", 1)
                        env_map[k_b.decode("utf-8", errors="ignore")] = v_b.decode("utf-8", errors="ignore")
                rss_kb = 0
                for sl in _read_str(p / "status").splitlines():
                    if sl.startswith("VmRSS:"):
                        parts = sl.split()
                        if len(parts) >= 2 and parts[1].isdigit():
                            rss_kb = int(parts[1])
                        break
                exe_base = raw_cmd.split(".exe", 1)[0].replace("\\", "/").split("/")[-1] + ".exe"
                candidates.append((rss_kb, pid, exe_base, env_map))
            except OSError:
                continue

        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            _, game_pid, game_exe, proc_env = candidates[0]
            if not proton_used:
                sc_tools = proc_env.get("STEAM_COMPAT_TOOL_PATHS", "")
                for part in sc_tools.split(":"):
                    pname = Path(part).name
                    if "proton" in pname.lower() or "cachy" in pname.lower():
                        proton_used = pname
                        break
            try:
                maps_txt = _read_str(Path(f"/proc/{game_pid}/maps"))
                for ln in maps_txt.splitlines():
                    cols = ln.split()
                    if len(cols) >= 6 and ("/" in cols[-1] or cols[-1].endswith(".dll") or cols[-1].endswith(".so")):
                        loaded_libs.add(cols[-1].replace("\\", "/").split("/")[-1].lower())
            except OSError:
                pass
            try:
                for fdp in glob.glob(f"/proc/{game_pid}/fd/*"):
                    if os.path.islink(fdp) and "ntsync" in os.readlink(fdp).lower():
                        has_ntsync_fd = True
                        break
            except OSError:
                pass

        is_ge_proton_used = any(
            t in proton_used.lower() for t in ("ge-proton", "cachyos", "proton-em", "tkg")
        )

    # Window & Display resolution inspection via XWayland / Gamescope
    display_res = ""
    window_res = ""
    gs_filter_idx = 0
    try:
        uid, _, _ = _deck_user_info()
        xenv = {"DISPLAY": ":0", "XAUTHORITY": f"/run/user/{uid}/xauth"}
        xp = subprocess.run(
            ["xprop", "-root", "GAMESCOPE_NEW_SCALING_FILTER", "GAMESCOPE_DISPLAY_MODE_LIST_EXTERNAL"],
            env={**os.environ, "DISPLAY": ":0"},
            capture_output=True,
            text=True,
            timeout=1.5,
        )
        m_flt = _re.search(r"GAMESCOPE_NEW_SCALING_FILTER\(CARDINAL\)\s*=\s*(\d+)", xp.stdout)
        if m_flt:
            gs_filter_idx = int(m_flt.group(1))
        modes_cfg = Path("/home/deck/.config/gamescope/modes.cfg")
        if modes_cfg.is_file():
            mc = _read_str(modes_cfg)
            m_mc = _re.search(r":(\d+x\d+@\d+)", mc)
            if m_mc:
                display_res = m_mc.group(1)
        if app_id:
            for disp in (":0", ":1"):
                xw = subprocess.run(
                    ["xwininfo", "-root", "-tree"],
                    env={**os.environ, "DISPLAY": disp},
                    capture_output=True,
                    text=True,
                    timeout=1.5,
                )
                for ln in xw.stdout.splitlines():
                    if f"steam_app_{app_id}" in ln:
                        m_wh = _re.search(r"\b(\d{3,5}x\d{3,5})\+\d+\+\d+", ln)
                        if m_wh:
                            window_res = m_wh.group(1)
                            break
                if window_res:
                    break
    except Exception:
        pass

    graphics_api = "Unknown"
    if game_pid:
        if any("d3d12" in lb or "vkd3d" in lb for lb in loaded_libs):
            graphics_api = "DirectX 12 (VKD3D-Proton)"
        elif any("d3d11" in lb or "d3d9" in lb or "dxvk" in lb for lb in loaded_libs):
            graphics_api = "DirectX 11/9 (DXVK)"
        elif any("libvulkan" in lb or "winevulkan" in lb for lb in loaded_libs):
            graphics_api = "Native Vulkan"
        else:
            graphics_api = "OpenGL / WineD3D"

    # Build structured diagnostic items: status in {"active", "standby", "inactive", "off"}
    hw_items: list[dict[str, str]] = []

    # 1. GPU OverDrive (UV / Clocks)
    uv = int(cfg.get("gpu.vddgfx_offset_mv", 0))
    sclk = int(cfg.get("gpu.sclk_max_mhz", 2450))
    mclk = int(cfg.get("gpu.mclk_max_mhz", 1125))
    od_customized = uv != 0 or sclk != 2450 or mclk != 1125
    if od_customized:
        if gpu_base["od_active"]:
            od_txt = _read_str(gdev / "pp_od_clk_voltage")
            hw_items.append({
                "label": "GPU OverDrive (UV & Clocks)",
                "status": "active" if "OD_SCLK" in od_txt else "inactive",
                "detail": f"Active in SMU: {uv} mV offset, max {sclk} MHz GPU / {mclk} MHz VRAM.",
            })
        else:
            hw_items.append({
                "label": "GPU OverDrive (UV & Clocks)",
                "status": "inactive",
                "detail": "Configured, NOT active: Enable 'GPU OverDrive Unlock' in Bootloader and reboot.",
            })
    else:
        hw_items.append({
            "label": "GPU OverDrive (UV & Clocks)",
            "status": "off",
            "detail": f"Stock curve (0 mV, 2450 MHz SCLK, 1125 MHz MCLK).",
        })

    # 2. GPU Power Cap & Workload Profile
    ghw = gpu_hwmon_path()
    live_cap = round(int(_read_str(ghw / "power1_cap", "110000000") or "110000000") / 1e6) if ghw else int(cfg.get("gpu.power_cap_w", 110))
    prof = str(cfg.get("gpu.power_profile", "default"))
    if live_cap != 110 or prof != "default":
        hw_items.append({
            "label": "GPU Power & SMU Profile",
            "status": "active",
            "detail": f"TGP cap {live_cap} W, SMU profile '{prof}' active.",
        })

    # 3. CPU SMU Power & Hybrid Scheduler
    stapm = int(cfg.get("cpu.stapm_limit_w", 28))
    slow = int(cfg.get("cpu.slow_limit_w", 41))
    fast = int(cfg.get("cpu.fast_limit_w", 51))
    epp = str(cfg.get("cpu.epp", "balance_performance"))
    scx = str(cfg.get("cpu.scx_scheduler", "off"))
    scx_running = subprocess.run(["pgrep", "-x", "scx_lavd"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if scx != "off" and not scx_running:
        hw_items.append({
            "label": "CPU Hybrid Scheduler (scx_lavd)",
            "status": "inactive",
            "detail": f"Configured '{scx}', but scx_lavd daemon is not currently running.",
        })
    elif scx != "off" or stapm != 28 or epp != "balance_performance":
        hw_items.append({
            "label": "CPU Power, EPP & Scheduler",
            "status": "active",
            "detail": f"SMU {stapm}/{slow}/{fast} W, EPP '{epp}', Scheduler '{scx if scx_running else 'EEVDF'}'.",
        })

    # 4. Hybrid Pinning & IRQ Offload
    if cfg.get("cpu.hybrid_pin_background") or cfg.get("cpu.irq_pin_zen4c"):
        hw_items.append({
            "label": "Zen 4c Background & IRQ Isolation",
            "status": "active",
            "detail": f"Background daemons={'Zen 4c' if cfg.get('cpu.hybrid_pin_background') else 'All'}, I/O IRQs={'Zen 4c' if cfg.get('cpu.irq_pin_zen4c') else 'Default'} — 4.86 GHz Zen 4 cores reserved for game.",
        })

    # 5. Kernel, Memory & Overlay Sensor Fixes
    rapl_readable = any((Path(p).stat().st_mode & 0o004) != 0 for p in glob.glob("/sys/class/powercap/intel-rapl:*/energy_uj"))
    hw_items.append({
        "label": "SteamOS CPU Power Sensor Fix",
        "status": "active" if rapl_readable else ("inactive" if cfg.get("sys.cpu_power_sensor_fix") else "off"),
        "detail": "RAPL energy_uj readable by mangoapp (live CPU Watts working in Steam Overlay)." if rapl_readable else "RAPL locked to root (0400) — Steam Overlay will show 0.0W CPU.",
    })

    # 6. Bootloader unlocks
    if boot_info["grub_hdmi_frl"] or boot_info["hdmi_frl_active"]:
        hw_items.append({
            "label": "HDMI 2.1 FRL 48 Gbps (>60Hz)",
            "status": "active" if boot_info["hdmi_frl_active"] else "inactive",
            "detail": f"Active ({display_res or 'up to 360Hz unlocked'})" if boot_info["hdmi_frl_active"] else "Enabled in GRUB — reboot required to activate!",
        })
    if boot_info["grub_srso_off"] or boot_info["srso_off_active"]:
        hw_items.append({
            "label": "Zen 4 SRSO Bypass",
            "status": "active" if boot_info["srso_off_active"] else "inactive",
            "detail": "Kernel running with spec_rstack_overflow=off." if boot_info["srso_off_active"] else "Enabled in GRUB — reboot required to activate!",
        })

    # Proton, Vulkan & Upscaler Game Diagnostics
    upscaler_entry = (
        saved_upscalers.get(app_id)
        if (app_id and app_id in saved_upscalers)
        else saved_upscalers.get(DEFAULT_UPSCALER_KEY)
    )
    gs = normalize_game_upscaler_dict((upscaler_entry or {}).get("settings") or {})
    game_items: list[dict[str, str]] = []

    def _eval_game_opt(
        label: str,
        configured: bool,
        active_now: bool,
        active_msg: str,
        inactive_msg: str,
        standby_msg: str,
        off_msg: str = "Disabled.",
    ) -> None:
        if not configured:
            game_items.append({"label": label, "status": "off", "detail": off_msg})
        elif not game_pid:
            game_items.append({"label": label, "status": "standby", "detail": standby_msg})
        elif active_now:
            game_items.append({"label": label, "status": "active", "detail": active_msg})
        else:
            game_items.append({"label": label, "status": "inactive", "detail": inactive_msg})

    # A. Universal Forced Render Resolution & Gamescope Spatial Upscaling (for games like Hades II)
    force_res = str(gs.get("force_render_res", "native"))
    gs_up = str(gs.get("gamescope_upscaler", "default"))
    disp_wh = display_res.split("@")[0] if display_res else ""
    is_subnative_now = bool(window_res and disp_wh and window_res != disp_wh)
    if force_res != "native" or gs_up != "default":
        if not game_pid:
            game_items.append({
                "label": "Universal Upscaler (Gamescope FSR/NIS/SGSR)",
                "status": "standby",
                "detail": f"Configured: Render={force_res}, Filter={gs_up.upper()} (Sharpness {gs.get('gamescope_sharpness', 5)}).",
            })
        elif is_subnative_now:
            game_items.append({
                "label": "Universal Upscaler (Gamescope FSR/NIS/SGSR)",
                "status": "active",
                "detail": f"Upscaling {window_res} → {disp_wh} via Gamescope {gs_up.upper() if gs_up != 'default' else 'Linear'} filter!",
            })
        else:
            reason = (
                f"Game is still rendering at native {window_res or disp_wh}. Restart the game (so Steam's {force_res} override applies) or select a lower resolution in the game's Video menu!"
                if force_res != "native"
                else f"Filter '{gs_up.upper()}' is armed, but game renders at native {window_res or disp_wh}. Set 'Force Render Resolution' below {disp_wh or 'native'} to trigger upscaling!"
            )
            game_items.append({
                "label": "Universal Upscaler (Gamescope FSR/NIS/SGSR)",
                "status": "inactive",
                "detail": reason,
            })

    # B. Universal FidelityFX CAS Vulkan Sharpening (vkBasalt)
    cas_pct = int(gs.get("cas_sharpen", 0))
    has_vkbasalt_loaded = any("vkbasalt" in lb for lb in loaded_libs)
    _eval_game_opt(
        "Universal FidelityFX CAS Sharpening",
        cas_pct > 0,
        has_vkbasalt_loaded,
        f"vkBasalt CAS ({cas_pct}%) injected into {game_exe} Vulkan swapchain (toggle in-game with Home key).",
        f"Configured ({cas_pct}%), NOT active in {game_exe}: "
        + (
            f"Game is running on '{proton_used}' (stock Proton has no vkBasalt) — select GE-Proton in Compatibility & restart game."
            if not is_ge_proton_used
            else "Restart the game so ENABLE_VKBASALT=1 takes effect."
        ),
        f"Ready ({cas_pct}% CAS) — activates on next GE-Proton game launch.",
    )

    # C. FSR 4 AI Upgrade (RDNA3 INT8)
    has_ffx_loaded = any(x in lb for lb in loaded_libs for x in ("amdxcffx", "amd_fidelityfx", "ffx_fsr"))
    fsr4_env_set = proc_env.get("PROTON_FSR4_UPGRADE") == "1" or proc_env.get("PROTON_FSR4_RDNA3_UPGRADE") == "1"
    if gs.get("fsr4_rdna3"):
        if not game_pid:
            game_items.append({
                "label": "FSR 4 AI Upgrade (RDNA3 INT8)",
                "status": "standby",
                "detail": "Armed for DX12 games with built-in FSR 3.1 (requires GE-Proton).",
            })
        elif has_ffx_loaded and is_ge_proton_used and fsr4_env_set:
            game_items.append({
                "label": "FSR 4 AI Upgrade (RDNA3 INT8)",
                "status": "active",
                "detail": f"FidelityFX DLL loaded in {game_exe} under {proton_used} with RDNA3 WMMA INT8 path.",
            })
        else:
            why_fsr4 = (
                f"Game uses '{proton_used}' instead of GE-Proton — switch Compatibility to GE-Proton."
                if not is_ge_proton_used
                else f"No FidelityFX FSR 3.1 DLL loaded by {game_exe} (e.g. game has no native FSR 3.1 or FSR is off in game menu). Use Universal Upscaler instead!"
            )
            game_items.append({
                "label": "FSR 4 AI Upgrade (RDNA3 INT8)",
                "status": "inactive",
                "detail": why_fsr4,
            })

    # D. FSR 3.1 / XeSS DLL Upgrade
    has_upscaler_dll = any(x in lb for lb in loaded_libs for x in ("amd_fidelityfx", "ffx_", "libxess", "nvngx"))
    if gs.get("upscaler_dll_upgrade"):
        _eval_game_opt(
            "FSR 3.1 & XeSS SDK DLL Upgrade",
            True,
            is_ge_proton_used and has_upscaler_dll,
            f"Upgraded upscaler SDK DLL loaded in {game_exe}.",
            f"Not used by {game_exe}: "
            + (
                f"Switch game Compatibility from '{proton_used}' to GE-Proton."
                if not is_ge_proton_used
                else "This game does not ship FSR 3.1 / XeSS DLLs."
            ),
            "Armed for games shipping FSR 3.1 or XeSS DLLs.",
        )

    # E. 8 GB VRAM ReBAR Spill Guard
    vram_cfg = bool(cfg.get("proton.vkd3d_8gb_vram"))
    vram_env_ok = "no_upload_hvv" in proc_env.get("VKD3D_CONFIG", "")
    is_dx12 = "DirectX 12" in graphics_api
    _eval_game_opt(
        "8 GB VRAM ReBAR Spill Guard",
        vram_cfg,
        vram_env_ok and is_dx12,
        f"Active in {game_exe}: VKD3D_CONFIG=no_upload_hvv preventing ReBAR VRAM exhaustion.",
        (
            f"Injected into env, but {game_exe} uses {graphics_api} (only DX12 / VKD3D uses ReBAR HVV heaps)."
            if vram_env_ok and not is_dx12
            else "Enabled after game started — restart the game once to apply."
        ),
        "Armed globally for all DirectX 12 games.",
    )

    # F. RADV NIR Cache & Async Transfer Queue
    radv_want: list[str] = []
    if cfg.get("proton.radv_nircache"):
        radv_want.append("nircache")
    if cfg.get("proton.radv_transfer_queue"):
        radv_want.append("transfer_queue")
    live_radv = proc_env.get("RADV_PERFTEST", "")
    _eval_game_opt(
        "Mesa RADV Shader & SDMA Tweaks",
        len(radv_want) > 0,
        all(tok in live_radv for tok in radv_want),
        f"Active in {game_exe}: RADV_PERFTEST={live_radv}.",
        f"Process has RADV_PERFTEST='{live_radv or 'unset'}' — restart game to apply {', '.join(radv_want)}.",
        f"Armed globally (RADV_PERFTEST={','.join(radv_want)}).",
    )

    # G. Anti-Lag 2 + Universal DXVK/VKD3D Low-Latency
    al_mode = str(cfg.get("proton.mesa_anti_lag", "auto"))
    has_al_layer = any("anti_lag" in lb for lb in loaded_libs)
    has_drv_lat = proc_env.get("DXVK_LATENCY_SLEEP") == "1" or proc_env.get("VKD3D_SWAPCHAIN_LATENCY_FRAMES") == "1"
    if al_mode == "force_on":
        if game_pid and proc_env.get("DISABLE_LAYER_MESA_ANTI_LAG") == "1":
            game_items.append({
                "label": "Anti-Lag 2 & Universal Low-Latency",
                "status": "inactive",
                "detail": "Auto-bypassed because 'FSR 4 AI Upgrade' is enabled for this game (prevents FSR 4 + Anti-Lag conflict). Turn off FSR 4 for non-FSR4 games like Hades II!",
            })
        else:
            _eval_game_opt(
                "Anti-Lag 2 & Universal Low-Latency",
                True,
                has_al_layer or has_drv_lat,
                f"Active in {game_exe}: "
                + ("VK_LAYER_MESA_anti_lag loaded" if has_al_layer else "Universal DXVK/VKD3D 1-frame latency queue + sleep active")
                + (" + 1-frame swapchain queue." if has_al_layer and has_drv_lat else "."),
                f"Not yet loaded in {game_exe} — restart the game once so forced Anti-Lag + 1-frame latency queue take effect.",
                "Forced ON globally (Mesa Anti-Lag 2 + universal 1-frame swapchain latency).",
            )
    elif al_mode == "auto" and game_pid:
        game_items.append({
            "label": "AMD Vulkan Anti-Lag 2",
            "status": "active" if has_al_layer else "off",
            "detail": (
                f"{game_exe} natively requested VK_AMD_anti_lag."
                if has_al_layer
                else f"Auto mode: {game_exe} does not implement VK_AMD_anti_lag natively (set to 'Force Enable' to force low-latency mode)."
            ),
        })

    # H. Kernel 7.2 NTSync
    nt_cfg = bool(cfg.get("proton.ntsync"))
    _eval_game_opt(
        "Kernel 7.2 NTSync (/dev/ntsync)",
        nt_cfg,
        has_ntsync_fd,
        f"Verified: {game_exe} holds live /dev/ntsync kernel descriptors!",
        f"{game_exe} is NOT using /dev/ntsync (using futex fsync) — check PROTON_NO_NTSYNC or restart game.",
        "Armed (Proton 11 & GE-Proton use /dev/ntsync).",
    )

    # I. Native Wine Wayland
    wl_cfg = bool(cfg.get("proton.wayland"))
    has_wayland_drv = any("winewayland" in lb for lb in loaded_libs)
    _eval_game_opt(
        "Native Wine Wayland Driver",
        wl_cfg,
        has_wayland_drv,
        f"Verified: {game_exe} is rendering directly via winewayland.drv (Xwayland bypassed).",
        f"Configured, NOT active in {game_exe}: "
        + (
            f"Game is running on '{proton_used}' (Valve Proton 11 ignores PROTON_ENABLE_WAYLAND) — select GE-Proton in Compatibility!"
            if not is_ge_proton_used
            else "WAYLAND_DISPLAY was not exposed to container or game needs restart."
        ),
        "Armed (requires GE-Proton).",
    )

    return {
        "running_app_id": app_id,
        "running_app_name": app_name,
        "game_pid": game_pid,
        "game_exe": game_exe,
        "proton_used": proton_used,
        "is_ge_proton_used": is_ge_proton_used,
        "graphics_api": graphics_api,
        "display_res": display_res,
        "window_res": window_res,
        "gamescope_filter_idx": gs_filter_idx,
        "hardware_items": hw_items,
        "game_items": game_items,
    }


def get_boot_flags_state(gdev: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    import re as _re

    ppmask = _read_str(Path("/sys/module/amdgpu/parameters/ppfeaturemask"), "unknown")
    od_enabled = (gdev / "pp_od_clk_voltage").exists()
    dcmask_raw = _read_str(Path("/sys/module/amdgpu/parameters/dcfeaturemask"), "2")
    try:
        dcmask_val = int(dcmask_raw, 0)
    except ValueError:
        dcmask_val = 2
    hdmi_frl_active = (dcmask_val & 0x400) != 0

    grub_txt = _read_str(Path("/etc/default/grub"))
    cmdline_txt = _read_str(Path("/proc/cmdline"))
    grub_od_enabled = "amdgpu.ppfeaturemask=" in grub_txt
    srso_off_active = "spec_rstack_overflow=off" in cmdline_txt
    grub_srso_off = "spec_rstack_overflow=off" in grub_txt

    m_dc = _re.search(r"amdgpu\.dcfeaturemask=(0x[0-9a-fA-F]+|\d+)", grub_txt)
    try:
        grub_hdmi_frl = bool(m_dc and (int(m_dc.group(1), 0) & 0x400) != 0)
    except ValueError:
        grub_hdmi_frl = False

    boot_info = {
        "srso_off_active": srso_off_active,
        "grub_srso_off": grub_srso_off,
        "reboot_required_for_srso": grub_srso_off != srso_off_active,
        "dcfeaturemask": f"0x{dcmask_val:x}",
        "hdmi_frl_active": hdmi_frl_active,
        "grub_hdmi_frl": grub_hdmi_frl,
        "reboot_required_for_hdmi_frl": grub_hdmi_frl != hdmi_frl_active,
    }
    gpu_base = {
        "od_active": od_enabled,
        "ppfeaturemask": ppmask,
        "grub_od_enabled": grub_od_enabled,
        "reboot_required_for_od": grub_od_enabled != od_enabled,
    }
    return boot_info, gpu_base


def get_full_state(include_telemetry: bool = True) -> dict[str, Any]:
    import re as _re

    ensure_dirs()
    cfg = load_config()
    user_presets = load_user_presets()
    gdev = gpu_dev_path()
    boot_info, gpu_tel = get_boot_flags_state(gdev)

    if not include_telemetry:
        return {
            "config": cfg,
            "stock": stock_config(),
            "user_presets": user_presets,
            "proton_runtime": get_proton_runtime_info(),
            "diagnostics": get_active_diagnostics(cfg),
            "unclean_boots": read_unclean_count(),
            "last_safe_reason": _read_str(LAST_SAFE_REASON_PATH) if LAST_SAFE_REASON_PATH.exists() else None,
            "boot": boot_info,
            "gpu": gpu_tel,
        }

    gpu_tel["dpm_level"] = _read_str(gdev / "power_dpm_force_performance_level")

    ghw = gpu_hwmon_path()
    sfan = sys_fan_hwmon_path()
    pm = read_cpu_pm_table()
    _, zen4_cpus, zen4c_cpus = classify_hybrid_cpus()

    if ghw:
        curr_sclk = round(int(_read_str(ghw / "freq1_input", "0") or "0") / 1e6)
        avg_sclk, gfx_act = read_gpu_metrics_sclk(gdev)
        effective_sclk = curr_sclk if curr_sclk > 0 else avg_sclk
        gpu_tel.update({
            "power_avg_w": round(int(_read_str(ghw / "power1_average", "0") or "0") / 1e6, 1),
            "power_cap_w": round(int(_read_str(ghw / "power1_cap", "0") or "0") / 1e6, 0),
            "temp_edge_c": round(int(_read_str(ghw / "temp1_input", "0") or "0") / 1000, 1),
            "temp_hotspot_c": round(int(_read_str(ghw / "temp2_input", "0") or "0") / 1000, 1),
            "temp_vram_c": round(int(_read_str(ghw / "temp3_input", "0") or "0") / 1000, 1),
            "sclk_mhz": effective_sclk,
            "curr_sclk_mhz": curr_sclk,
            "avg_sclk_mhz": avg_sclk,
            "gfx_activity_pct": gfx_act,
            "gfxoff_sleep": curr_sclk == 0,
            "mclk_mhz": round(int(_read_str(ghw / "freq2_input", "0") or "0") / 1e6),
            "vddgfx_mv": int(_read_str(ghw / "in0_input", "0") or "0"),
        })
    if od_enabled:
        od_txt = _read_str(gdev / "pp_od_clk_voltage")
        s0 = _re.search(r"OD_SCLK:\s*0:\s*(\d+)Mhz\s*1:\s*(\d+)Mhz", od_txt, _re.I)
        m0 = _re.search(r"OD_MCLK:\s*0:\s*(\d+)Mhz\s*1:\s*(\d+)MHz", od_txt, _re.I)
        vo = _re.search(r"OD_VDDGFX_OFFSET:\s*(-?\d+)mV", od_txt, _re.I)
        if s0:
            gpu_tel["od_sclk_min_mhz"] = int(s0.group(1))
            gpu_tel["od_sclk_max_mhz"] = int(s0.group(2))
        if m0:
            gpu_tel["od_mclk_max_mhz"] = int(m0.group(2))
        if vo:
            gpu_tel["od_vddgfx_offset_mv"] = int(vo.group(1))

    prof_hdr = _read_str(gdev / "pp_power_profile_mode")
    m_prof = _re.search(r"(\d+\s+\S+\*)", prof_hdr)
    gpu_tel["active_profile"] = m_prof.group(1) if m_prof else "unknown"

    thp_raw = _read_str(Path("/sys/kernel/mm/transparent_hugepage/enabled"))
    m_thp = _re.search(r"\[(\w+)\]", thp_raw)
    aspm_raw = _read_str(Path("/sys/module/pcie_aspm/parameters/policy"))
    m_aspm = _re.search(r"\[(\w+)\]", aspm_raw)
    dyn_epp = _read_str(Path("/sys/devices/system/cpu/amd_pstate/dynamic_epp")) == "enabled"
    scx_state = _read_str(Path("/sys/kernel/sched_ext/state"), "disabled")
    k10_c = read_k10temp_c()
    cpu_tel: dict[str, Any] = {
        **{k: round(v, 1) for k, v in pm.items()},
        "epp": "dynamic" if dyn_epp else _read_str(Path("/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference")),
        "scx_state": scx_state,
        "boost": _read_str(Path("/sys/devices/system/cpu/cpufreq/boost")) == "1",
        "zen4_cpus": sorted(zen4_cpus),
        "zen4c_cpus": sorted(zen4c_cpus),
    }
    if not cpu_tel.get("thm_val") and k10_c is not None:
        cpu_tel["thm_val"] = k10_c
    if "stapm_limit" not in cpu_tel:
        cpu_tel["stapm_limit"] = float(cfg["cpu.stapm_limit_w"])
        cpu_tel["slow_limit"] = float(cfg["cpu.slow_limit_w"])
        cpu_tel["fast_limit"] = float(cfg["cpu.fast_limit_w"])

    return {
        "config": cfg,
        "stock": stock_config(),
        "user_presets": user_presets,
        "proton_runtime": get_proton_runtime_info(),
        "diagnostics": get_active_diagnostics(cfg),
        "unclean_boots": read_unclean_count(),
        "last_safe_reason": _read_str(LAST_SAFE_REASON_PATH) if LAST_SAFE_REASON_PATH.exists() else None,
        "boot": boot_info,
        "gpu": gpu_tel,
        "cpu": cpu_tel,
        "system": {
            "fan_rpm": int(_read_str(sfan / "fan1_input", "0") or "0") if sfan else 0,
            "fan_target_rpm": int(_read_str(sfan / "fan1_target", "0") or "0") if sfan else 0,
            "pcie_aspm": m_aspm.group(1) if m_aspm else aspm_raw,
            "nmi_watchdog": int(_read_str(Path("/proc/sys/kernel/nmi_watchdog"), "1") or "1"),
            "thp": m_thp.group(1) if m_thp else thp_raw,
            "swappiness": int(_read_str(Path("/proc/sys/vm/swappiness"), "60") or "60"),
            "split_lock_mitigate": int(_read_str(Path("/proc/sys/kernel/split_lock_mitigate"), "0") or "0"),
        },
    }


def cmd_status(as_json: bool = False, include_telemetry: bool = True) -> int:
    if as_json:
        print(json.dumps(get_full_state(include_telemetry=include_telemetry), indent=2))
        return 0
    ensure_dirs()
    cfg = load_config()
    gdev = gpu_dev_path()
    ghw = gpu_hwmon_path()
    sfan = sys_fan_hwmon_path()
    pm = read_cpu_pm_table()
    all_cpus, zen4_cpus, zen4c_cpus = classify_hybrid_cpus()

    ppmask = _read_str(Path("/sys/module/amdgpu/parameters/ppfeaturemask"), "unknown")
    od_enabled = (gdev / "pp_od_clk_voltage").exists()
    svc_enabled = subprocess.run(
        ["systemctl", "is-enabled", "optml-apply.service"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
    ).stdout.strip()

    print("=== OPTML Steam Machine ('Fremont') Status ===")
    print(f"Persistenz-Service : {svc_enabled or 'unbekannt'} (Konfig: {CONFIG_PATH})")
    print(f"Boot-Crash-Guard   : unclean_boots={read_unclean_count()}/2 (Safe-Mode ab 2 Fehlboots oder /home/deck/OPTML_SAFE_MODE)")
    if LAST_SAFE_REASON_PATH.exists():
        print(f"[!] LETZTER SAFE-MODE-EINGRIFF: {_read_str(LAST_SAFE_REASON_PATH)}")

    print("\n--- GPU (AMD Navi 33 1002:7481 | 28 CUs | 8 GB Samsung GDDR6) ---")
    print(f"OverDrive Unlock   : {'AKTIV' if od_enabled else 'INAKTIV'} (ppfeaturemask={ppmask})")
    if ghw:
        p_avg = int(_read_str(ghw / "power1_average", "0") or "0") / 1e6
        p_cap = int(_read_str(ghw / "power1_cap", "0") or "0") / 1e6
        t_edge = int(_read_str(ghw / "temp1_input", "0") or "0") / 1000
        t_junc = int(_read_str(ghw / "temp2_input", "0") or "0") / 1000
        t_mem = int(_read_str(ghw / "temp3_input", "0") or "0") / 1000
        sclk_curr = int(_read_str(ghw / "freq1_input", "0") or "0") / 1e6
        sclk_avg, _ = read_gpu_metrics_sclk(gdev)
        sclk_disp = f"{sclk_curr:.0f} MHz" if sclk_curr > 0 else f"{sclk_avg} MHz (GFXOFF)"
        mclk = int(_read_str(ghw / "freq2_input", "0") or "0") / 1e6
        vdd = int(_read_str(ghw / "in0_input", "0") or "0")
        print(f"Live-Telemetrie    : SCLK={sclk_disp} | MCLK={mclk:.0f} MHz | VDDGFX={vdd} mV | PPT={p_avg:.1f}W / {p_cap:.0f}W")
        print(f"Temperaturen       : Edge={t_edge:.1f}°C | Hotspot={t_junc:.1f}°C | VRAM={t_mem:.1f}°C")
    if od_enabled:
        od_txt = _read_str(gdev / "pp_od_clk_voltage")
        import re as _re
        s0 = _re.search(r"OD_SCLK:\s*0:\s*(\S+)\s*1:\s*(\S+)", od_txt)
        m0 = _re.search(r"OD_MCLK:\s*0:\s*(\S+)\s*1:\s*(\S+)", od_txt)
        vo = _re.search(r"OD_VDDGFX_OFFSET:\s*(\S+)", od_txt)
        if s0 and m0 and vo:
            print(
                f"OverDrive aktiv    : SCLK={s0.group(1)}..{s0.group(2)} (Range 255..2550MHz) | "
                f"MCLK={m0.group(1)}..{m0.group(2)} (Range 97..1200MHz) | VDDGFX_OFFSET={vo.group(1)} (-100..0mV)"
            )
    import re as _re2
    prof_hdr = _read_str(gdev / "pp_power_profile_mode")
    m_prof = _re2.search(r"(\d+\s+\S+\*)", prof_hdr)
    active_prof = m_prof.group(1) if m_prof else "unbekannt"
    print(f"DPM / Profil       : DPM={_read_str(gdev / 'power_dpm_force_performance_level')} | Profil={active_prof}")

    print("\n--- CPU (AMD Custom CPU 1772 | Phoenix2: 2x Zen4 @ 4.86GHz + 4x Zen4c @ 3.57GHz) ---")
    if pm:
        print(
            f"SMU Power-Limits   : STAPM={pm['stapm_val']:.1f}/{pm['stapm_limit']:.0f}W | "
            f"SLOW={pm['slow_val']:.1f}/{pm['slow_limit']:.0f}W | "
            f"FAST={pm['fast_val']:.1f}/{pm['fast_limit']:.0f}W"
        )
        print(
            f"SMU Strom & Temp   : TDC={pm['tdc_val']:.1f}/{pm['tdc_limit']:.0f}A | "
            f"EDC={pm['edc_val']:.1f}/{pm['edc_limit']:.0f}A | "
            f"Tctl={pm['thm_val']:.1f}/{pm['thm_limit']:.0f}°C"
        )
    dyn_epp = _read_str(Path("/sys/devices/system/cpu/amd_pstate/dynamic_epp")) == "enabled"
    epp0 = "dynamic" if dyn_epp else _read_str(Path("/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference"))
    scx_st = _read_str(Path("/sys/kernel/sched_ext/state"), "disabled")
    boost = _read_str(Path("/sys/devices/system/cpu/cpufreq/boost"))
    print(
        f"P-State & Hybrid   : EPP={epp0} | SCX={cfg['cpu.scx_scheduler']}({scx_st}) | Boost={'an' if boost == '1' else 'aus'} | "
        f"BG-Pinning={'AKTIV' if cfg['cpu.hybrid_pin_background'] else 'aus'}"
    )

    print("\n--- System & Kühlung ---")
    sf_rpm = _read_str(sfan / "fan1_input", "?") if sfan else "?"
    sf_tgt = _read_str(sfan / "fan1_target", "0") if sfan else "0"
    sf_mode = "auto" if cfg["fan.system_rpm"] == "auto" else f"manuell ({cfg['fan.system_rpm']} RPM)"
    thp_raw = _read_str(Path("/sys/kernel/mm/transparent_hugepage/enabled"))
    m_thp = _re2.search(r"\[(\w+)\]", thp_raw)
    thp = m_thp.group(1) if m_thp else thp_raw
    aspm_raw = _read_str(Path("/sys/module/pcie_aspm/parameters/policy"))
    m_aspm = _re2.search(r"\[(\w+)\]", aspm_raw)
    aspm = m_aspm.group(1) if m_aspm else aspm_raw
    swap = _read_str(Path("/proc/sys/vm/swappiness"))
    slock = _read_str(Path("/proc/sys/kernel/split_lock_mitigate"))
    nmi = _read_str(Path("/proc/sys/kernel/nmi_watchdog"))
    print(f"System-Lüfter      : {sf_rpm} RPM (Modus: {sf_mode}, EC-Ziel: {sf_tgt} RPM)")
    print(f"PCIe & Kernel      : ASPM={aspm} | THP={thp} | swappiness={swap} | nmi_watchdog={nmi} | split_lock={slock}")

    # Show active non-stock overrides
    diffs = {k: v for k, v in cfg.items() if v != SCHEMA[k][1]}
    print("\n--- Gespeicherte Persistente Abweichungen vom Werkszustand ---")
    if not diffs:
        print("  (Keine – System läuft auf Stock-Konfiguration)")
    else:
        for k, v in sorted(diffs.items()):
            print(f"  {k:28s} = {v}  (Stock: {SCHEMA[k][1]})")
    return 0


def cmd_options() -> int:
    cfg = load_config()
    print(f"{'OPTION':28s} {'AKTUELL':18s} {'STOCK':18s} {'BEREICH / WERTE':28s} BESCHREIBUNG")
    print("-" * 130)
    for k, (kind, default, bounds, desc) in SCHEMA.items():
        if kind == "int":
            rng = f"{bounds[0]}..{bounds[1]}"
        elif kind == "bool":
            rng = "true | false"
        elif kind == "enum":
            rng = " | ".join(bounds)
        else:
            rng = f"auto | {bounds[0]}..{bounds[1]}"
        print(f"{k:28s} {str(cfg[k]):18s} {str(default):18s} {rng:28s} {desc}")
    print("\nGespeicherte Benutzer-Presets ('optml preset list|save|load|rename|delete'):")
    user_presets = load_user_presets()
    if not user_presets:
        print("  (Noch keine eigenen Presets gespeichert – erstelle eins mit 'optml preset save [Name]')")
    else:
        for p in user_presets:
            changes = ", ".join(f"{k}={v}" for k, v in p["config"].items() if v != SCHEMA[k][1]) or "Werkseinstellungen"
            print(f"  - {p['name']:18s} ({p['id']}): {changes}")
    return 0


def cmd_set(args: list[str]) -> int:
    persist = True
    filtered: list[str] = []
    for a in args:
        if a == "--temp":
            persist = False
        else:
            filtered.append(a)
    if not filtered:
        raise ValueError("Nutzung: optml set [--temp] <key=value | key value> ...")

    pairs: list[tuple[str, str]] = []
    i = 0
    while i < len(filtered):
        tok = filtered[i]
        if "=" in tok:
            k, v = tok.split("=", 1)
            pairs.append((k.strip(), v.strip()))
            i += 1
        else:
            if i + 1 >= len(filtered):
                raise ValueError(f"Fehlender Wert für Option '{tok}'.")
            pairs.append((tok.strip(), filtered[i + 1].strip()))
            i += 2

    cfg = load_config()
    for k, raw_v in pairs:
        cfg[k] = parse_value(k, raw_v)

    warnings = apply_config(cfg, force_od_reset=True)
    if persist:
        save_config(cfg)
        write_unclean_count(0)
        LAST_SAFE_REASON_PATH.unlink(missing_ok=True)
        print(f"[OK] {len(pairs)} Einstellung(en) sofort angewendet und PERSISTENT gespeichert ({CONFIG_PATH}).")
    else:
        print(f"[OK] {len(pairs)} Einstellung(en) TEMPORÄR angewendet (nach Reboot wieder vorheriges Profil).")
    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)
    return 0


def cmd_preset(args: list[str]) -> int:
    if not args or args[0] == "list":
        presets = load_user_presets()
        if not presets:
            print("Keine gespeicherten Presets vorhanden. Speichern mit: optml preset save [Name]")
            return 0
        for p in presets:
            changes = ", ".join(f"{k}={v}" for k, v in p["config"].items() if v != SCHEMA[k][1]) or "Stock"
            print(f"- {p['name']} [{p['id']}]: {changes}")
        return 0

    sub = args[0]
    if sub == "save":
        rest = args[1:]
        cfg_override: dict[str, Any] | None = None
        preset_id: str | None = None
        name_parts: list[str] = []
        i = 0
        while i < len(rest):
            if rest[i] == "--json-config" and i + 1 < len(rest):
                cfg_override = json.loads(rest[i + 1])
                i += 2
            elif rest[i] == "--id" and i + 1 < len(rest):
                preset_id = rest[i + 1]
                i += 2
            else:
                name_parts.append(rest[i])
                i += 1
        raw_name = " ".join(name_parts).strip() or None
        source_cfg = cfg_override if cfg_override is not None else load_config()
        entry = save_user_preset(
            source_cfg,
            name=raw_name,
            preset_id=preset_id,
            overwrite_by_name=(preset_id is None and cfg_override is None),
        )
        print(f"[OK] Preset '{entry['name']}' ({entry['id']}) gespeichert.")
        return 0

    if sub == "rename":
        if len(args) < 3:
            raise ValueError("Nutzung: optml preset rename <Name|ID> <NeuerName>")
        old_id = args[1]
        new_name = " ".join(args[2:]).strip()
        entry = rename_user_preset(old_id, new_name)
        print(f"[OK] Preset umbenannt zu '{entry['name']}' ({entry['id']}).")
        return 0

    if sub in ("delete", "rm", "remove"):
        if len(args) < 2:
            raise ValueError("Nutzung: optml preset delete <Name|ID>")
        ident = " ".join(args[1:]).strip()
        removed = delete_user_preset(ident)
        print(f"[OK] Preset '{removed['name']}' ({removed['id']}) gelöscht.")
        return 0

    load_args = args[1:] if sub == "load" else args
    persist = True
    filtered: list[str] = []
    for a in load_args:
        if a == "--temp":
            persist = False
        else:
            filtered.append(a)
    ident = " ".join(filtered).strip()
    if not ident:
        raise ValueError("Nutzung: optml preset [load] [--temp] <Name|ID> | save [Name] | rename <Alt> <Neu> | delete <Name|ID>")

    entry = find_user_preset(ident)
    if entry is None:
        raise ValueError(f"Gespeichertes Preset '{ident}' nicht gefunden. Siehe 'optml preset list'.")
    cfg = dict(entry["config"])
    warnings = apply_config(cfg, force_od_reset=True)
    if persist:
        save_config(cfg)
        write_unclean_count(0)
        LAST_SAFE_REASON_PATH.unlink(missing_ok=True)
        print(f"[OK] Preset '{entry['name']}' sofort angewendet und PERSISTENT gespeichert.")
    else:
        print(f"[OK] Preset '{entry['name']}' TEMPORÄR angewendet.")
    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)
    return 0


def cmd_reset() -> int:
    cfg = stock_config()
    warnings = apply_config(cfg, force_od_reset=True)
    save_config(cfg)
    write_unclean_count(0)
    LAST_SAFE_REASON_PATH.unlink(missing_ok=True)
    for trig in SAFE_MODE_TRIGGERS:
        trig.unlink(missing_ok=True)
    print("[OK] Alle GPU-, CPU-, Lüfter- und Kernel-Optionen auf sichere Werkseinstellungen (Stock) zurückgesetzt.")
    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)
    return 0


def cmd_apply(boot_mode: bool = False) -> int:
    ensure_dirs()
    if boot_mode:
        # 1. Check external safe-mode trigger files
        for trig in SAFE_MODE_TRIGGERS:
            if trig.exists():
                reason = f"Safe-Mode-Datei erkannt ({trig}) am {time.strftime('%Y-%m-%d %H:%M:%S')}"
                if CONFIG_PATH.exists():
                    shutil.copy2(CONFIG_PATH, FAILED_CONFIG_PATH)
                save_config(stock_config())
                write_unclean_count(0)
                LAST_SAFE_REASON_PATH.write_text(reason + "\n", encoding="utf-8")
                trig.unlink(missing_ok=True)
                apply_config(stock_config(), force_od_reset=True)
                print(f"[SAFE-MODE] {reason} -> Auf Stock zurückgesetzt.")
                return 0

        # 2. Check boot-crash loop counter
        unclean = read_unclean_count()
        if unclean >= 2:
            reason = f"Automatischer Rollback nach {unclean} abgebrochenen Starts am {time.strftime('%Y-%m-%d %H:%M:%S')} (Backup: {FAILED_CONFIG_PATH})"
            if CONFIG_PATH.exists():
                shutil.copy2(CONFIG_PATH, FAILED_CONFIG_PATH)
            save_config(stock_config())
            write_unclean_count(0)
            LAST_SAFE_REASON_PATH.write_text(reason + "\n", encoding="utf-8")
            apply_config(stock_config(), force_od_reset=True)
            print(f"[SAFE-MODE] {reason}")
            return 0

        cfg = load_config()
        if cfg != stock_config():
            write_unclean_count(unclean + 1)
        warnings = apply_config(cfg, force_od_reset=False)
        for w in warnings:
            print(f"[WARN] {w}", file=sys.stderr)
        return 0

    cfg = load_config()
    warnings = apply_config(cfg, force_od_reset=False)
    print("[OK] Gespeicherte Konfiguration erneut angewendet.")
    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)
    return 0


def cmd_mark_stable() -> int:
    write_unclean_count(0)
    return 0


BOOT_FLAG_SPECS: dict[str, tuple[str, str, str]] = {
    "overdrive": (
        "amdgpu.ppfeaturemask=0xfff7ffff",
        r"\s*amdgpu\.ppfeaturemask=0x[0-9a-fA-F]+",
        "GPU OverDrive Kernel Unlock",
    ),
    "srso": (
        "spec_rstack_overflow=off",
        r"\s*spec_rstack_overflow=\S+",
        "Zen 4 SRSO Safe-RET Bypass",
    ),
    "hdmi-frl": (
        "amdgpu.dcfeaturemask=0x402",
        r"\s*amdgpu\.dcfeaturemask=(?:0x[0-9a-fA-F]+|\d+)",
        "HDMI 2.1 FRL High-Refresh Unlock (DC_HDMI_FRL_MASK)",
    ),
}


def cmd_boot_flag(flag_key: str, action: str) -> int:
    import re as _re

    if flag_key not in BOOT_FLAG_SPECS:
        raise ValueError(f"Unbekanntes Boot-Flag '{flag_key}'.")
    token, strip_re, label = BOOT_FLAG_SPECS[flag_key]
    grub_file = Path("/etc/default/grub")
    stock_bak = Path("/etc/default/grub.optml-stock")
    efi_grub = Path("/efi/EFI/steamos/grub.cfg")
    efi_bak = Path("/efi/EFI/steamos/grub.cfg.optml-stock")

    txt = grub_file.read_text(encoding="utf-8")
    boot_info, gpu_base = get_boot_flags_state(gpu_dev_path())

    if action == "status":
        if flag_key == "overdrive":
            active, in_grub = gpu_base["od_active"], gpu_base["grub_od_enabled"]
            extra = f" (ppfeaturemask={gpu_base['ppfeaturemask']})"
        elif flag_key == "srso":
            active, in_grub = boot_info["srso_off_active"], boot_info["grub_srso_off"]
            extra = ""
        else:
            active, in_grub = boot_info["hdmi_frl_active"], boot_info["grub_hdmi_frl"]
            extra = f" (dcfeaturemask={boot_info['dcfeaturemask']})"
        print(f"{label}: Kernel={'AKTIV' if active else 'INAKTIV'}{extra} | GRUB={'ja' if in_grub else 'nein'}")
        return 0

    if action not in ("enable", "disable"):
        raise ValueError(f"Nutzung: optml {flag_key}-boot <status|enable|disable>")

    if not stock_bak.exists():
        shutil.copy2(grub_file, stock_bak)
    if efi_grub.exists() and not efi_bak.exists():
        shutil.copy2(efi_grub, efi_bak)

    cleaned = _re.sub(strip_re, "", txt)
    if action == "enable":
        if token in txt:
            print(f"[OK] {token} ist bereits in /etc/default/grub eingetragen.")
            return 0
        updated = cleaned.replace(
            'GRUB_CMDLINE_LINUX_DEFAULT="',
            f'GRUB_CMDLINE_LINUX_DEFAULT="{token} ',
            1,
        )
        grub_file.write_text(updated, encoding="utf-8")
        subprocess.run(["update-grub"], check=True)
        print(f"[OK] {token} in GRUB aktiviert (Neustart erforderlich).")
        return 0

    if cleaned != txt:
        grub_file.write_text(cleaned, encoding="utf-8")
        subprocess.run(["update-grub"], check=True)
    print(f"[OK] {token} aus GRUB entfernt (nach Neustart wieder Werkseinstellung).")
    return 0


def cmd_overdrive_boot(action: str) -> int:
    return cmd_boot_flag("overdrive", action)


def cmd_srso_boot(action: str) -> int:
    return cmd_boot_flag("srso", action)


def cmd_hdmi_frl_boot(action: str) -> int:
    return cmd_boot_flag("hdmi-frl", action)


def print_help() -> None:
    print(
        """optml - Persistent Performance & Tuning CLI for Valve Steam Machine ("Fremont")

Commands:
  optml status [--json] [--no-telemetry] Show hardware status, active limits & persistent overrides
  optml options                          List all tunable parameters, allowed ranges & saved presets
  optml set [--temp] <key=val> [...]     Apply option(s) immediately & save persistently (--temp = until reboot)
  optml preset list                      List user-saved custom presets
  optml preset save [name]               Save current active config as a custom preset (optional name)
  optml preset [load] [--temp] <name|id> Load & apply a saved custom preset
  optml preset rename <name|id> <new>    Rename a saved custom preset
  optml preset delete <name|id>          Delete a saved custom preset
  optml reset                            IMMEDIATE full reset of active options to factory stock (keeps saved presets)
  optml apply [--boot]                   Re-apply saved /etc/optml/config.json
  optml overdrive-boot <status|enable|disable>
                                         Manage kernel boot arg amdgpu.ppfeaturemask=0xfff7ffff [Reboot Required]
  optml hdmi-frl-boot <status|enable|disable>
                                         Unlock native HDMI 2.1 FRL + DSC (>60Hz up to 360Hz) via amdgpu.dcfeaturemask=0x402 [Reboot Required]
  optml srso-boot <status|enable|disable>
                                         Manage Zen 4 SRSO Safe-RET bypass spec_rstack_overflow=off [Reboot Required]
  optml game-upscaler list               Show remembered per-game upscaler settings
  optml game-upscaler set <appid> [--name <title>] <key=val> [...]
                                         Set remembered upscaler option(s) for a specific Steam AppID
  optml game-upscaler reset <appid>      Reset a game's upscaler options back to default
  optml ge-proton <status|install>       Check installed Proton runtimes or download/update latest GE-Proton (x86_64)

Fail-Safe Recovery (if an aggressive UV/OC causes instability):
  1. Automatic: If boot fails twice within 45s uptime, the Boot-Crash-Guard automatically rolls back to stock.
  2. Via SteamOS QAM Overlay (Ctrl+Shift+Tab / Guide + A -> OPTML Tuning) or CLI: 'optml reset'
  3. Via File Trigger: Create empty '/home/deck/OPTML_SAFE_MODE' or '/efi/OPTML_SAFE_MODE' -> next boot resets to stock.
"""
    )


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in ("-h", "--help", "help"):
        print_help()
        return 0
    cmd = argv[1]
    try:
        if cmd == "status":
            return cmd_status(
                as_json="--json" in argv[2:],
                include_telemetry="--no-telemetry" not in argv[2:],
            )
        if cmd == "options":
            return cmd_options()
        if cmd == "set":
            return cmd_set(argv[2:])
        if cmd == "preset":
            return cmd_preset(argv[2:])
        if cmd == "reset":
            return cmd_reset()
        if cmd == "apply":
            return cmd_apply(boot_mode="--boot" in argv[2:])
        if cmd == "mark-stable":
            return cmd_mark_stable()
        if cmd in ("overdrive-boot", "srso-boot", "hdmi-frl-boot"):
            if len(argv) != 3:
                raise ValueError(f"Nutzung: optml {cmd} <status|enable|disable>")
            return cmd_boot_flag(cmd[:-5], argv[2])
        if cmd == "game-upscaler":
            sub = argv[2] if len(argv) >= 3 else "list"
            if sub == "list":
                games = load_game_upscalers()
                if not games:
                    print("Keine spielspezifischen Upscaler-Abweichungen gespeichert.")
                else:
                    for aid, entry in games.items():
                        label = f"{entry['name']} ({aid})" if entry.get("name") else aid
                        print(f"- {label}: {entry['settings']}")
                return 0
            if sub == "reset" and len(argv) == 4:
                reset_game_upscaler(argv[3])
                print(f"[OK] Upscaler-Einstellungen für '{argv[3]}' zurückgesetzt.")
                return 0
            if sub == "set" and len(argv) >= 5:
                aid = argv[3]
                rest = argv[4:]
                gname = ""
                updates: dict[str, Any] = {}
                i = 0
                while i < len(rest):
                    if rest[i] == "--name" and i + 1 < len(rest):
                        gname = rest[i + 1]
                        i += 2
                    elif "=" in rest[i]:
                        k, v = rest[i].split("=", 1)
                        updates[k.strip()] = v.strip()
                        i += 1
                    else:
                        raise ValueError(f"Ungültiges Argument '{rest[i]}' (erwartet key=val).")
                res_cfg = set_game_upscaler(aid, updates, game_name=gname)
                print(f"[OK] Upscaler-Einstellungen für AppID {aid} gespeichert: {res_cfg}")
                return 0
            raise ValueError("Nutzung: optml game-upscaler <list | set <appid> [--name <title>] key=val ... | reset <appid>>")
        if cmd == "ge-proton":
            sub = argv[2] if len(argv) >= 3 else "status"
            if sub == "status":
                info = get_proton_runtime_info()
                print("Installierte Proton-Runtimes:", ", ".join(info["installed_protons"]) or "(keine)")
                return 0
            if sub == "install":
                res = install_latest_ge_proton()
                if res["already_present"]:
                    print(f"[OK] {res['installed']} ist bereits installiert.")
                else:
                    print(f"[OK] {res['installed']} heruntergeladen, SHA-512 geprüft und installiert (Steam einmal neu starten zur Auswahl).")
                return 0
            raise ValueError("Nutzung: optml ge-proton <status|install>")
        raise ValueError(f"Unbekannter Befehl '{cmd}'. Hilfe mit 'optml --help'.")
    except Exception as exc:
        print(f"[FEHLER] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

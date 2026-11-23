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
FAILED_CONFIG_PATH = ETC_DIR / "config.failed.json"
UNCLEAN_COUNT_PATH = STATE_DIR / "unclean_boots"
LAST_SAFE_REASON_PATH = STATE_DIR / "last_safe_mode_reason"
SAFE_MODE_TRIGGERS = [Path("/home/deck/OPTML_SAFE_MODE"), Path("/efi/OPTML_SAFE_MODE")]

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
    # System, Power Saving, SSD Lifespan & Unified Cooling Fan
    "fan.system_rpm": ("str_int_or_auto", "auto", (500, 1800), "Unified cooling fan ('auto'=jupiter-fan-control or manual 500..1800 RPM)"),
    "sys.pcie_aspm": ("enum", "default", ("default", "performance", "powersave", "powersupersave"), "PCIe Gen4 Active State Power Management link policy"),
    "sys.nmi_watchdog": ("int", 1, (0, 1), "Kernel PMU NMI watchdog (0 = lower latency & deeper CPU sleep, 1 = stock)"),
    "sys.thp": ("enum", "always", ("always", "madvise", "never"), "Transparent Huge Pages mode"),
    "sys.swappiness": ("int", 60, (0, 200), "Kernel vm.swappiness (0..200, stock 60; 15..20 keeps game data in RAM)"),
    "sys.split_lock_mitigate": ("int", 0, (0, 1), "Kernel split_lock_mitigate (0 = best gaming latency, 1 = enabled)"),
    "ssd.wear_guard": ("bool", False, None, "SSD lifespan guard: enables noatime on /home & /var + weekly NVMe fstrim.timer"),
    "ssd.ram_logs": ("bool", False, None, "Keep system & fan logs in RAM tmpfs (/run) instead of continuous /var/log SSD writes"),
    "ssd.writeback_s": ("int", 5, (5, 60), "RAM dirty writeback interval in s (5..60, stock 5; 15s coalesces small SSD writes)"),
}

PRESETS: dict[str, dict[str, Any]] = {
    "stock": {k: v[1] for k, v in SCHEMA.items()},
    "balanced-uv": {
        **{k: v[1] for k, v in SCHEMA.items()},
        "gpu.vddgfx_offset_mv": -25,
        "gpu.mclk_max_mhz": 1175,
        "gpu.power_profile": "3d_fullscreen",
        "cpu.stapm_limit_w": 30,
        "cpu.slow_limit_w": 43,
        "cpu.fast_limit_w": 53,
        "cpu.stapm_time_s": "600",
        "cpu.epp": "performance",
        "cpu.scx_scheduler": "autopilot",
        "cpu.hybrid_pin_background": True,
        "sys.nmi_watchdog": 0,
        "sys.swappiness": 20,
        "ssd.wear_guard": True,
        "ssd.writeback_s": 15,
    },
    "max-perf": {
        **{k: v[1] for k, v in SCHEMA.items()},
        "gpu.vddgfx_offset_mv": -35,
        "gpu.sclk_max_mhz": 2525,
        "gpu.mclk_max_mhz": 1200,
        "gpu.power_cap_w": 110,
        "gpu.power_profile": "3d_fullscreen",
        "cpu.stapm_limit_w": 30,
        "cpu.slow_limit_w": 43,
        "cpu.fast_limit_w": 53,
        "cpu.stapm_time_s": "1800",
        "cpu.slow_time_s": "60",
        "cpu.smu_perf_mode": "max_performance",
        "cpu.epp": "performance",
        "cpu.scx_scheduler": "performance",
        "cpu.hybrid_pin_background": True,
        "sys.pcie_aspm": "performance",
        "sys.nmi_watchdog": 0,
        "sys.swappiness": 15,
        "ssd.wear_guard": True,
        "ssd.writeback_s": 15,
    },
    "quiet-eff": {
        **{k: v[1] for k, v in SCHEMA.items()},
        "gpu.vddgfx_offset_mv": -30,
        "gpu.sclk_max_mhz": 2150,
        "gpu.mclk_max_mhz": 1175,
        "gpu.power_cap_w": 85,
        "gpu.power_profile": "3d_fullscreen",
        "cpu.stapm_limit_w": 22,
        "cpu.slow_limit_w": 28,
        "cpu.fast_limit_w": 35,
        "cpu.zen4_max_khz": 4300000,
        "cpu.smu_perf_mode": "power_saving",
        "cpu.epp": "dynamic",
        "cpu.scx_scheduler": "balanced",
        "cpu.hybrid_pin_background": True,
        "sys.pcie_aspm": "powersave",
        "sys.nmi_watchdog": 0,
        "sys.swappiness": 20,
        "ssd.wear_guard": True,
        "ssd.ram_logs": True,
        "ssd.writeback_s": 15,
    },
    "ultra-eco": {
        **{k: v[1] for k, v in SCHEMA.items()},
        "gpu.vddgfx_offset_mv": -35,
        "gpu.sclk_max_mhz": 1700,
        "gpu.power_cap_w": 60,
        "gpu.power_profile": "power_saving",
        "cpu.stapm_limit_w": 15,
        "cpu.slow_limit_w": 18,
        "cpu.fast_limit_w": 22,
        "cpu.boost": False,
        "cpu.smu_perf_mode": "power_saving",
        "cpu.epp": "power",
        "cpu.scx_scheduler": "powersave",
        "cpu.hybrid_pin_background": True,
        "sys.pcie_aspm": "powersupersave",
        "sys.nmi_watchdog": 0,
        "sys.swappiness": 25,
        "ssd.wear_guard": True,
        "ssd.ram_logs": True,
        "ssd.writeback_s": 30,
    },
}


def stock_config() -> dict[str, Any]:
    return dict(PRESETS["stock"])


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


def parse_value(key: str, raw: Any) -> Any:
    if key not in SCHEMA:
        raise ValueError(f"Unbekannte Option '{key}'. Siehe 'optml options'.")
    kind, _, bounds, _ = SCHEMA[key]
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
    ]:
        if sysctl_p.exists() and _read_str(sysctl_p) != val:
            try:
                _write_str(sysctl_p, val)
            except OSError as exc:
                warnings.append(f"Sysctl {sysctl_p.name} error: {exc}")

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


def get_full_state() -> dict[str, Any]:
    import re as _re

    ensure_dirs()
    cfg = load_config()
    gdev = gpu_dev_path()
    ghw = gpu_hwmon_path()
    sfan = sys_fan_hwmon_path()
    pm = read_cpu_pm_table()
    _, zen4_cpus, zen4c_cpus = classify_hybrid_cpus()

    ppmask = _read_str(Path("/sys/module/amdgpu/parameters/ppfeaturemask"), "unknown")
    od_enabled = (gdev / "pp_od_clk_voltage").exists()
    grub_txt = _read_str(Path("/etc/default/grub"))
    grub_od_enabled = "amdgpu.ppfeaturemask=" in grub_txt

    gpu_tel: dict[str, Any] = {
        "od_active": od_enabled,
        "ppfeaturemask": ppmask,
        "grub_od_enabled": grub_od_enabled,
        "reboot_required_for_od": grub_od_enabled != od_enabled,
        "dpm_level": _read_str(gdev / "power_dpm_force_performance_level"),
    }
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
        "presets": list(PRESETS.keys()),
        "unclean_boots": read_unclean_count(),
        "last_safe_reason": _read_str(LAST_SAFE_REASON_PATH) if LAST_SAFE_REASON_PATH.exists() else None,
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


def cmd_status(as_json: bool = False) -> int:
    if as_json:
        print(json.dumps(get_full_state(), indent=2))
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
    print("\nVerfügbare Presets ('optml preset <name>'):")
    for pname, pvals in PRESETS.items():
        changes = ", ".join(f"{k}={v}" for k, v in pvals.items() if v != SCHEMA[k][1]) or "Alle Werte auf Werkseinstellung"
        print(f"  - {pname:14s}: {changes}")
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
    persist = True
    names = []
    for a in args:
        if a == "--temp":
            persist = False
        else:
            names.append(a)
    if len(names) != 1 or names[0] not in PRESETS:
        raise ValueError(f"Nutzung: optml preset [--temp] <{'|'.join(PRESETS.keys())}>")
    pname = names[0]
    cfg = dict(PRESETS[pname])
    warnings = apply_config(cfg, force_od_reset=True)
    if persist:
        save_config(cfg)
        write_unclean_count(0)
        LAST_SAFE_REASON_PATH.unlink(missing_ok=True)
        print(f"[OK] Preset '{pname}' sofort angewendet und PERSISTENT gespeichert.")
    else:
        print(f"[OK] Preset '{pname}' TEMPORÄR angewendet.")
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


def cmd_overdrive_boot(action: str) -> int:
    grub_file = Path("/etc/default/grub")
    txt = grub_file.read_text(encoding="utf-8")
    ppmask = _read_str(Path("/sys/module/amdgpu/parameters/ppfeaturemask"), "unknown")
    if action == "status":
        in_grub = "amdgpu.ppfeaturemask=" in txt
        print(f"Aktiver Kernel ppfeaturemask : {ppmask}")
        print(f"In /etc/default/grub aktiv   : {'ja' if in_grub else 'nein'}")
        return 0
    if action == "enable":
        if "amdgpu.ppfeaturemask=" not in txt:
            txt = txt.replace(
                'GRUB_CMDLINE_LINUX_DEFAULT="',
                'GRUB_CMDLINE_LINUX_DEFAULT="amdgpu.ppfeaturemask=0xfff7ffff ',
                1,
            )
            grub_file.write_text(txt, encoding="utf-8")
            subprocess.run(["update-grub"], check=True)
            print("[OK] amdgpu.ppfeaturemask=0xfff7ffff in GRUB aktiviert (Neustart erforderlich, falls noch nicht aktiv).")
        else:
            print("[OK] amdgpu.ppfeaturemask ist bereits in /etc/default/grub eingetragen.")
        return 0
    if action == "disable":
        import re
        new_txt = re.sub(r"\s*amdgpu\.ppfeaturemask=0x[0-9a-fA-F]+", "", txt)
        grub_file.write_text(new_txt, encoding="utf-8")
        subprocess.run(["update-grub"], check=True)
        print("[OK] amdgpu.ppfeaturemask aus GRUB entfernt. Nach Neustart gilt wieder Stock (0xfff7bfff).")
        return 0
    raise ValueError("Nutzung: optml overdrive-boot <status|enable|disable>")


def print_help() -> None:
    print(
        """optml - Persistent Performance & Tuning CLI for Valve Steam Machine ("Fremont")

Commands:
  optml status [--json]                  Show live telemetry, active limits & persistent overrides
  optml options                          List all tunable parameters, allowed ranges & presets
  optml set [--temp] <key=val> [...]     Apply option(s) immediately & save persistently (--temp = until reboot)
  optml preset [--temp] <name>           Apply & save preset (stock | balanced-uv | max-perf | quiet-eff)
  optml reset                            IMMEDIATE full reset of all options to safe factory stock defaults
  optml apply [--boot]                   Re-apply saved /etc/optml/config.json
  optml overdrive-boot <status|enable|disable>
                                         Manage kernel boot arg amdgpu.ppfeaturemask=0xfff7ffff [Reboot Required]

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
            return cmd_status(as_json="--json" in argv[2:])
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
        if cmd == "overdrive-boot":
            if len(argv) != 3:
                raise ValueError("Nutzung: optml overdrive-boot <status|enable|disable>")
            return cmd_overdrive_boot(argv[2])
        raise ValueError(f"Unbekannter Befehl '{cmd}'. Hilfe mit 'optml --help'.")
    except Exception as exc:
        print(f"[FEHLER] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

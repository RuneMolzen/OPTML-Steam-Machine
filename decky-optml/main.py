"""OPTML Tuning — Decky backend & systemd fail-safe engine for Valve Steam Machine ('Fremont')."""
from __future__ import annotations

import asyncio, glob, hashlib, json, os, pwd, re, shutil, ssl, struct, subprocess, sys, tarfile, time, urllib.request
from pathlib import Path
from typing import Any

ETC = Path("/etc/optml")
STATE = ETC / "state"
CONFIG_PATH, PRESETS_PATH, UPSCALERS_PATH, FAILED_PATH = ETC / "config.json", ETC / "presets.json", ETC / "game_upscalers.json", ETC / "config.failed.json"
UNCLEAN_PATH, SAFE_REASON_PATH = STATE / "unclean_boots", STATE / "last_safe_mode_reason"
TRIM_STATE = Path("/run/optml-trimmed-services.json")
SAFE_TRIGGERS = (Path("/home/deck/OPTML_SAFE_MODE"), Path("/efi/OPTML_SAFE_MODE"))
TRIM_SERVICES = ("gpu-trace.service", "steamos-log-submitter.service", "steamos-devkit-service.service", "cups.service")
MP1_BOX = (0x03B10528, 0x03B10578, 0x03B10998)
HOOK_MARKER = "# OPTML_MANAGED_USER_SETTINGS = 1"

GPU_PROFILES = {"default": 0, "3d_fullscreen": 1, "power_saving": 2, "video": 3, "vr": 4, "compute": 5, "custom": 6, "window_3d": 7}
GPU_CUSTOM_ROWS = ("6 0 0 3 0 1 4 0 800", "6 1 0 2 0 1 4 0 500")
BG_PROCS = {
    "steamwebhelper", "PluginLoader", "pipewire", "pipewire-pulse", "wireplumber", "NetworkManager",
    "wpa_supplicant", "bluetoothd", "systemd-journald", "udisksd", "polkitd", "avahi-daemon",
    "sshd", "gpu-trace", "cupsd", "fwupd", "steamos-log-submitter", "dmemcg-booster",
}
BG_SYS_UNITS = (
    "plugin_loader.service", "NetworkManager.service", "bluetooth.service",
    "systemd-journald.service", "avahi-daemon.service", "sshd.service", "udisks2.service", "polkit.service",
)
BG_USR_UNITS = ("pipewire.service", "pipewire-pulse.service", "wireplumber.service")
BOOT_FLAGS = {
    "overdrive": ("amdgpu.ppfeaturemask=0xfff7ffff", r"\s*amdgpu\.ppfeaturemask=0x[0-9a-fA-F]+"),
    "srso": ("spec_rstack_overflow=off", r"\s*spec_rstack_overflow=\S+"),
    "mitigations": ("mitigations=off", r"\s*mitigations=\S+"),
    "hdmi-frl": ("amdgpu.dcfeaturemask=0x402", r"\s*amdgpu\.dcfeaturemask=(?:0x[0-9a-fA-F]+|\d+)"),
}

SCHEMA: dict[str, tuple[str, Any, Any]] = {
    "gpu.vddgfx_offset_mv": ("int", 0, (-100, 0)),
    "gpu.sclk_min_mhz": ("int", 255, (255, 2550)),
    "gpu.sclk_max_mhz": ("int", 2450, (500, 2550)),
    "gpu.mclk_max_mhz": ("int", 1125, (456, 1200)),
    "gpu.power_cap_w": ("int", 110, (55, 110)),
    "gpu.power_profile": ("enum", "default", tuple(GPU_PROFILES)),
    "gpu.dpm_level": ("enum", "auto", ("auto", "high", "low")),
    "cpu.stapm_limit_w": ("int", 28, (10, 30)),
    "cpu.slow_limit_w": ("int", 41, (10, 43)),
    "cpu.fast_limit_w": ("int", 51, (15, 53)),
    "cpu.stapm_time_s": ("auto_int", "auto", (10, 3600)),
    "cpu.slow_time_s": ("auto_int", "auto", (1, 300)),
    "cpu.tdc_limit_a": ("int", 54, (20, 75)),
    "cpu.edc_limit_a": ("int", 105, (35, 130)),
    "cpu.thm_limit_c": ("int", 100, (65, 100)),
    "cpu.smu_perf_mode": ("enum", "auto", ("auto", "max_performance", "power_saving")),
    "cpu.epp": ("enum", "balance_performance", ("performance", "balance_performance", "dynamic", "balance_power", "power")),
    "cpu.scx_scheduler": ("enum", "off", ("off", "autopilot", "performance", "balanced", "powersave")),
    "cpu.scx_low_latency": ("bool", False, None),
    "cpu.boost": ("bool", True, None),
    "cpu.zen4_max_khz": ("int", 4863535, (421838, 4863535)),
    "cpu.zen4c_max_khz": ("int", 4863535, (421838, 4863535)),
    "cpu.hybrid_pin_background": ("bool", False, None),
    "cpu.irq_pin_zen4c": ("bool", False, None),
    "cpu.disable_c3": ("bool", False, None),
    "sys.pcie_aspm": ("enum", "default", ("default", "performance", "powersave", "powersupersave")),
    "sys.pcie_mrrs_4096": ("bool", False, None),
    "sys.nmi_watchdog": ("int", 1, (0, 1)),
    "sys.thp": ("enum", "always", ("always", "madvise", "never")),
    "sys.swappiness": ("int", 60, (0, 200)),
    "sys.mem_latency_tune": ("bool", False, None),
    "sys.net_bbr": ("bool", False, None),
    "sys.trim_bg_services": ("bool", False, None),
    "sys.cpu_power_sensor_fix": ("bool", True, None),
    "sys.split_lock_mitigate": ("int", 0, (0, 1)),
    "ssd.wear_guard": ("bool", False, None),
    "ssd.ram_logs": ("bool", False, None),
    "ssd.nvme_low_latency": ("bool", False, None),
    "ssd.writeback_s": ("int", 5, (5, 60)),
    "proton.vkd3d_8gb_vram": ("bool", False, None),
    "proton.radv_nircache": ("bool", False, None),
    "proton.radv_transfer_queue": ("bool", False, None),
    "proton.shader_cache_gb": ("enum", "default", ("default", "4g", "10g", "20g")),
    "proton.mesa_anti_lag": ("enum", "auto", ("auto", "force_on", "force_off")),
    "proton.ntsync": ("bool", False, None),
    "proton.wayland": ("bool", False, None),
    "proton.wayland_hdr": ("bool", False, None),
    "proton.dxvk_frame_pace": ("enum", "off", ("off", "low_latency", "30", "40", "60", "120")),
}

UPSCALER_SCHEMA: dict[str, tuple[str, Any, Any]] = {
    "fsr4_rdna3": ("bool", False, None),
    "fsr4_hud": ("bool", False, None),
    "upscaler_dll_upgrade": ("bool", False, None),
    "dlss_nvapi": ("bool", False, None),
    "force_render_res": ("enum", "native", ("native", "2560x1440", "2560x1080", "1920x1080", "1600x900", "1280x720")),
    "gamescope_upscaler": ("enum", "default", ("default", "fsr", "nis", "sgsr", "nearest")),
    "gamescope_sharpness": ("int", 5, (0, 20)),
    "cas_sharpen": ("int", 0, (0, 100)),
}

PROTON_HOOK_BODY = """
import importlib.util as _ilu, json as _json, os as _os, subprocess as _sp
from pathlib import Path as _Path
user_settings = {}
_bak = _Path(__file__).with_name("user_settings.optml-stock.py")
if _bak.is_file():
    try:
        _sp_b = _ilu.spec_from_file_location("_optml_stock", str(_bak))
        if _sp_b and _sp_b.loader:
            _m = _ilu.module_from_spec(_sp_b); _sp_b.loader.exec_module(_m)
            user_settings.update(getattr(_m, "user_settings", {}))
    except Exception: pass
_eff = dict(_optml_global_env)
_aid = (_os.environ.get("SteamAppId") or _os.environ.get("SteamGameId") or "").strip()
_fres = "native"
_gu = next((_p for _p in (_Path(_os.path.expanduser("~")) / ".config/optml/game_upscalers.json", _Path("/etc/optml/game_upscalers.json")) if _p.is_file()), None)
if _gu is not None:
    try:
        _g = _json.loads(_gu.read_text("utf-8")).get("games", {})
        _gs = ((_g.get(_aid) if (_aid and _aid != "0" and _aid in _g) else _g.get("_default")) or {}).get("settings") or {}
        _fres = str(_gs.get("force_render_res") or "native")
        if _gs.get("fsr4_rdna3"):
            _eff.update({"PROTON_FSR4_UPGRADE": "1", "PROTON_FSR4_RDNA3_UPGRADE": "1", "DXIL_SPIRV_CONFIG": "wmma_rdna3_workaround", "DISABLE_LAYER_MESA_ANTI_LAG": "1"})
            _eff.pop("ENABLE_LAYER_MESA_ANTI_LAG", None)
            if _gs.get("fsr4_hud"): _eff.update({"PROTON_FSR4_INDICATOR": "1", "FSR4_WATERMARK": "1"})
        if _gs.get("upscaler_dll_upgrade"): _eff.update({"PROTON_FSR3_UPGRADE": "1", "PROTON_XESS_UPGRADE": "1"})
        if _gs.get("dlss_nvapi"): _eff.update({"PROTON_FORCE_NVAPI": "1", "DXVK_ENABLE_NVAPI": "1", "DXVK_NVAPI_ALLOW_OTHER_DRIVERS": "1", "PROTON_DLSS_UPGRADE": "1"})
        _cas = int(_gs.get("cas_sharpen") or 0)
        if _cas > 0:
            _cd = _Path(_os.path.expanduser("~")) / ".cache" / "optml-vkbasalt"; _cd.mkdir(parents=True, exist_ok=True)
            _cf = _cd / f"vkBasalt_{_aid or 'default'}.conf"
            _cf.write_text(f"effects = cas\\ncasSharpness = {max(0.05, min(1.0, round(_cas / 100.0, 2))):.2f}\\ntoggleKey = Home\\nenableOnLaunch = True\\n", "utf-8")
            _eff.update({"ENABLE_VKBASALT": "1", "VKBASALT_CONFIG_FILE": str(_cf)})
        _flt = _gs.get("gamescope_upscaler", "default")
        _gctl = next((_p for _p in ("/usr/bin/gamescopectl", "/run/host/usr/bin/gamescopectl") if _Path(_p).is_file()), None)
        if _gctl and _flt != "default":
            _ge = {**_os.environ, "XDG_RUNTIME_DIR": _os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{_os.getuid()}"), "WAYLAND_DISPLAY": "gamescope-0"}
            _sp.Popen([_gctl, "scaling_filter", _flt], env=_ge, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
            if _flt in ("fsr", "nis", "sgsr"):
                _sp.Popen([_gctl, "scaling_sharpness", str(int(_gs.get("gamescope_sharpness", 5)))], env=_ge, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    except Exception: pass
if _eff.get("ENABLE_LAYER_MESA_ANTI_LAG") == "1":
    _eff.setdefault("DXVK_LATENCY_SLEEP", "1"); _eff.setdefault("VKD3D_SWAPCHAIN_LATENCY_FRAMES", "1")
user_settings.update(_eff)
for _k, _v in _eff.items(): _os.environ.setdefault(_k, _v)
""".strip()


def _read(p: Path, default: str = "") -> str:
    try:
        return p.read_text("utf-8").strip()
    except OSError:
        return default


def _write(p: Path, val: str) -> None:
    p.write_text(f"{val}\n", "utf-8")


def _atomic_json(path: Path, obj: Any) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, indent=2) + "\n"
    if path.is_file() and _read(path) == data.strip():
        return
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def _run_q(cmd: list[str]) -> int:
    return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


def _deck_user() -> tuple[int, int, Path]:
    for name in ("deck", os.environ.get("SUDO_USER") or ""):
        if name:
            try:
                pw = pwd.getpwnam(name)
                return pw.pw_uid, pw.pw_gid, Path(pw.pw_dir)
            except KeyError:
                pass
    return 1000, 1000, Path("/home/deck")


def _parse(key: str, raw: Any, schema: dict[str, tuple[str, Any, Any]]) -> Any:
    if key not in schema:
        raise ValueError(f"Unknown option '{key}'")
    kind, _, bounds = schema[key]
    if kind == "bool":
        if isinstance(raw, bool):
            return raw
        sl = str(raw).strip().lower()
        if sl in ("1", "true", "yes", "on"):
            return True
        if sl in ("0", "false", "no", "off"):
            return False
        raise ValueError(f"Invalid boolean for {key}")
    s = str(raw).strip()
    if kind == "int":
        v = int(s, 10)
        if not (bounds[0] <= v <= bounds[1]):
            raise ValueError(f"{key}={v} out of range {bounds}")
        return v
    if kind == "enum":
        sl = s.lower()
        if sl not in bounds:
            raise ValueError(f"Invalid {key}='{raw}'")
        return sl
    if s.lower() == "auto":
        return "auto"
    v = int(s, 10)
    if not (bounds[0] <= v <= bounds[1]):
        raise ValueError(f"{key}={v} out of range {bounds}")
    return str(v)


def stock_config() -> dict[str, Any]:
    return {k: v[1] for k, v in SCHEMA.items()}


def normalize_config(raw: dict[str, Any] | None) -> dict[str, Any]:
    cfg = stock_config()
    for k, v in (raw or {}).items():
        if k in SCHEMA:
            try:
                cfg[k] = _parse(k, v, SCHEMA)
            except ValueError:
                pass
    if cfg["gpu.sclk_min_mhz"] > cfg["gpu.sclk_max_mhz"]:
        cfg["gpu.sclk_min_mhz"] = cfg["gpu.sclk_max_mhz"]
    return cfg


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.is_file():
        return stock_config()
    try:
        d = json.loads(CONFIG_PATH.read_text("utf-8"))
        return normalize_config(d) if isinstance(d, dict) else stock_config()
    except Exception:
        return stock_config()


def load_presets() -> list[dict[str, Any]]:
    if not PRESETS_PATH.is_file():
        return []
    try:
        raw = json.loads(PRESETS_PATH.read_text("utf-8"))
        items = raw.get("presets", []) if isinstance(raw, dict) else raw
        return [
            {"id": str(it.get("id") or f"p_{i}"), "name": str(it.get("name") or "").strip()[:48] or f"Preset {i + 1}", "config": normalize_config(it["config"])}
            for i, it in enumerate(items)
            if isinstance(it, dict) and isinstance(it.get("config"), dict)
        ]
    except Exception:
        return []


def _next_preset_name(presets: list[dict[str, Any]], exclude_id: str | None = None) -> str:
    used = {p["name"].lower() for p in presets if p["id"] != exclude_id}
    n = 1
    while f"preset {n}" in used:
        n += 1
    return f"Preset {n}"


def save_preset(cfg: dict[str, Any], name: str = "", preset_id: str | None = None) -> dict[str, Any]:
    presets, norm, clean = load_presets(), normalize_config(cfg), name.strip()[:48]
    if preset_id:
        for p in presets:
            if p["id"] == preset_id:
                if clean:
                    p["name"] = clean
                p["config"] = norm
                _atomic_json(PRESETS_PATH, {"presets": presets})
                return p
        raise ValueError(f"Preset '{preset_id}' not found")
    entry = {"id": f"p_{int(time.time() * 1000)}", "name": clean or _next_preset_name(presets), "config": norm}
    presets.append(entry)
    _atomic_json(PRESETS_PATH, {"presets": presets})
    return entry


def rename_preset(preset_id: str, new_name: str) -> dict[str, Any]:
    presets = load_presets()
    for p in presets:
        if p["id"] == preset_id:
            p["name"] = new_name.strip()[:48] or _next_preset_name(presets, preset_id)
            _atomic_json(PRESETS_PATH, {"presets": presets})
            return p
    raise ValueError(f"Preset '{preset_id}' not found")


def delete_preset(preset_id: str) -> None:
    _atomic_json(PRESETS_PATH, {"presets": [p for p in load_presets() if p["id"] != preset_id]})


def stock_upscaler() -> dict[str, Any]:
    return {k: v[1] for k, v in UPSCALER_SCHEMA.items()}


def normalize_upscaler(raw: dict[str, Any] | None) -> dict[str, Any]:
    cfg = stock_upscaler()
    for k, v in (raw or {}).items():
        if k in UPSCALER_SCHEMA:
            try:
                cfg[k] = _parse(k, v, UPSCALER_SCHEMA)
            except ValueError:
                pass
    return cfg


def _is_default_upscaler(cfg: dict[str, Any]) -> bool:
    for k, dv in stock_upscaler().items():
        if (k == "gamescope_sharpness" and cfg.get("gamescope_upscaler", "default") in ("default", "nearest")) or (k == "fsr4_hud" and not cfg.get("fsr4_rdna3")):
            continue
        if cfg.get(k, dv) != dv:
            return False
    return True


def load_game_upscalers() -> dict[str, dict[str, Any]]:
    if not UPSCALERS_PATH.is_file():
        return {}
    try:
        games = json.loads(UPSCALERS_PATH.read_text("utf-8")).get("games", {})
        out: dict[str, dict[str, Any]] = {}
        for aid, entry in (games.items() if isinstance(games, dict) else ()):
            if aid and isinstance(entry, dict):
                norm = normalize_upscaler(entry.get("settings"))
                if not (aid == "_default" and _is_default_upscaler(norm)):
                    out[str(aid)] = {"name": str(entry.get("name") or "")[:80], "settings": norm}
        return out
    except Exception:
        return {}


def _mirror_upscalers_home(cleaned: dict[str, dict[str, Any]]) -> None:
    """Mirror game_upscalers.json into ~/.config/optml/ so pressure-vessel Steam containers can read it."""
    try:
        uid, gid, home = _deck_user()
        dst = home / ".config" / "optml" / "game_upscalers.json"
        if cleaned:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.chown(home / ".config", uid, gid)
            os.chown(dst.parent, uid, gid)
            _atomic_json(dst, {"games": cleaned})
            os.chown(dst, uid, gid)
        else:
            dst.unlink(missing_ok=True)
    except OSError:
        pass


def save_game_upscalers(games: dict[str, dict[str, Any]]) -> None:
    cleaned = {
        k: {"name": str(v.get("name") or "")[:80], "settings": norm}
        for k, v in games.items()
        if k and not (k == "_default" and _is_default_upscaler(norm := normalize_upscaler(v.get("settings"))))
    }
    if cleaned:
        _atomic_json(UPSCALERS_PATH, {"games": cleaned})
    else:
        UPSCALERS_PATH.unlink(missing_ok=True)
    _mirror_upscalers_home(cleaned)


def _steam_roots() -> list[Path]:
    _, _, home = _deck_user()
    sr = home / ".local" / "share" / "Steam"
    roots = [sr]
    vdf = sr / "steamapps" / "libraryfolders.vdf"
    if vdf.is_file():
        for m in re.finditer(r'"path"\s+"([^"]+)"', _read(vdf)):
            if (p := Path(m.group(1))).exists() and p not in roots:
                roots.append(p)
    return roots


def detect_running_app() -> tuple[str | None, str]:
    for proc in glob.glob("/proc/[0-9]*"):
        p = Path(proc)
        if _read(p / "comm") == "reaper":
            try:
                cmd = (p / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", "ignore")
                if (m := re.search(r"AppId=(\d+)", cmd)) and m.group(1) != "0":
                    aid = m.group(1)
                    for r in _steam_roots():
                        acf = r / "steamapps" / f"appmanifest_{aid}.acf"
                        if acf.is_file() and (mn := re.search(r'"name"\s+"([^"]+)"', _read(acf))):
                            return aid, mn.group(1).strip()
                    return aid, ""
            except OSError:
                pass
    return None, ""


GS_FILTER_IDS = {"default": 0, "linear": 0, "nearest": 1, "fsr": 2, "nis": 3, "pixel": 4, "sgsr": 5}
GS_FILTER_NAMES = {0: "LINEAR", 1: "NEAREST", 2: "FSR", 3: "NIS", 4: "PIXEL", 5: "SGSR"}
PROTON_HOOK_KEYS = frozenset({"fsr4_rdna3", "fsr4_hud", "upscaler_dll_upgrade", "dlss_nvapi", "cas_sharpen", "force_render_res"})


def _deck_env(extra: dict[str, str] | None = None) -> list[str]:
    uid, _, _ = _deck_user()
    cmd = ["sudo", "-n", "-u", "deck", "env", f"XDG_RUNTIME_DIR=/run/user/{uid}"]
    for k, v in (extra or {}).items():
        cmd.append(f"{k}={v}")
    return cmd


def _read_gamescope_state() -> dict[str, Any]:
    """Read real Gamescope compositor state directly from DISPLAY=:0 X11 atoms."""
    out: dict[str, Any] = {"filter_id": None, "filter_name": "", "sharpness": None, "fsr_feedback": None, "refresh_hz": None}
    if not Path("/usr/bin/xprop").is_file():
        return out
    try:
        res = subprocess.run(
            [*_deck_env({"DISPLAY": ":0"}), "/usr/bin/xprop", "-root", "GAMESCOPE_NEW_SCALING_FILTER", "GAMESCOPE_FSR_SHARPNESS", "GAMESCOPE_FSR_FEEDBACK", "GAMESCOPE_DISPLAY_REFRESH_RATE_FEEDBACK"],
            capture_output=True, text=True, timeout=1.0,
        ).stdout
        for ln in res.splitlines():
            if m := re.match(r"^(GAMESCOPE_\w+)\(CARDINAL\)\s*=\s*(\d+)", ln.strip()):
                k, v = m.group(1), int(m.group(2))
                if k == "GAMESCOPE_NEW_SCALING_FILTER":
                    out["filter_id"], out["filter_name"] = v, GS_FILTER_NAMES.get(v, f"ID:{v}")
                elif k == "GAMESCOPE_FSR_SHARPNESS":
                    out["sharpness"] = v
                elif k == "GAMESCOPE_FSR_FEEDBACK":
                    out["fsr_feedback"] = v
                elif k == "GAMESCOPE_DISPLAY_REFRESH_RATE_FEEDBACK":
                    out["refresh_hz"] = v
    except Exception:
        pass
    return out


def apply_gamescope_live(gs_cfg: dict[str, Any] | None = None, apply_res: bool = False) -> None:
    uid, _, _ = _deck_user()
    rt = f"/run/user/{uid}"
    has_wl = Path(f"{rt}/gamescope-0").exists()
    has_xprop = Path("/usr/bin/xprop").is_file()
    if not has_wl and not has_xprop:
        return
    if gs_cfg is None:
        aid, _ = detect_running_app()
        saved = load_game_upscalers()
        gs_cfg = ((saved.get(aid) if (aid and aid in saved) else saved.get("_default")) or {}).get("settings") or {}
    flt = str(gs_cfg.get("gamescope_upscaler") or "default").lower()
    sharp = max(0, min(20, int(gs_cfg.get("gamescope_sharpness", 5))))
    fid = GS_FILTER_IDS.get(flt, 0)

    if has_xprop:
        xp = [*_deck_env({"DISPLAY": ":0"}), "/usr/bin/xprop", "-root"]
        _run_q([*xp, "-f", "GAMESCOPE_NEW_SCALING_FILTER", "32c", "-set", "GAMESCOPE_NEW_SCALING_FILTER", str(fid)])
        if flt in ("fsr", "nis", "sgsr"):
            _run_q([*xp, "-f", "GAMESCOPE_FSR_SHARPNESS", "32c", "-set", "GAMESCOPE_FSR_SHARPNESS", str(sharp)])
        if apply_res:
            fres = str(gs_cfg.get("force_render_res") or "native")
            target = (_xrandr_current(":0") or _drm_active_mode()) if fres == "native" else fres
            if m := re.fullmatch(r"(\d{3,5})x(\d{3,5})", target):
                _run_q([*xp, "-f", "GAMESCOPE_XWAYLAND_MODE_CONTROL", "32c", "-set", "GAMESCOPE_XWAYLAND_MODE_CONTROL", f"1, {m.group(1)}, {m.group(2)}, 1"])

    if has_wl and Path("/usr/bin/gamescopectl").is_file():
        pfx = [*_deck_env({"WAYLAND_DISPLAY": "gamescope-0"}), "/usr/bin/gamescopectl"]
        _run_q([*pfx, "scaling_filter", "linear" if flt == "default" else flt])
        if flt in ("fsr", "nis", "sgsr"):
            _run_q([*pfx, "scaling_sharpness", str(sharp)])


def set_game_upscaler(app_id: str, updates: dict[str, Any], game_name: str = "") -> None:
    aid = str(app_id).strip()
    if not aid or aid == "0":
        raise ValueError("Valid AppID or '_default' required")
    games = load_game_upscalers()
    had_any = bool(games)
    base = dict(games.get("_default", {}).get("settings") or stock_upscaler())
    merged = dict(games[aid]["settings"]) if aid in games else (stock_upscaler() if aid == "_default" else base)
    for k, v in updates.items():
        if k in UPSCALER_SCHEMA:
            merged[k] = _parse(k, v, UPSCALER_SCHEMA)
    norm = normalize_upscaler(merged)
    if aid == "_default" and _is_default_upscaler(norm):
        games.pop(aid, None)
    else:
        games[aid] = {"name": ("Global Default" if aid == "_default" else (game_name or games.get(aid, {}).get("name") or "")).strip()[:80], "settings": norm}
    save_game_upscalers(games)
    if (not had_any and bool(games)) or (had_any and not games) or any(k in PROTON_HOOK_KEYS for k in updates):
        apply_proton_settings(load_config())
    run_id, _ = detect_running_app()
    if aid == run_id or (aid == "_default" and (not run_id or run_id not in games)):
        apply_gamescope_live(norm, apply_res=("force_render_res" in updates))


def reset_game_upscaler(app_id: str) -> None:
    games = load_game_upscalers()
    if games.pop(str(app_id).strip(), None) is not None:
        save_game_upscalers(games)
        apply_proton_settings(load_config())
        apply_gamescope_live(apply_res=True)


def _proton_dirs() -> list[Path]:
    _, _, home = _deck_user()
    cands = [p for r in _steam_roots() if (cm := r / "steamapps" / "common").is_dir() for p in sorted(cm.glob("Proton*"))]
    if (cd := home / ".local" / "share" / "Steam" / "compatibilitytools.d").is_dir():
        cands.extend(sorted(cd.iterdir()))
    seen, out = set(), []
    for c in cands:
        if c.is_dir() and (c / "proton").is_file() and (rp := os.path.realpath(c)) not in seen:
            seen.add(rp)
            out.append(c)
    return out


def _is_ge_registered(ge_names: list[str]) -> bool:
    if not ge_names:
        return False
    _, _, home = _deck_user()
    log = home / ".local" / "share" / "Steam" / "logs" / "compat_log.txt"
    if not log.is_file():
        return True
    try:
        txt = log.read_text("utf-8", "ignore")[-65536:]
        idxs = [i for i in (txt.rfind("Processing local tool list at"), txt.rfind("LegacyRuntime/compatibilitytool.vdf")) if i >= 0]
        win = txt[max(0, min(idxs) - 512):] if idxs else txt
        return any(g in win for g in ge_names)
    except OSError:
        return True


def get_proton_runtime_info() -> dict[str, Any]:
    names = [d.name for d in _proton_dirs()]
    ge = [n for n in names if any(t in n.lower() for t in ("ge-proton", "cachyos", "proton-em", "tkg"))]
    aid, aname = detect_running_app()
    saved = load_game_upscalers()
    return {
        "installed_protons": names,
        "ge_protons": ge,
        "has_ge_or_custom": bool(ge),
        "steam_restart_required_for_ge": bool(ge) and not _is_ge_registered(ge),
        "ntsync_available": Path("/dev/ntsync").exists(),
        "mesa_anti_lag_available": Path("/usr/share/vulkan/implicit_layer.d/VkLayer_MESA_anti_lag.json").exists(),
        "running_app_id": aid,
        "running_app_name": aname,
        "game_upscalers": {k: v["settings"] for k, v in saved.items()},
        "game_upscaler_names": {k: v["name"] for k, v in saved.items() if v.get("name")},
        "upscaler_defaults": stock_upscaler(),
    }


def _build_proton_env(cfg: dict[str, Any]) -> dict[str, str]:
    env: dict[str, str] = {}
    if cfg.get("proton.vkd3d_8gb_vram"):
        env["VKD3D_CONFIG"] = "no_upload_hvv"
    if cfg.get("proton.radv_nircache"):
        env["RADV_PERFTEST"] = "nircache"
    if cfg.get("proton.radv_transfer_queue"):
        env["RADV_EXPERIMENTAL"] = "transfer_queue"
    if cfg.get("proton.shader_cache_gb", "default") != "default":
        env["MESA_SHADER_CACHE_MAX_SIZE"] = str(cfg["proton.shader_cache_gb"]).upper()
    if cfg.get("proton.mesa_anti_lag") == "force_on":
        env["ENABLE_LAYER_MESA_ANTI_LAG"] = "1"
    elif cfg.get("proton.mesa_anti_lag") == "force_off":
        env["DISABLE_LAYER_MESA_ANTI_LAG"] = "1"
    if cfg.get("proton.ntsync"):
        env["PROTON_USE_NTSYNC"] = "1"
    if cfg.get("proton.wayland"):
        env["PROTON_ENABLE_WAYLAND"] = "1"
        if cfg.get("proton.wayland_hdr"):
            env["PROTON_ENABLE_HDR"] = "1"
    if (fp := cfg.get("proton.dxvk_frame_pace", "off")) != "off":
        env["DXVK_LATENCY_SLEEP"] = "1"
        if fp in ("30", "40", "60", "120"):
            env["DXVK_FRAME_RATE"] = env["VKD3D_FRAME_RATE"] = fp
    return env


def apply_proton_settings(cfg: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    env, saved = _build_proton_env(cfg), load_game_upscalers()
    _mirror_upscalers_home(saved)
    any_fsr4 = any(e.get("settings", {}).get("fsr4_rdna3") for e in saved.values())
    keep_hook = bool(env) or bool(saved)
    uid, gid, home = _deck_user()
    ucache = home / ".cache" / "protonfixes" / "upscalers"
    cached_ffx = next(iter(sorted(ucache.rglob("amdxcffx64.dll"))), None) if ucache.is_dir() else None
    hook_txt = f"{HOOK_MARKER}\n_optml_global_env = {json.dumps(env, sort_keys=True)}\n{PROTON_HOOK_BODY}\n"

    for pdir in _proton_dirs():
        us, bak, pyc_d = pdir / "user_settings.py", pdir / "user_settings.optml-stock.py", pdir / "__pycache__"
        try:
            st = pdir.stat()
            ouid, ogid = st.st_uid, st.st_gid
        except OSError:
            ouid, ogid = uid, gid

        if us.is_file() and HOOK_MARKER not in _read(us) and not bak.exists():
            try:
                shutil.copy2(us, bak)
            except OSError:
                pass

        try:
            if keep_hook:
                if not us.is_file() or _read(us) != hook_txt.strip():
                    tmp = us.with_suffix(".py.tmp")
                    tmp.write_text(hook_txt, "utf-8")
                    os.chown(tmp, ouid, ogid)
                    os.chmod(tmp, 0o644)
                    os.replace(tmp, us)
                    if pyc_d.is_dir():
                        for pyc in pyc_d.glob("user_settings*.pyc"):
                            pyc.unlink(missing_ok=True)
            elif us.is_file() and HOOK_MARKER in _read(us):
                if bak.is_file():
                    shutil.copy2(bak, us)
                    os.chown(us, ouid, ogid)
                    os.chmod(us, 0o644)
                    bak.unlink(missing_ok=True)
                else:
                    us.unlink(missing_ok=True)
                if pyc_d.is_dir():
                    for pyc in pyc_d.glob("user_settings*.pyc"):
                        pyc.unlink(missing_ok=True)
        except OSError as exc:
            warnings.append(f"Proton hook ({pdir.name}): {exc}")

        cdir = pdir / "contrib"
        cdll, cmark = cdir / "amdxcffx64.dll", cdir / ".optml-managed-ffx"
        if any_fsr4 and cached_ffx and not cdll.exists():
            try:
                cdir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cached_ffx, cdll)
                cmark.write_text("1\n", "utf-8")
                for fp in (cdir, cdll, cmark):
                    os.chown(fp, ouid, ogid)
            except OSError:
                pass
        elif not any_fsr4 and cmark.exists():
            cdll.unlink(missing_ok=True)
            cmark.unlink(missing_ok=True)

    envd = home / ".config" / "environment.d" / "90-optml-proton.conf"
    pairs = [(k, env[k]) for k in ("RADV_PERFTEST", "RADV_EXPERIMENTAL", "MESA_SHADER_CACHE_MAX_SIZE", "ENABLE_LAYER_MESA_ANTI_LAG", "DISABLE_LAYER_MESA_ANTI_LAG") if k in env]
    try:
        if pairs:
            envd.parent.mkdir(parents=True, exist_ok=True)
            os.chown(home / ".config", uid, gid)
            os.chown(envd.parent, uid, gid)
            envd.write_text("\n".join(f'{k}="{v}"' for k, v in pairs) + "\n", "utf-8")
            os.chown(envd, uid, gid)
        else:
            envd.unlink(missing_ok=True)
    except OSError:
        pass
    return warnings


def _chown_tree(root: Path, uid: int, gid: int) -> None:
    for rp, dirs, files in os.walk(root):
        os.chown(rp, uid, gid)
        for n in (*dirs, *files):
            if not os.path.islink(fp := os.path.join(rp, n)):
                os.chown(fp, uid, gid)


def install_latest_ge_proton(progress_cb: Any = None) -> dict[str, Any]:
    def report(status: str, pct: int, detail: str, tag: str = "") -> None:
        if callable(progress_cb):
            try:
                progress_cb(status, pct, detail, tag)
            except Exception:
                pass

    ca = next((p for p in ("/etc/ssl/certs/ca-certificates.crt", "/etc/ca-certificates/extracted/tls-ca-bundle.pem") if Path(p).is_file()), None)
    ssl_ctx = ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()
    uid, gid, home = _deck_user()
    compat_dir = home / ".local" / "share" / "Steam" / "compatibilitytools.d"
    compat_dir.mkdir(parents=True, exist_ok=True)
    os.chown(compat_dir, uid, gid)

    report("checking", 2, "Checking latest GE-Proton on GitHub...")
    req = urllib.request.Request("https://api.github.com/repos/GloriousEggroll/proton-ge-custom/releases/latest", headers={"User-Agent": "OPTML/2.0"})
    with urllib.request.urlopen(req, timeout=20, context=ssl_ctx) as r:
        rel = json.loads(r.read().decode("utf-8"))
    tag = str(rel.get("tag_name") or "").strip()
    if not tag:
        raise RuntimeError("Could not read GE-Proton release tag.")

    assets = rel.get("assets") or []
    def _pick(sfx: str) -> Any:
        return next((a for a in assets if str(a.get("name", "")).endswith(f"-x86_64{sfx}")), None) or next(
            (a for a in assets if str(a.get("name", "")).endswith(sfx) and not any(x in str(a.get("name", "")) for x in ("arm", "aarch64"))), None
        )
    tar_a, sha_a = _pick(".tar.gz"), _pick(".sha512sum")
    stem = re.sub(r"\.tar\.(gz|xz|zst)$", "", str((tar_a or {}).get("name") or ""))
    cands = [n for n in dict.fromkeys([stem, f"{tag}-x86_64", tag]) if n]

    if existing := next((compat_dir / c for c in cands if (compat_dir / c / "proton").is_file() and (compat_dir / c / "files" / "bin" / "wine").is_file()), None):
        _chown_tree(existing, uid, gid)
        apply_proton_settings(load_config())
        need_rs = not _is_ge_registered([existing.name])
        report("done", 100, f"{existing.name} is up to date." + (" Restart Steam once to list it." if need_rs else ""), existing.name)
        return {"installed": existing.name, "already_present": True, "steam_restart_required": need_rs}

    if tar_a is None:
        raise RuntimeError(f"No x86_64 archive found for {tag}.")

    stage = home / ".cache" / "optml-ge-stage"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True, exist_ok=True)
    os.chown(home / ".cache", uid, gid)
    os.chown(stage, uid, gid)
    tar_path = stage / str(tar_a["name"])
    try:
        total, h, done, last_pct = int(tar_a.get("size") or 0), hashlib.sha512(), 0, -1
        report("downloading", 5, f"Downloading {tag}...", tag)
        dreq = urllib.request.Request(str(tar_a["browser_download_url"]), headers={"User-Agent": "OPTML/2.0"})
        with urllib.request.urlopen(dreq, timeout=300, context=ssl_ctx) as dl, open(tar_path, "wb") as out:
            total = total or int(dl.headers.get("Content-Length") or 0)
            while chunk := dl.read(1048576):
                out.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if total > 0 and (pct := min(85, max(5, int(done * 80 / total) + 5))) != last_pct:
                    last_pct = pct
                    report("downloading", pct, f"Downloading {tag} ({done // 1048576}/{total // 1048576} MB)...", tag)

        if sha_a is not None:
            report("verifying", 88, f"Verifying SHA-512 for {tag}...", tag)
            with urllib.request.urlopen(urllib.request.Request(str(sha_a["browser_download_url"]), headers={"User-Agent": "OPTML/2.0"}), timeout=20, context=ssl_ctx) as sr:
                exp = sr.read().decode("utf-8", "ignore").strip().split()[0].lower()
            if exp and h.hexdigest().lower() != exp:
                raise RuntimeError("SHA-512 checksum mismatch!")

        report("extracting", 93, f"Extracting {tag}...", tag)
        base_res = str(compat_dir.resolve())
        with tarfile.open(tar_path, "r:gz") as tf:
            for m in tf.getmembers():
                if not str((compat_dir / m.name).resolve()).startswith(base_res):
                    raise RuntimeError(f"Unsafe path in archive: {m.name}")
            tf.extractall(path=compat_dir)

        if ext := next((compat_dir / c for c in cands if (compat_dir / c).is_dir()), None):
            _chown_tree(ext, uid, gid)
        inst = ext.name if ext is not None else (stem or tag)
        apply_proton_settings(load_config())
        report("done", 100, f"{inst} installed! Restart Steam once to select it in Compatibility.", inst)
        return {"installed": inst, "already_present": False, "steam_restart_required": True}
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _gpu_dev() -> Path:
    if (pci := Path("/sys/bus/pci/devices/0000:03:00.0")).exists():
        return pci
    for c in sorted(glob.glob("/sys/class/drm/card[0-9]/device")):
        if _read(Path(c) / "vendor") == "0x1002":
            return Path(c)
    raise RuntimeError("AMD GPU sysfs device not found")


def _smu_req(box: tuple[int, int, int], msg: int, arg0: int = 0) -> int:
    cmd_r, rsp_r, arg_r = box
    with open("/sys/bus/pci/devices/0000:00:00.0/config", "r+b", buffering=0) as cfg:
        def w32(a: int, v: int) -> None:
            cfg.seek(0xB8); cfg.write(struct.pack("<I", a)); cfg.seek(0xBC); cfg.write(struct.pack("<I", v & 0xFFFFFFFF))
        cfg.seek(0xB8)
        orig = cfg.read(4)
        try:
            w32(rsp_r, 0)
            for i in range(6):
                w32(arg_r + i * 4, arg0 if i == 0 else 0)
            w32(cmd_r, msg)
            for _ in range(2500):
                cfg.seek(0xB8); cfg.write(struct.pack("<I", rsp_r)); cfg.seek(0xBC)
                if (rsp := struct.unpack("<I", cfg.read(4))[0]) != 0:
                    return rsp
                time.sleep(0.001)
            return 0
        finally:
            cfg.seek(0xB8); cfg.write(orig)


def _hybrid_cpus() -> tuple[set[int], set[int], set[int]]:
    prefs = {int(n): (int(pr) if (pr := _read(Path(d) / "cpufreq/amd_pstate_prefcore_ranking")).isdigit() else 196) for d in glob.glob("/sys/devices/system/cpu/cpu[0-9]*") if (n := Path(d).name[3:]).isdigit()}
    if not prefs:
        return set(range(12)), {0, 4, 6, 10}, set(range(12)) - {0, 4, 6, 10}
    hi, all_c = max(prefs.values()), set(prefs)
    z4 = {c for c, pr in prefs.items() if pr == hi}
    z4c = (all_c - z4) or (all_c - ({0, 4, 6, 10} & all_c))
    return all_c, all_c - z4c, z4c


def _hwmon_by_name(name: str) -> Path | None:
    for h in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        hp = Path(h)
        if _read(hp / "name") == name:
            return hp
    return None


def _gpu_hwmon(gdev: Path) -> Path | None:
    return Path(ghw_l[0]) if (ghw_l := sorted(glob.glob(str(gdev / "hwmon/hwmon*")))) else None


def _read_gpu_od(gdev: Path) -> dict[str, int | None]:
    txt = _read(gdev / "pp_od_clk_voltage")
    out: dict[str, int | None] = {"sclk_min": None, "sclk_max": None, "mclk_max": None, "vddgfx_offset_mv": None}
    sec = ""
    for ln in txt.splitlines():
        s = ln.strip()
        if s.endswith(":"):
            sec = s[:-1]
            continue
        if sec == "OD_SCLK" and (m := re.match(r"^(0|1):\s*(\d+)\s*M[hH]z", s)):
            out["sclk_min" if m.group(1) == "0" else "sclk_max"] = int(m.group(2))
        elif sec == "OD_MCLK" and (m := re.match(r"^1:\s*(\d+)\s*M[hH]z", s)):
            out["mclk_max"] = int(m.group(1))
        elif sec == "OD_VDDGFX_OFFSET" and (m := re.match(r"^(-?\d+)\s*mV", s, re.I)):
            out["vddgfx_offset_mv"] = int(m.group(1))
    return out


def _read_gpu_profile(gdev: Path) -> str:
    txt = _read(gdev / "pp_power_profile_mode")
    if m := re.search(r"\b\d+\s+([A-Z0-9_]+)\s*\*", txt):
        return m.group(1)
    return ""


def _read_hw_telemetry(gdev: Path) -> dict[str, Any]:
    """Instant, zero-polling on-demand sensor snapshot from amdgpu hwmon & k10temp."""
    t: dict[str, Any] = {}
    if ghw := _gpu_hwmon(gdev):
        def _ri(fn: str) -> int | None:
            s = _read(ghw / fn)
            return int(s) if s.lstrip("-").isdigit() else None
        if (v := _ri("freq1_input")) is not None: t["gpu_sclk_mhz"] = v // 1_000_000
        if (v := _ri("freq2_input")) is not None: t["gpu_mclk_mhz"] = v // 1_000_000
        if (v := _ri("in0_input")) is not None: t["gpu_vddgfx_mv"] = v
        if (v := _ri("power1_average")) is not None: t["gpu_power_w"] = round(v / 1_000_000.0, 1)
        if (v := _ri("temp1_input")) is not None: t["gpu_edge_c"] = v // 1000
        if (v := _ri("temp2_input")) is not None: t["gpu_hotspot_c"] = v // 1000
        if (v := _ri("temp3_input")) is not None: t["gpu_mem_c"] = v // 1000
    if k10 := _hwmon_by_name("k10temp"):
        if (s := _read(k10 / "temp1_input")).lstrip("-").isdigit():
            t["cpu_temp_c"] = int(s) // 1000
    return t


def _pin_bg_procs(aff: set[int]) -> int:
    """Pin all matching background processes (incl. steamwebhelper threads) to aff; returns updated thread count."""
    pinned = 0
    for proc in glob.glob("/proc/[0-9]*"):
        if _read(Path(proc) / "comm") in BG_PROCS:
            for td in glob.glob(f"{proc}/task/[0-9]*"):
                tid = int(Path(td).name)
                try:
                    if os.sched_getaffinity(tid) != aff:
                        os.sched_setaffinity(tid, aff)
                        pinned += 1
                except OSError:
                    pass
    return pinned


def _sync_bg_cpuset(enabled: bool, all_c: set[int], z4c_c: set[int]) -> None:
    """Kernel-enforced systemd cgroup v2 AllowedCPUs drop-ins for background services (zero polling overhead)."""
    target_list = ",".join(str(c) for c in sorted(z4c_c if (enabled and z4c_c) else all_c))
    want = f"[Service]\nAllowedCPUs={target_list}\n"
    sys_changed, usr_changed = False, False

    for unit in BG_SYS_UNITS:
        drop = Path(f"/etc/systemd/system/{unit}.d/optml-zen4c.conf")
        if enabled and z4c_c:
            if _read(drop) != want.strip():
                drop.parent.mkdir(parents=True, exist_ok=True)
                drop.write_text(want, "utf-8")
                sys_changed = True
                _run_q(["systemctl", "set-property", "--runtime", unit, f"AllowedCPUs={target_list}"])
        elif drop.exists():
            drop.unlink(missing_ok=True)
            try:
                drop.parent.rmdir()
            except OSError:
                pass
            sys_changed = True
            _run_q(["systemctl", "set-property", "--runtime", unit, f"AllowedCPUs={target_list}"])
    if sys_changed:
        _run_q(["systemctl", "daemon-reload"])

    uid, gid, home = _deck_user()
    udir = home / ".config" / "systemd" / "user"
    rt = f"/run/user/{uid}"
    for unit in BG_USR_UNITS:
        drop = udir / f"{unit}.d" / "optml-zen4c.conf"
        if enabled and z4c_c:
            if _read(drop) != want.strip():
                drop.parent.mkdir(parents=True, exist_ok=True)
                for p in (home / ".config", home / ".config/systemd", udir, drop.parent):
                    if p.exists():
                        os.chown(p, uid, gid)
                drop.write_text(want, "utf-8")
                os.chown(drop, uid, gid)
                usr_changed = True
                if Path(f"{rt}/bus").exists():
                    _run_q([*_deck_env({"DBUS_SESSION_BUS_ADDRESS": f"unix:path={rt}/bus"}), "systemctl", "--user", "set-property", "--runtime", unit, f"AllowedCPUs={target_list}"])
        elif drop.exists():
            drop.unlink(missing_ok=True)
            try:
                drop.parent.rmdir()
            except OSError:
                pass
            usr_changed = True
            if Path(f"{rt}/bus").exists():
                _run_q([*_deck_env({"DBUS_SESSION_BUS_ADDRESS": f"unix:path={rt}/bus"}), "systemctl", "--user", "set-property", "--runtime", unit, f"AllowedCPUs={target_list}"])
    if usr_changed and Path(f"{rt}/bus").exists():
        _run_q([*_deck_env({"DBUS_SESSION_BUS_ADDRESS": f"unix:path={rt}/bus"}), "systemctl", "--user", "daemon-reload"])


def _pcie_mrrs(pci_dir: Path, target_code: int | None = None) -> int | None:
    """Read or update PCIe DevCtl MaxReadReq (bits 14:12, code 2=512B, 5=4096B) via dynamic PCIe Cap ID 0x10 walk."""
    cfg_p = pci_dir / "config"
    if not cfg_p.is_file():
        return None
    mode = "r+b" if target_code is not None else "rb"
    try:
        with open(cfg_p, mode, buffering=0) as f:
            f.seek(0x06)
            if not (struct.unpack("<H", f.read(2))[0] & 0x10):
                return None
            f.seek(0x34)
            ptr = f.read(1)[0] & 0xFC
            seen: set[int] = set()
            for _ in range(48):
                if ptr < 0x40 or ptr in seen:
                    return None
                seen.add(ptr)
                f.seek(ptr)
                cap_id, nxt = struct.unpack("<BB", f.read(2))
                if cap_id == 0x10:
                    off = ptr + 0x08
                    f.seek(off)
                    devctl = struct.unpack("<H", f.read(2))[0]
                    cur_code = (devctl >> 12) & 0x7
                    if target_code is not None and cur_code != (target_code & 0x7):
                        new_val = (devctl & ~0x7000) | ((target_code & 0x7) << 12)
                        f.seek(off)
                        f.write(struct.pack("<H", new_val))
                        f.seek(off)
                        cur_code = (struct.unpack("<H", f.read(2))[0] >> 12) & 0x7
                    return 128 << cur_code
                ptr = nxt & 0xFC
    except OSError:
        return None
    return None


def _pcie_mrrs_targets(gdev: Path) -> list[tuple[str, Path]]:
    out: list[tuple[str, Path]] = [("GPU", gdev)]
    for nd in sorted(glob.glob("/sys/class/nvme/nvme*/device")):
        p = Path(nd).resolve()
        if (p / "config").is_file() and all(x[1] != p for x in out):
            out.append((Path(nd).parent.name.upper(), p))
    return out


def apply_config(cfg: dict[str, Any], force_od_reset: bool = False) -> list[str]:
    warnings, cfg, gdev = [], normalize_config(cfg), _gpu_dev()
    ghw = _gpu_hwmon(gdev)

    od_file = gdev / "pp_od_clk_voltage"
    stock_od = cfg["gpu.vddgfx_offset_mv"] == 0 and cfg["gpu.sclk_min_mhz"] == 255 and cfg["gpu.sclk_max_mhz"] == 2450 and cfg["gpu.mclk_max_mhz"] == 1125
    if od_file.exists():
        cur_od = _read_gpu_od(gdev)
        od_matches = (
            cur_od["sclk_min"] == cfg["gpu.sclk_min_mhz"]
            and cur_od["sclk_max"] == cfg["gpu.sclk_max_mhz"]
            and cur_od["mclk_max"] == cfg["gpu.mclk_max_mhz"]
            and cur_od["vddgfx_offset_mv"] == cfg["gpu.vddgfx_offset_mv"]
        )
        if force_od_reset or not od_matches:
            try:
                if force_od_reset or stock_od:
                    _write(od_file, "r"); _write(od_file, "c")
                if not stock_od:
                    _write(od_file, "r")
                    for cmd in (f"s 0 {cfg['gpu.sclk_min_mhz']}", f"s 1 {cfg['gpu.sclk_max_mhz']}", f"m 1 {cfg['gpu.mclk_max_mhz']}", f"vo {cfg['gpu.vddgfx_offset_mv']}", "c"):
                        _write(od_file, cmd)
            except OSError as exc:
                warnings.append(f"GPU OverDrive: {exc}")
    elif not stock_od:
        warnings.append("GPU OverDrive locked (enable in Bootloader & reboot).")

    pcap_p = ghw / "power1_cap" if ghw else None
    if pcap_p and pcap_p.exists() and _read(pcap_p) != str(cfg["gpu.power_cap_w"] * 1_000_000):
        try:
            _write(pcap_p, str(cfg["gpu.power_cap_w"] * 1_000_000))
        except OSError as exc:
            warnings.append(f"power1_cap: {exc}")
    prof_p = gdev / "pp_power_profile_mode"
    want_prof_id = GPU_PROFILES[cfg["gpu.power_profile"]]
    if prof_p.exists():
        cur_ptxt = _read(prof_p)
        is_active = bool(re.search(rf"\b{want_prof_id}\s+[A-Z0-9_]+\s*\*", cur_ptxt))
        if cfg["gpu.power_profile"] == "custom":
            custom_ok = (
                is_active
                and bool(re.search(r"Gfx_IdleHystLimit(?:\s+\d+){6}\s+3\b", cur_ptxt))
                and bool(re.search(r"Gfx_BoosterFreq(?:\s+\d+){6}\s+800\b", cur_ptxt))
                and bool(re.search(r"Fclk_IdleHystLimit(?:\s+\d+){6}\s+2\b", cur_ptxt))
                and bool(re.search(r"Fclk_BoosterFreq(?:\s+\d+){6}\s+500\b", cur_ptxt))
            )
            if not custom_ok:
                try:
                    for row in GPU_CUSTOM_ROWS:
                        _write(prof_p, row)
                except OSError as exc:
                    warnings.append(f"pp_power_profile_mode (custom): {exc}")
        elif not is_active:
            try:
                _write(prof_p, str(want_prof_id))
            except OSError as exc:
                warnings.append(f"pp_power_profile_mode: {exc}")
    dpm_p = gdev / "power_dpm_force_performance_level"
    if dpm_p.exists() and _read(dpm_p) != cfg["gpu.dpm_level"]:
        try:
            _write(dpm_p, cfg["gpu.dpm_level"])
        except OSError as exc:
            warnings.append(f"power_dpm_force_performance_level: {exc}")

    stapm_t = 275 if cfg["cpu.stapm_time_s"] == "auto" else int(cfg["cpu.stapm_time_s"])
    slow_t = 5 if cfg["cpu.slow_time_s"] == "auto" else int(cfg["cpu.slow_time_s"])
    smu_ops = [("STAPM", 0x14, cfg["cpu.stapm_limit_w"] * 1000), ("FAST", 0x15, cfg["cpu.fast_limit_w"] * 1000), ("SLOW", 0x16, cfg["cpu.slow_limit_w"] * 1000), ("APU_SLOW", 0x23, cfg["cpu.slow_limit_w"] * 1000), ("STAPM_T", 0x18, stapm_t), ("SLOW_T", 0x17, slow_t), ("TDC", 0x1A, cfg["cpu.tdc_limit_a"] * 1000), ("EDC", 0x1C, cfg["cpu.edc_limit_a"] * 1000), ("TCTL", 0x19, cfg["cpu.thm_limit_c"])]
    if cfg["cpu.smu_perf_mode"] != "auto":
        smu_ops.append(("BIAS", 0x11 if cfg["cpu.smu_perf_mode"] == "max_performance" else 0x12, 0))
    for lbl, op, val in smu_ops:
        if (rsp := _smu_req(MP1_BOX, op, val)) != 1:
            warnings.append(f"CPU SMU {lbl}=0x{rsp:02x}")

    if (bp := Path("/sys/devices/system/cpu/cpufreq/boost")).exists() and _read(bp) != (wb := "1" if cfg["cpu.boost"] else "0"):
        try:
            _write(bp, wb)
        except OSError:
            pass
    if (de := Path("/sys/devices/system/cpu/amd_pstate/dynamic_epp")).exists() and _read(de) != (wd := "enabled" if cfg["cpu.epp"] == "dynamic" else "disabled"):
        try:
            _write(de, wd)
        except OSError:
            pass

    all_c, z4_c, z4c_c = _hybrid_cpus()
    want_c3_dis = "1" if cfg["cpu.disable_c3"] else "0"
    for cid in sorted(all_c):
        cf = Path(f"/sys/devices/system/cpu/cpu{cid}/cpufreq")
        if cfg["cpu.epp"] != "dynamic" and (ep := cf / "energy_performance_preference").exists() and _read(ep) != cfg["cpu.epp"]:
            try:
                _write(ep, cfg["cpu.epp"])
            except OSError:
                pass
        if (mf := cf / "scaling_max_freq").exists():
            want_khz = str(cfg["cpu.zen4_max_khz"] if cid in z4_c else cfg["cpu.zen4c_max_khz"])
            if _read(mf) != want_khz:
                try:
                    _write(mf, want_khz)
                except OSError:
                    pass
        c3_dir = Path(f"/sys/devices/system/cpu/cpu{cid}/cpuidle/state3")
        if (c3_dis := c3_dir / "disable").exists() and _read(c3_dir / "name") == "C3" and _read(c3_dis) != want_c3_dis:
            try:
                _write(c3_dis, want_c3_dis)
            except OSError:
                pass

    _sync_bg_cpuset(bool(cfg["cpu.hybrid_pin_background"]), all_c, z4c_c)
    _pin_bg_procs(z4c_c if (cfg["cpu.hybrid_pin_background"] and z4c_c) else all_c)

    irq_s = ",".join(str(c) for c in sorted(z4c_c if (cfg["cpu.irq_pin_zen4c"] and z4c_c) else all_c))
    for ln in _read(Path("/proc/interrupts")).splitlines():
        pts = ln.split()
        if len(pts) >= 2 and pts[0].endswith(":") and pts[0][:-1].isdigit() and pts[-1].startswith(("xhci_hcd", "amdgpu", "nvme0q0", "enp", "eth", "wlan", "mt79", "rtw", "ath", "iwl")):
            if (ap := Path(f"/proc/irq/{pts[0][:-1]}/smp_affinity_list")).exists():
                try:
                    _write(ap, irq_s)
                except OSError:
                    pass

    scx, scx_conf = cfg["cpu.scx_scheduler"], Path("/etc/systemd/system/scx.service.d/optml.conf")
    if Path("/usr/bin/scx_lavd").exists():
        if scx == "off":
            if scx_conf.exists() or _read(Path("/sys/kernel/sched_ext/state")) == "enabled":
                _run_q(["systemctl", "stop", "scx.service"])
                scx_conf.unlink(missing_ok=True)
                _run_q(["systemctl", "daemon-reload"])
        else:
            scx_flags = f"--{scx} --slice-max-us 2000 --pinned-slice-us 2000" if cfg["cpu.scx_low_latency"] else f"--{scx}"
            want_scx = f'[Unit]\nStartLimitIntervalSec=0\n\n[Service]\nEnvironment="SCX_FLAGS_OVERRIDE={scx_flags}"\n'
            if _read(scx_conf) != want_scx.strip() or _run_q(["systemctl", "is-active", "--quiet", "scx.service"]) != 0:
                scx_conf.parent.mkdir(parents=True, exist_ok=True)
                scx_conf.write_text(want_scx, "utf-8")
                _run_q(["systemctl", "daemon-reload"])
                _run_q(["systemctl", "reset-failed", "scx.service"])
                _run_q(["systemctl", "restart", "--no-block", "scx.service"])

    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        hp = Path(h)
        if _read(hp / "name") == "steamdeck_hwmon" and (hp / "fan1_target").exists():
            if _run_q(["systemctl", "is-active", "--quiet", "jupiter-fan-control.service"]) != 0:
                if _read(hp / "fan1_target", "0") not in ("0", ""):
                    try:
                        _write(hp / "fan1_target", "0")
                    except OSError:
                        pass
                _run_q(["systemctl", "start", "jupiter-fan-control.service"])
            break

    mrrs_code = 5 if cfg["sys.pcie_mrrs_4096"] else 2
    for lbl, pdev in _pcie_mrrs_targets(gdev):
        if _pcie_mrrs(pdev, mrrs_code) is None and cfg["sys.pcie_mrrs_4096"]:
            warnings.append(f"PCIe MRRS ({lbl}): unable to update")

    for bp2, key in ((Path("/sys/module/pcie_aspm/parameters/policy"), "sys.pcie_aspm"), (Path("/sys/kernel/mm/transparent_hugepage/enabled"), "sys.thp")):
        if bp2.exists() and f"[{cfg[key]}]" not in _read(bp2):
            try:
                _write(bp2, cfg[key])
            except OSError as exc:
                warnings.append(f"{bp2.name}: {exc}")

    ml = bool(cfg["sys.mem_latency_tune"])
    for bp3, want_tok in (
        (Path("/sys/kernel/mm/transparent_hugepage/defrag"), "never" if ml else "madvise"),
        (Path("/sys/kernel/mm/transparent_hugepage/shmem_enabled"), "within_size" if ml else "advise"),
    ):
        if bp3.exists() and f"[{want_tok}]" not in _read(bp3):
            try:
                _write(bp3, want_tok)
            except OSError:
                pass

    for sp, sv in (
        (Path("/proc/sys/vm/swappiness"), str(cfg["sys.swappiness"])),
        (Path("/proc/sys/kernel/split_lock_mitigate"), str(cfg["sys.split_lock_mitigate"])),
        (Path("/proc/sys/kernel/nmi_watchdog"), str(cfg["sys.nmi_watchdog"])),
        (Path("/proc/sys/vm/dirty_writeback_centisecs"), str(cfg["ssd.writeback_s"] * 100)),
        (Path("/proc/sys/vm/compaction_proactiveness"), "0" if ml else "20"),
        (Path("/proc/sys/vm/page_lock_unfairness"), "1" if ml else "5"),
        (Path("/sys/kernel/mm/transparent_hugepage/khugepaged/defrag"), "0" if ml else "1"),
        (Path("/sys/kernel/mm/lru_gen/min_ttl_ms"), "1000" if ml else "0"),
        (Path("/proc/sys/vm/watermark_boost_factor"), "0" if ml else "15000"),
        (Path("/proc/sys/vm/page-cluster"), "0" if ml else "3"),
        (Path("/proc/sys/vm/vfs_cache_pressure"), "50" if ml else "100"),
        (Path("/proc/sys/kernel/timer_migration"), "0" if ml else "1"),
    ):
        if sp.exists() and _read(sp) != sv:
            try:
                _write(sp, sv)
            except OSError:
                pass

    if ml:
        for p, v in ((Path("/proc/sys/vm/dirty_background_bytes"), "67108864"), (Path("/proc/sys/vm/dirty_bytes"), "268435456")):
            if p.exists() and _read(p) != v:
                try:
                    _write(p, v)
                except OSError:
                    pass
    elif _read(Path("/proc/sys/vm/dirty_bytes"), "0") != "0":
        for p, v in ((Path("/proc/sys/vm/dirty_background_ratio"), "10"), (Path("/proc/sys/vm/dirty_ratio"), "20")):
            if p.exists():
                try:
                    _write(p, v)
                except OSError:
                    pass

    if cfg["sys.net_bbr"]:
        if "bbr" not in _read(Path("/proc/sys/net/ipv4/tcp_available_congestion_control")):
            _run_q(["modprobe", "tcp_bbr"])
        _run_q(["modprobe", "sch_fq"])
        for np, nv in ((Path("/proc/sys/net/core/default_qdisc"), "fq"), (Path("/proc/sys/net/ipv4/tcp_congestion_control"), "bbr")):
            if np.exists() and _read(np) != nv:
                try:
                    _write(np, nv)
                except OSError:
                    pass
    else:
        for np, nv in ((Path("/proc/sys/net/core/default_qdisc"), "fq_codel"), (Path("/proc/sys/net/ipv4/tcp_congestion_control"), "cubic")):
            if np.exists() and _read(np) != nv:
                try:
                    _write(np, nv)
                except OSError:
                    pass

    nv_ll = bool(cfg["ssd.nvme_low_latency"])
    for nqos in sorted(glob.glob("/sys/class/nvme/nvme*/power/pm_qos_latency_tolerance_us")):
        p = Path(nqos)
        want_q = "0" if nv_ll else "100000"
        if _read(p) != want_q:
            try:
                _write(p, want_q)
            except OSError:
                pass
    for nq in sorted(glob.glob("/sys/block/nvme*n*/queue")):
        qd = Path(nq)
        for fn, val in (("rq_affinity", "2" if nv_ll else "1"), ("wbt_lat_usec", "0" if nv_ll else "2000"), ("read_ahead_kb", "256" if nv_ll else "128")):
            fp = qd / fn
            if fp.exists() and _read(fp) != val:
                try:
                    _write(fp, val)
                except OSError:
                    pass

    if cfg["sys.trim_bg_services"]:
        stopped = set(json.loads(_read(TRIM_STATE, "[]"))) if TRIM_STATE.is_file() else set()
        for svc in TRIM_SERVICES:
            if _run_q(["systemctl", "is-active", "--quiet", svc]) == 0:
                _run_q(["systemctl", "stop", svc])
                stopped.add(svc)
        if stopped:
            TRIM_STATE.write_text(json.dumps(sorted(stopped)), "utf-8")
    elif TRIM_STATE.is_file():
        for svc in json.loads(_read(TRIM_STATE, "[]")):
            if svc in TRIM_SERVICES:
                _run_q(["systemctl", "start", "--no-block", svc])
        TRIM_STATE.unlink(missing_ok=True)

    rapls = [Path(p) for pat in ("/sys/class/powercap/intel-rapl:*/energy_uj", "/sys/class/powercap/intel-rapl:*/*/energy_uj") for p in glob.glob(pat)]
    tmode, changed_rapl = (0o444 if cfg["sys.cpu_power_sensor_fix"] else 0o400), False
    for rf in rapls:
        try:
            if (rf.stat().st_mode & 0o777) != tmode:
                os.chmod(rf, tmode)
                changed_rapl = True
        except OSError:
            pass
    uid, _, _ = _deck_user()
    if (urt := Path(f"/run/user/{uid}")).is_dir() and rapls:
        need_m = changed_rapl or (cfg["sys.cpu_power_sensor_fix"] and any(_read(Path(pr) / "comm") == "mangoapp" and not any("energy_uj" in os.readlink(fd) for fd in glob.glob(f"{pr}/fd/*") if os.path.islink(fd)) for pr in glob.glob("/proc/[0-9]*")))
        if need_m:
            _run_q(["sudo", "-n", "-u", "deck", "env", f"XDG_RUNTIME_DIR={urt}", f"DBUS_SESSION_BUS_ADDRESS=unix:path={urt}/bus", "systemctl", "--user", "try-restart", "gamescope-mangoapp.service"])

    mounts = {pts[1]: pts[3].split(",") for ln in _read(Path("/proc/mounts")).splitlines() if len(pts := ln.split()) >= 4}
    wn = bool(cfg["ssd.wear_guard"])
    for mnt in ("/home", "/var"):
        if mnt in mounts and ("noatime" in mounts[mnt]) != wn:
            _run_q(["mount", "-o", f"remount,{'noatime' if wn else 'relatime'}", mnt])
    if (_run_q(["systemctl", "is-enabled", "--quiet", "fstrim.timer"]) == 0) != wn:
        _run_q(["systemctl", "enable" if wn else "disable", "--now", "fstrim.timer"])

    j_conf, gpu_log, fan_log = Path("/etc/systemd/journald.conf.d/optml-ramlog.conf"), Path("/var/log/gpu-trace-daemon.log"), Path("/var/log/jupiter-fan-control.log")
    if fan_log.is_symlink():
        fan_log.unlink(missing_ok=True)
        _run_q(["systemctl", "try-restart", "jupiter-fan-control.service"])
    if cfg["ssd.ram_logs"]:
        if not j_conf.exists():
            j_conf.parent.mkdir(parents=True, exist_ok=True)
            j_conf.write_text("[Journal]\nStorage=volatile\nRuntimeMaxUse=32M\n", "utf-8")
            _run_q(["systemctl", "reload-or-restart", "systemd-journald"])
        if not gpu_log.is_symlink():
            try:
                gpu_log.unlink(missing_ok=True); Path("/run/gpu-trace-daemon.log").touch(exist_ok=True); gpu_log.symlink_to("/run/gpu-trace-daemon.log")
            except OSError:
                pass
    else:
        if j_conf.exists():
            j_conf.unlink(missing_ok=True)
            _run_q(["systemctl", "reload-or-restart", "systemd-journald"])
        if gpu_log.is_symlink():
            gpu_log.unlink(missing_ok=True)

    warnings.extend(apply_proton_settings(cfg))
    return warnings


def _strip_grub_tokens(path: Path, patterns: list[str]) -> bool:
    if not path.is_file() or path.is_symlink() or not (orig := _read(path)):
        return False
    out, changed = [], False
    for ln in orig.splitlines():
        nl = ln
        if "GRUB_CMDLINE_LINUX" in ln or ln.lstrip().startswith(("linux ", "linuxefi ")) or "boot/vmlinuz" in ln:
            for pat in patterns:
                nl = re.sub(pat, "", nl)
            nl = re.sub(r"  +", " ", nl)
        changed = changed or (nl != ln)
        out.append(nl)
    if changed and any(out):
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(out) + "\n"); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
        return True
    return False


def scrub_efi_grub_slots(patterns: list[str] | None = None) -> None:
    pats = patterns or [v[1] for v in BOOT_FLAGS.values()]
    for d in (Path("/efi/EFI/steamos"), Path("/efi/EFI/SteamOS")):
        if d.is_dir():
            _strip_grub_tokens(d / "grub.cfg", pats)
    base = Path("/run/optml-efi-scrub")
    for slot in ("A", "B"):
        if not (dev := Path(f"/dev/disk/by-partsets/{slot}/efi")).exists():
            continue
        mnt = base / slot
        mnt.mkdir(parents=True, exist_ok=True)
        mounted = _run_q(["mount", "-t", "vfat", "-o", "rw,noatime", str(dev), str(mnt)]) == 0
        try:
            if mounted:
                for sub in ("EFI/steamos", "EFI/SteamOS"):
                    if (mnt / sub).is_dir():
                        _strip_grub_tokens(mnt / sub / "grub.cfg", pats)
        finally:
            if mounted:
                _run_q(["umount", str(mnt)])
            shutil.rmtree(mnt, ignore_errors=True)
    shutil.rmtree(base, ignore_errors=True)


def factory_reset_guard() -> None:
    pending = any(Path(h).is_file() for h in glob.glob("/esp/efi/steamos/factory-reset/*.[cC][fF][gG]") + glob.glob("/efi/steamos/factory-reset/*.[cC][fF][gG]"))
    if not pending and Path("/dev/disk/by-partsets/shared/esp").exists():
        mnt = Path("/run/optml-esp-check")
        mnt.mkdir(parents=True, exist_ok=True)
        if _run_q(["mount", "-t", "vfat", "-o", "ro,noatime", "/dev/disk/by-partsets/shared/esp", str(mnt)]) == 0:
            try:
                pending = any(Path(h).is_file() for h in glob.glob(str(mnt / "efi/steamos/factory-reset/*.[cC][fF][gG]")))
            finally:
                _run_q(["umount", str(mnt)])
        shutil.rmtree(mnt, ignore_errors=True)
    if pending:
        _strip_grub_tokens(Path("/etc/default/grub"), [v[1] for v in BOOT_FLAGS.values()])
        scrub_efi_grub_slots()


def set_boot_flag(flag_key: str, enable: bool) -> None:
    if flag_key not in BOOT_FLAGS:
        raise ValueError(f"Unknown boot flag '{flag_key}'")
    if flag_key == "hdmi-frl" and enable:
        raise ValueError("HDMI 2.1 FRL kernel flag is disabled (causes Linux 7.2 5-FPS stalls & disables VRR; use DisplayPort).")
    token, pat = BOOT_FLAGS[flag_key]
    gf = Path("/etc/default/grub")
    if gf.is_file():
        txt = gf.read_text("utf-8")
        cleaned = re.sub(pat, "", txt)
        if enable:
            if token not in txt:
                gf.write_text(cleaned.replace('GRUB_CMDLINE_LINUX_DEFAULT="', f'GRUB_CMDLINE_LINUX_DEFAULT="{token} ', 1), "utf-8")
                subprocess.run(["update-grub"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            if cleaned != txt:
                gf.write_text(cleaned, "utf-8")
                subprocess.run(["update-grub"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            scrub_efi_grub_slots([pat])


def get_boot_state(gdev: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    ppmask, od_on = _read(Path("/sys/module/amdgpu/parameters/ppfeaturemask"), "unknown"), (gdev / "pp_od_clk_voltage").exists()
    try:
        dcmask = int(_read(Path("/sys/module/amdgpu/parameters/dcfeaturemask"), "2"), 0)
    except ValueError:
        dcmask = 2
    frl_on = (dcmask & 0x400) != 0
    gtxt, cmd = _read(Path("/etc/default/grub")) + "\n" + _read(Path("/efi/EFI/steamos/grub.cfg")), _read(Path("/proc/cmdline"))
    grub_od, srso_on, grub_srso = "amdgpu.ppfeaturemask=" in gtxt, "spec_rstack_overflow=off" in cmd, "spec_rstack_overflow=off" in gtxt
    mit_on, grub_mit = "mitigations=off" in cmd, "mitigations=off" in gtxt
    m_dc = re.search(r"amdgpu\.dcfeaturemask=(0x[0-9a-fA-F]+|\d+)", gtxt)
    grub_frl = bool(m_dc and (int(m_dc.group(1), 0) & 0x400) != 0)
    return (
        {
            "srso_off_active": srso_on or mit_on,
            "grub_srso_off": grub_srso,
            "reboot_required_for_srso": grub_srso != srso_on and not mit_on,
            "mitigations_off_active": mit_on,
            "grub_mitigations_off": grub_mit,
            "reboot_required_for_mitigations": grub_mit != mit_on,
            "dcfeaturemask": f"0x{dcmask:x}",
            "hdmi_frl_active": frl_on,
            "grub_hdmi_frl": grub_frl,
            "reboot_required_for_hdmi_frl": grub_frl != frl_on,
        },
        {"od_active": od_on, "ppfeaturemask": ppmask, "grub_od_enabled": grub_od, "reboot_required_for_od": grub_od != od_on},
    )


def _write_unclean(val: int) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    if not UNCLEAN_PATH.is_file() or _read(UNCLEAN_PATH) != str(val):
        _write(UNCLEAN_PATH, str(val))


def reset_all(reset_bootloader: bool = False) -> list[str]:
    UPSCALERS_PATH.unlink(missing_ok=True)
    _mirror_upscalers_home({})
    cfg = stock_config()
    warnings = apply_config(cfg, force_od_reset=True)
    apply_gamescope_live({})
    _atomic_json(CONFIG_PATH, cfg)
    pats = [v[1] for v in BOOT_FLAGS.values()] if reset_bootloader else [BOOT_FLAGS["hdmi-frl"][1]]
    if _strip_grub_tokens(Path("/etc/default/grub"), pats):
        _run_q(["update-grub"])
    scrub_efi_grub_slots(pats)
    _write_unclean(0)
    SAFE_REASON_PATH.unlink(missing_ok=True)
    for t in SAFE_TRIGGERS:
        t.unlink(missing_ok=True)
    return warnings


def boot_or_resume_apply(boot_mode: bool) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    if not boot_mode:
        apply_config(load_config(), force_od_reset=False)
        return
    trig = next((t for t in SAFE_TRIGGERS if t.exists()), None)
    uc_s = _read(UNCLEAN_PATH, "0")
    unclean = int(uc_s) if uc_s.isdigit() else 0
    if trig or unclean >= 2:
        if CONFIG_PATH.is_file():
            shutil.copy2(CONFIG_PATH, FAILED_PATH)
        _atomic_json(CONFIG_PATH, stock_config())
        _write_unclean(0)
        _write(SAFE_REASON_PATH, f"Safe-Mode ({trig.name if trig else f'{unclean} failed boots'}) at {time.strftime('%Y-%m-%d %H:%M')}")
        if trig:
            trig.unlink(missing_ok=True)
        apply_config(stock_config(), force_od_reset=True)
        return
    cfg = load_config()
    if cfg != stock_config():
        _write_unclean(unclean + 1)
    apply_config(cfg, force_od_reset=False)


_LAST_GS_APPLIED: tuple[int | None, str, int] = (None, "", -1)


def _xrandr_current(disp: str) -> str:
    if not Path("/usr/bin/xrandr").is_file():
        return ""
    try:
        out = subprocess.run(["sudo", "-n", "-u", "deck", "env", f"DISPLAY={disp}", "/usr/bin/xrandr"], capture_output=True, text=True, timeout=1.0).stdout
        if m := re.search(r"current\s+(\d{3,5})\s*x\s*(\d{3,5})", out):
            return f"{m.group(1)}x{m.group(2)}"
    except Exception:
        pass
    return ""


def _drm_active_mode() -> str:
    for st_p in sorted(glob.glob("/sys/class/drm/card*-*/status")):
        p = Path(st_p).parent
        if _read(p / "status") == "connected" and _read(p / "enabled") == "enabled":
            mode = _read(p / "modes").splitlines()
            if mode and re.fullmatch(r"\d{3,5}x\d{3,5}", mode[0].strip()):
                return mode[0].strip()
    return ""


def get_diagnostics(cfg: dict[str, Any]) -> dict[str, Any]:
    global _LAST_GS_APPLIED
    gdev = _gpu_dev()
    boot_info, gpu_base = get_boot_state(gdev)
    aid, aname = detect_running_app()
    saved = load_game_upscalers()

    pid, exe, proton, api, penv, libs, ntsync_fd = None, "", "", "Unknown", {}, set(), False
    if aid:
        cands: list[tuple[int, int, str, dict[str, str]]] = []
        for proc in glob.glob("/proc/[0-9]*"):
            p = Path(proc)
            try:
                raw_e = (p / "environ").read_bytes()
                if f"SteamAppId={aid}".encode() not in raw_e and f"SteamGameId={aid}".encode() not in raw_e:
                    continue
                cmd = (p / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", "ignore").strip()
                if not proton and (m := re.search(r"/(?:common|compatibilitytools\.d)/([^/]+)/proton\b", cmd)):
                    proton = m.group(1).strip("'\"")
                lc = cmd.lower()
                if ".exe" not in lc or any(s in lc for s in ("steam.exe", "crashpad", "services.exe", "plugplay.exe", "svchost.exe", "rpcss.exe", "conhost.exe", "winedevice.exe", "tabtip.exe")):
                    continue
                emap = dict(kv.decode("utf-8", "ignore").split("=", 1) for kv in raw_e.split(b"\x00") if b"=" in kv)
                rss = next((int(sl.split()[1]) for sl in _read(p / "status").splitlines() if sl.startswith("VmRSS:") and sl.split()[1].isdigit()), 0)
                cands.append((rss, int(p.name), cmd.split(".exe", 1)[0].replace("\\", "/").split("/")[-1] + ".exe", emap))
            except OSError:
                continue
        if cands:
            _, pid, exe, penv = max(cands, key=lambda x: x[0])
            proton = (proton or next((Path(pt).name for pt in penv.get("STEAM_COMPAT_TOOL_PATHS", "").split(":") if "proton" in pt.lower() or "cachy" in pt.lower()), "")).strip("'\"")
            libs = {ln.split()[-1].replace("\\", "/").split("/")[-1].lower() for ln in _read(Path(f"/proc/{pid}/maps")).splitlines() if len(ln.split()) >= 6}
            ntsync_fd = any(os.path.islink(f) and "ntsync" in os.readlink(f).lower() for f in glob.glob(f"/proc/{pid}/fd/*"))
            api = "DX12 (VKD3D)" if any("d3d12" in l or "vkd3d" in l for l in libs) else "DX11/9 (DXVK)" if any("d3d11" in l or "dxvk" in l for l in libs) else "Vulkan"

    is_ge = any(t in proton.lower() for t in ("ge-proton", "cachyos", "proton-em", "tkg"))
    wl_ok = any("winewayland" in l for l in libs)
    gs = normalize_upscaler(((saved.get(aid) if (aid and aid in saved) else saved.get("_default")) or {}).get("settings"))
    fres, gsup = gs["force_render_res"], gs["gamescope_upscaler"]
    if pid and gsup != "default":
        gs_key = (pid, gsup, int(gs.get("gamescope_sharpness", 5)))
        if _LAST_GS_APPLIED != gs_key:
            apply_gamescope_live(gs)
            _LAST_GS_APPLIED = gs_key

    gs_live = _read_gamescope_state()
    base_disp = (
        _xrandr_current(":0")
        or _drm_active_mode()
        or (m_mc.group(1) if (m_mc := re.search(r":(\d+x\d+)", _read(Path("/home/deck/.config/gamescope/modes.cfg")))) else "")
    )
    disp_res = f"{base_disp}@{gs_live['refresh_hz']}" if (base_disp and gs_live.get("refresh_hz")) else base_disp
    win_res = ""
    if aid and not wl_ok and Path("/usr/bin/xwininfo").is_file():
        best_area = 0
        for d in (":1", ":0"):
            try:
                xw = subprocess.run([*_deck_env({"DISPLAY": d}), "/usr/bin/xwininfo", "-root", "-tree"], capture_output=True, text=True, timeout=1.0).stdout
                for ln in xw.splitlines():
                    if f"steam_app_{aid}" in ln and (m_w := re.search(r"\b(\d{3,5})x(\d{3,5})\+\d+\+\d+", ln)):
                        w, h = int(m_w.group(1)), int(m_w.group(2))
                        if w * h > best_area:
                            best_area, win_res = w * h, f"{w}x{h}"
                if win_res:
                    break
            except Exception:
                pass
    if aid and not wl_ok and not win_res:
        win_res = _xrandr_current(":1")
    if aid and wl_ok and base_disp:
        win_res = base_disp

    hw_telemetry = _read_hw_telemetry(gdev)
    all_c, _, z4c_c = _hybrid_cpus()
    if cfg["cpu.hybrid_pin_background"] and z4c_c:
        _pin_bg_procs(z4c_c)

    hw: list[dict[str, str]] = []
    uv, sclk, mclk = cfg["gpu.vddgfx_offset_mv"], cfg["gpu.sclk_max_mhz"], cfg["gpu.mclk_max_mhz"]
    if uv != 0 or sclk != 2450 or mclk != 1125:
        real_od = _read_gpu_od(gdev) if gpu_base["od_active"] else {}
        od_ok = bool(gpu_base["od_active"] and real_od.get("sclk_max") == sclk and real_od.get("mclk_max") == mclk and real_od.get("vddgfx_offset_mv") == uv)
        od_detail = (
            f"{real_od.get('vddgfx_offset_mv', uv)} mV · {real_od.get('sclk_max', sclk)} MHz GPU · {real_od.get('mclk_max', mclk)} MHz VRAM"
            if gpu_base["od_active"]
            else "Enable OverDrive Unlock in Bootloader & reboot."
        )
        hw.append({"label": "GPU OverDrive", "status": "active" if od_ok else "inactive", "detail": od_detail})
    if cfg["gpu.power_cap_w"] != 110 or cfg["gpu.power_profile"] != "default":
        ghw = _gpu_hwmon(gdev)
        raw_cap = _read(ghw / "power1_cap") if ghw else ""
        real_w = int(raw_cap) // 1_000_000 if raw_cap.isdigit() else cfg["gpu.power_cap_w"]
        real_prof = _read_gpu_profile(gdev) or cfg["gpu.power_profile"]
        prof_ok = real_w == cfg["gpu.power_cap_w"] and bool(re.search(rf"\b{GPU_PROFILES[cfg['gpu.power_profile']]}\s+[A-Z0-9_]+\s*\*", _read(gdev / "pp_power_profile_mode")))
        hw.append({"label": "GPU Power & Profile", "status": "active" if prof_ok else "inactive", "detail": f"{real_w} W TGP · {real_prof}"})

    scx, scx_on = cfg["cpu.scx_scheduler"], _run_q(["pgrep", "-x", "scx_lavd"]) == 0
    dyn_epp_on = _read(Path("/sys/devices/system/cpu/amd_pstate/dynamic_epp")) == "enabled"
    real_epp = "dynamic" if dyn_epp_on else (_read(Path("/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference")) or cfg["cpu.epp"])
    scx_2ms = scx_on and any("slice-max-us" in _read(Path(p) / "cmdline").replace("\x00", " ") for p in glob.glob("/proc/[0-9]*") if _read(Path(p) / "comm") == "scx_lavd")
    if scx != "off" and not scx_on:
        hw.append({"label": "Hybrid Scheduler (scx_lavd)", "status": "inactive", "detail": f"'{scx}' selected, daemon not running."})
    elif scx != "off" or cfg["cpu.stapm_limit_w"] != 28 or cfg["cpu.epp"] != "balance_performance":
        stapm_lbl = f" ({cfg['cpu.stapm_time_s']}s)" if cfg["cpu.stapm_time_s"] != "auto" else ""
        slice_lbl = " · 2ms slice" if scx_2ms else ""
        hw.append({"label": "CPU Power & Scheduler", "status": "active", "detail": f"{cfg['cpu.stapm_limit_w']}/{cfg['cpu.slow_limit_w']}/{cfg['cpu.fast_limit_w']} W{stapm_lbl} · EPP '{real_epp}' · {scx if scx_on else 'EEVDF'}{slice_lbl}"})
    if cfg["cpu.hybrid_pin_background"] or cfg["cpu.irq_pin_zen4c"]:
        cg_ok = not cfg["cpu.hybrid_pin_background"] or Path("/etc/systemd/system/plugin_loader.service.d/optml-zen4c.conf").is_file()
        hw.append({"label": "Zen 4c Isolation", "status": "active" if cg_ok else "inactive", "detail": "Cgroup v2 AllowedCPUs + steamwebhelper & I/O IRQs pinned to Zen 4c." if cg_ok else "Re-apply to activate cgroup v2 drop-ins."})
    if cfg["cpu.disable_c3"]:
        c3_ok = _read(Path("/sys/devices/system/cpu/cpu0/cpuidle/state3/disable")) == "1"
        hw.append({"label": "CPU Deep C3 Disabled", "status": "active" if c3_ok else "inactive", "detail": "C3 (350 µs) disabled; C1/C2 (1–18 µs) active." if c3_ok else "C3 still enabled."})
    if cfg["sys.pcie_mrrs_4096"]:
        mrrs_vals = [(lbl, _pcie_mrrs(pdev)) for lbl, pdev in _pcie_mrrs_targets(gdev)]
        mrrs_ok = bool(mrrs_vals) and all(v == 4096 for _, v in mrrs_vals)
        hw.append({"label": "PCIe 4096 B DMA Reads", "status": "active" if mrrs_ok else "inactive", "detail": " · ".join(f"{l}: {v or '?'}B" for l, v in mrrs_vals)})
    if cfg["ssd.nvme_low_latency"]:
        nqos_v = _read(Path("/sys/class/nvme/nvme0/power/pm_qos_latency_tolerance_us"))
        rq_v = _read(Path("/sys/block/nvme0n1/queue/rq_affinity"))
        nv_ok = nqos_v == "0" and rq_v == "2"
        hw.append({"label": "NVMe Zero-Stutter I/O", "status": "active" if nv_ok else "inactive", "detail": f"APST QoS {nqos_v or '?'} µs · rq_affinity={rq_v or '?'} · wbt=0 · RA=256K"})
    if cfg["sys.mem_latency_tune"]:
        defrag_ok = "[never]" in _read(Path("/sys/kernel/mm/transparent_hugepage/defrag"))
        ttl_v = _read(Path("/sys/kernel/mm/lru_gen/min_ttl_ms"))
        wb_v = _read(Path("/proc/sys/vm/watermark_boost_factor"))
        hw.append({"label": "VM / THP / MGLRU Anti-Stutter", "status": "active" if (defrag_ok and ttl_v == "1000" and wb_v == "0") else "inactive", "detail": f"THP defrag=never · shmem=within_size · MGLRU TTL {ttl_v}ms · kswapd boost={wb_v}"})
    if cfg["sys.net_bbr"]:
        cc = _read(Path("/proc/sys/net/ipv4/tcp_congestion_control"))
        qd = _read(Path("/proc/sys/net/core/default_qdisc"))
        hw.append({"label": "Network TCP BBR + FQ", "status": "active" if cc == "bbr" else "inactive", "detail": f"CC={cc} · qdisc={qd}"})

    rapl_ok = any((Path(p).stat().st_mode & 0o004) != 0 for p in glob.glob("/sys/class/powercap/intel-rapl:*/energy_uj"))
    hw.append({"label": "Overlay CPU Watt Sensor", "status": "active" if rapl_ok else ("inactive" if cfg["sys.cpu_power_sensor_fix"] else "off"), "detail": "RAPL readable by Steam Overlay." if rapl_ok else "Locked (0.0W in Overlay)."})
    if boot_info["hdmi_frl_active"] or boot_info["grub_hdmi_frl"]:
        hw.append({"label": "Legacy HDMI FRL Flag", "status": "inactive", "detail": "amdgpu.dcfeaturemask=0x402 active — remove in Bootloader & reboot to fix 5 FPS stalls & restore VRR."})
    if boot_info["grub_mitigations_off"] or boot_info["mitigations_off_active"]:
        hw.append({"label": "CPU Mitigations Bypass", "status": "active" if boot_info["mitigations_off_active"] else "inactive", "detail": "Active (mitigations=off: STIBP/IBPB/SRSO/VMSCAPE bypassed)." if boot_info["mitigations_off_active"] else "Reboot required to activate mitigations=off."})
    elif boot_info["grub_srso_off"] or boot_info["srso_off_active"]:
        hw.append({"label": "Zen 4 SRSO Bypass", "status": "active" if boot_info["srso_off_active"] else "inactive", "detail": "Active." if boot_info["srso_off_active"] else "Reboot required."})

    recs: list[dict[str, str]] = []
    if not boot_info["mitigations_off_active"] and not boot_info["grub_mitigations_off"]:
        recs.append({"label": "CPU Mitigations (STIBP / IBPB)", "status": "tip", "detail": "Hardware → Bootloader: enable 'Disable All CPU Mitigations' (+2–6% free Zen 4/4c perf/watt)."})
    if cfg["cpu.scx_scheduler"] in ("off", "performance"):
        recs.append({"label": "Hybrid Scheduler Efficiency", "status": "tip", "detail": "Hardware → CPU: switch scx_lavd to 'LAVD Autopilot' for core compaction & higher Zen 4 boost under 30 W STAPM."})
    if cfg["cpu.scx_scheduler"] != "off" and not cfg["cpu.scx_low_latency"]:
        recs.append({"label": "scx_lavd 2 ms Low-Latency Slice", "status": "tip", "detail": "Hardware → CPU: enable 'LAVD 2 ms Low-Latency Slice' to cut max scheduling slice from 5 ms to 2 ms."})
    if Path("/sys/devices/system/cpu/amd_pstate/dynamic_epp").exists() and cfg["cpu.epp"] == "balance_performance":
        recs.append({"label": "Dynamic Auto-EPP Available", "status": "tip", "detail": "Hardware → CPU: switch EPP to 'Dynamic Auto-EPP' for per-core adaptive efficiency."})
    if cfg["cpu.stapm_time_s"] == "auto" or (str(cfg["cpu.stapm_time_s"]).isdigit() and int(cfg["cpu.stapm_time_s"]) < 1200):
        recs.append({"label": "Short CPU STAPM Window", "status": "tip", "detail": "Hardware → CPU: raise STAPM Window to 1800–3600 s to sustain 43 W Slow PPT longer."})
    if cfg["gpu.power_profile"] in ("default", "3d_fullscreen"):
        recs.append({"label": "GPU Infinity Cache (FCLK) Profile", "status": "tip", "detail": "Hardware → GPU: try 'OPTML Custom (GFX + FCLK)' for steadier FCLK frametimes with 2 W idle."})
    if not cfg["sys.pcie_mrrs_4096"]:
        recs.append({"label": "PCIe MaxReadReq Capped at 512 B", "status": "tip", "detail": "Hardware → PCIe & Latency: enable 'PCIe 4096 B DMA Reads' (8× larger GPU ReBAR/GTT & NVMe read bursts)."})
    if not cfg["ssd.nvme_low_latency"]:
        recs.append({"label": "NVMe 100 ms Deep Sleep (APST)", "status": "tip", "detail": "Hardware → Memory & SSD: enable 'NVMe Zero-Stutter I/O' (sets APST QoS to 0 µs + rq_affinity=2)."})
    if not cfg["cpu.hybrid_pin_background"]:
        recs.append({"label": "Zen 4c Background Isolation", "status": "tip", "detail": "Hardware → CPU: enable 'Pin Background to Zen 4c' to keep daemons & steamwebhelper off Zen 4."})
    if not cfg["sys.net_bbr"]:
        recs.append({"label": "TCP BBR Low-Jitter Networking", "status": "tip", "detail": "Hardware → PCIe & Latency: enable 'TCP BBR + Fair Queue' for lower online ping jitter & faster downloads."})
    if not cfg["proton.radv_transfer_queue"]:
        recs.append({"label": "Async GPU DMA Queue", "status": "tip", "detail": "Proton → Vulkan: enable 'Async GPU DMA Queue' (Mesa 26.2 offloads texture uploads to SDMA)."})

    dwh = base_disp
    gm: list[dict[str, str]] = []
    def gitem(lbl: str, conf: bool, state: str, detail: str, arm_m: str) -> None:
        if conf:
            gm.append({"label": lbl, "status": state if pid else "standby", "detail": detail if pid else arm_m})

    want_fid = GS_FILTER_IDS.get(gsup, 0)
    want_fname = GS_FILTER_NAMES.get(want_fid, gsup.upper())
    real_fid = gs_live.get("filter_id")
    real_fname = gs_live.get("filter_name") or want_fname
    real_sharp = gs_live.get("sharpness")
    fsr_fb = gs_live.get("fsr_feedback")
    sub_native = bool(win_res and dwh and win_res != dwh)
    sharp_txt = f" (Sharp {real_sharp})" if (real_fname in ("FSR", "NIS", "SGSR") and real_sharp is not None) else ""
    hw_txt = " · HW Verified" if fsr_fb == 1 else ""
    if sub_native and (real_fid is None or real_fid == want_fid):
        gs_st, gs_dt = "active", f"{win_res} → {disp_res or dwh} · {real_fname}{sharp_txt}{hw_txt}"
    elif sub_native:
        gs_st, gs_dt = "inactive", f"{win_res} → {disp_res or dwh} · Gamescope is {real_fname} (wanted {want_fname})"
    elif fres == "native":
        gs_st, gs_dt = "na", f"Rendering at native {dwh or 'res'} — upscaler activates only below native."
    else:
        gs_st, gs_dt = "inactive", f"Rendering at native {dwh or 'res'} (wanted {fres}) — lower in-game res or restart game."
    gitem("Gamescope Upscaler", fres != "native" or gsup != "default", gs_st, gs_dt, f"Armed ({fres}, {want_fname})")
    cas_ok = any("vkbasalt" in l for l in libs)
    gitem("FidelityFX CAS", gs["cas_sharpen"] > 0, "active" if cas_ok else "inactive", f"Active ({gs['cas_sharpen']}%)" if cas_ok else ("Select GE-Proton & restart game." if not is_ge else "Restart game."), f"Armed ({gs['cas_sharpen']}%)")

    fsr4_env = penv.get("PROTON_FSR4_UPGRADE") == "1"
    fsr4_dll = any(x in l for l in libs for x in ("amdxcffx", "amd_fidelityfx", "ffx_fsr"))
    if is_ge and fsr4_env and fsr4_dll:
        fsr4_st, fsr4_dt = "active", "Active (INT8)."
    elif is_ge and fsr4_env:
        fsr4_st, fsr4_dt = "na", "Game has no built-in FSR 3.1 SDK."
    else:
        fsr4_st, fsr4_dt = "inactive", "Select GE-Proton & restart game." if not is_ge else "Restart game to apply."
    gitem("FSR 4 AI (RDNA3)", bool(gs["fsr4_rdna3"]), fsr4_st, fsr4_dt, "Armed (GE-Proton DX12).")

    fsr3_env = penv.get("PROTON_FSR3_UPGRADE") == "1"
    fsr3_dll = any(x in l for l in libs for x in ("amd_fidelityfx", "ffx_", "libxess"))
    if is_ge and fsr3_dll:
        fsr3_st, fsr3_dt = "active", "SDK DLL loaded."
    elif is_ge and fsr3_env:
        fsr3_st, fsr3_dt = "na", "Game has no FSR 3.1 / XeSS DLLs."
    else:
        fsr3_st, fsr3_dt = "inactive", "Select GE-Proton & restart game." if not is_ge else "Restart game to apply."
    gitem("FSR 3.1 / XeSS DLLs", bool(gs["upscaler_dll_upgrade"]), fsr3_st, fsr3_dt, "Armed (GE-Proton).")

    hvv_env = "no_upload_hvv" in penv.get("VKD3D_CONFIG", "")
    if hvv_env and "DX12" in api:
        vram_st, vram_dt = "active", "Active (no_upload_hvv)."
    elif hvv_env:
        vram_st, vram_dt = "na", f"DX12 only (game uses {api})."
    else:
        vram_st, vram_dt = "inactive", "Restart game."
    gitem("8 GB VRAM Guard", bool(cfg["proton.vkd3d_8gb_vram"]), vram_st, vram_dt, "Armed (DX12).")

    radv_w = [f for k, f in (("proton.radv_nircache", "nircache"), ("proton.radv_transfer_queue", "transfer_queue")) if cfg[k]]
    radv_ok = (not cfg["proton.radv_nircache"] or "nircache" in penv.get("RADV_PERFTEST", "")) and (
        not cfg["proton.radv_transfer_queue"] or "transfer_queue" in penv.get("RADV_EXPERIMENTAL", "") or "transfer_queue" in penv.get("RADV_PERFTEST", "")
    )
    radv_active_s = " · ".join(
        p for p in (
            f"PERFTEST={penv.get('RADV_PERFTEST')}" if penv.get("RADV_PERFTEST") else "",
            f"EXPERIMENTAL={penv.get('RADV_EXPERIMENTAL')}" if penv.get("RADV_EXPERIMENTAL") else "",
        ) if p
    )
    gitem("Mesa RADV Tweaks", bool(radv_w), "active" if radv_ok else "inactive", radv_active_s if radv_ok else "Restart game.", f"Armed ({','.join(radv_w)}).")

    if cfg["proton.mesa_anti_lag"] == "force_on":
        byp = bool(pid and penv.get("DISABLE_LAYER_MESA_ANTI_LAG") == "1")
        al_ok = not byp and (any("anti_lag" in l for l in libs) or penv.get("DXVK_LATENCY_SLEEP") == "1")
        gitem("Anti-Lag 2 + Low-Latency", True, "na" if byp else ("active" if al_ok else "inactive"), "Paused while FSR 4 INT8 is enabled." if byp else ("Active (1-frame queue + sleep)." if al_ok else "Restart game."), "Forced ON.")

    gitem("Kernel 7.2 NTSync", bool(cfg["proton.ntsync"]), "active" if ntsync_fd else "inactive", "Active (/dev/ntsync)." if ntsync_fd else "Restart game.", "Armed.")

    in_gamescope_sess = penv.get("XDG_CURRENT_DESKTOP") == "gamescope" or penv.get("DESKTOP_SESSION") == "gamescope-wayland"
    if wl_ok:
        wl_st, wl_dt = "active", "Active (winewayland.drv)."
    elif in_gamescope_sess and penv.get("PROTON_ENABLE_WAYLAND") == "1":
        wl_st, wl_dt = "na", "Gaming Mode uses Gamescope WSI (XWayland) — Wine Wayland applies in Desktop Mode."
    else:
        wl_st, wl_dt = "inactive", "Select GE-Proton & restart game." if not is_ge else "Restart game to activate."
    gitem("Native Wine Wayland", bool(cfg["proton.wayland"]), wl_st, wl_dt, "Armed (Desktop Mode · GE-Proton).")

    return {"running_app_id": aid, "running_app_name": aname, "game_pid": pid, "game_exe": exe, "proton_used": proton, "is_ge_proton_used": is_ge, "graphics_api": api, "display_res": disp_res, "window_res": win_res, "gamescope_filter": real_fname, "gamescope_sharpness": real_sharp, "gamescope_fsr_feedback": fsr_fb, "hw_telemetry": hw_telemetry, "hardware_items": hw, "game_items": gm, "recommendations": recs}


# --- Decky Plugin Class ---

class Plugin:
    runtime_cfg: dict[str, Any] | None = None
    lock: asyncio.Lock
    ge_task: asyncio.Task | None = None
    ge_install_state: dict[str, Any]

    async def _main(self) -> None:
        self.lock = asyncio.Lock()
        self.ge_install_state = {"status": "idle", "pct": 0, "detail": "", "tag": "", "already_present": False}
        self.runtime_cfg = await asyncio.to_thread(load_config)

    async def _unload(self) -> None:
        if self.ge_task and not self.ge_task.done():
            self.ge_task.cancel()

    def _resp(self, warnings: list[str] | None = None, preset: dict[str, Any] | None = None) -> dict[str, Any]:
        saved = load_config()
        eff = normalize_config(self.runtime_cfg) if self.runtime_cfg is not None else saved
        boot_info, gpu_info = get_boot_state(_gpu_dev())
        out: dict[str, Any] = {
            "ok": True,
            "warnings": warnings or [],
            "state": {
                "config": saved,
                "active_config": eff,
                "stock": stock_config(),
                "is_temp_active": eff != saved,
                "user_presets": load_presets(),
                "proton_runtime": get_proton_runtime_info(),
                "diagnostics": get_diagnostics(eff),
                "ge_install": dict(self.ge_install_state),
                "last_safe_reason": _read(SAFE_REASON_PATH) if SAFE_REASON_PATH.is_file() else None,
                "boot": boot_info,
                "gpu": gpu_info,
            },
        }
        if preset is not None:
            out["preset"] = preset
        return out

    async def _run(self, fn: Any) -> dict[str, Any]:
        async with self.lock:
            try:
                return await asyncio.to_thread(fn)
            except Exception as exc:
                try:
                    import decky
                    decky.logger.error(f"OPTML error: {exc}")
                except Exception:
                    pass
                return {"ok": False, "error": str(exc)}

    def _apply_cfg(self, cfg: dict[str, Any], persist: bool) -> list[str]:
        norm = normalize_config(cfg)
        warnings = apply_config(norm, force_od_reset=True)
        self.runtime_cfg = norm
        if persist:
            _atomic_json(CONFIG_PATH, norm)
            _write_unclean(0)
            SAFE_REASON_PATH.unlink(missing_ok=True)
        return warnings

    async def get_state(self) -> dict[str, Any]:
        return await self._run(self._resp)

    async def apply_settings(self, updates: dict[str, Any], persist: bool = True) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            base = dict(self.runtime_cfg or load_config())
            for k, v in updates.items():
                if k in SCHEMA:
                    base[k] = _parse(k, v, SCHEMA)
            return self._resp(self._apply_cfg(base, persist))
        return await self._run(work)

    async def save_preset(self, draft_cfg: dict[str, Any], name: str = "", preset_id: str | None = None) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            base = {**(self.runtime_cfg or load_config()), **(draft_cfg or {})}
            return self._resp(preset=save_preset(base, name=name, preset_id=preset_id))
        return await self._run(work)

    async def load_preset(self, preset_id: str, persist: bool = True) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            entry = next((p for p in load_presets() if p["id"] == preset_id), None)
            if entry is None:
                raise ValueError("Preset not found.")
            return self._resp(self._apply_cfg(entry["config"], persist), preset=entry)
        return await self._run(work)

    async def rename_preset(self, preset_id: str, new_name: str) -> dict[str, Any]:
        return await self._run(lambda: self._resp(preset=rename_preset(preset_id, new_name)))

    async def delete_preset(self, preset_id: str) -> dict[str, Any]:
        return await self._run(lambda: (delete_preset(preset_id), self._resp())[1])

    async def reset_stock(self, reset_bootloader: bool = False) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            warnings = reset_all(reset_bootloader=reset_bootloader)
            self.runtime_cfg = stock_config()
            return self._resp(warnings)
        return await self._run(work)

    async def set_boot_flag(self, flag_key: str, enable: bool) -> dict[str, Any]:
        return await self._run(lambda: (set_boot_flag(flag_key, enable), self._resp())[1])

    async def update_game_upscaler(self, app_id: str, updates: dict[str, Any], game_name: str = "") -> dict[str, Any]:
        return await self._run(lambda: (set_game_upscaler(app_id, updates, game_name), self._resp())[1])

    async def reset_game_upscaler(self, app_id: str) -> dict[str, Any]:
        return await self._run(lambda: (reset_game_upscaler(app_id), self._resp())[1])

    async def install_ge_proton(self) -> dict[str, Any]:
        if self.ge_task and not self.ge_task.done():
            return await self.get_state()
        self.ge_install_state = {"status": "checking", "pct": 2, "detail": "Checking GitHub...", "tag": "", "already_present": False}

        def progress(status: str, pct: int, detail: str, tag: str = "") -> None:
            self.ge_install_state = {"status": status, "pct": pct, "detail": detail, "tag": tag, "already_present": self.ge_install_state.get("already_present", False)}

        async def bg() -> None:
            try:
                res = await asyncio.to_thread(install_latest_ge_proton, progress)
                self.ge_install_state["already_present"] = bool(res.get("already_present"))
                if res.get("installed"):
                    self.ge_install_state["tag"] = str(res["installed"])
            except Exception as exc:
                self.ge_install_state = {"status": "error", "pct": 0, "detail": str(exc), "tag": "", "already_present": False}

        self.ge_task = asyncio.create_task(bg())
        return await self.get_state()

    async def restart_steam_client(self) -> dict[str, Any]:
        try:
            uid, _, _ = _deck_user()
            rt = f"/run/user/{uid}"
            subprocess.Popen(["sudo", "-n", "-u", "deck", "env", f"XDG_RUNTIME_DIR={rt}", f"DBUS_SESSION_BUS_ADDRESS=unix:path={rt}/bus", "systemctl", "--user", "restart", "steam-launcher.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    async def reboot_system(self) -> dict[str, Any]:
        try:
            subprocess.Popen(["systemctl", "reboot"])
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}


# --- Systemd Lifecycle Hooks (No User CLI) ---


def ensure_decky_compat() -> None:
    """Zero-overhead self-healing check (runs once 45s post-boot): keeps Decky matched to SteamUI (Webpack vs ESModule)."""
    try:
        uid, gid, home = _deck_user()
        deck_user = pwd.getpwuid(uid).pw_name
        cef_flag = home / ".steam" / "steam" / ".cef-enable-remote-debugging"
        if cef_flag.parent.is_dir() and not cef_flag.exists():
            cef_flag.touch()
            os.chown(cef_flag, uid, gid)

        idx_path = next((p for p in (home / ".local/share/Steam/steamui/index.html", home / ".steam/steam/steamui/index.html") if p.is_file()), None)
        if not idx_path:
            return
        need_v4 = 'type="module"' in idx_path.read_text("utf-8", errors="ignore")
        loader_bin = home / "homebrew/services/PluginLoader"
        ver_str = _read(home / "homebrew/services/.loader.version")
        m = re.match(r"^v(\d+)", ver_str)
        major = int(m.group(1)) if m else 0
        if loader_bin.is_file() and os.access(loader_bin, os.X_OK):
            if (need_v4 and major >= 4) or (not need_v4 and 0 < major < 4):
                return

        url = (
            "https://github.com/SteamDeckHomebrew/decky-installer/raw/main/cli/install_prerelease.sh"
            if need_v4
            else "https://github.com/SteamDeckHomebrew/decky-installer/raw/main/cli/install_release.sh"
        )
        tmp = Path("/tmp/optml-decky-sync.sh")
        try:
            dl = subprocess.run(["curl", "-fsSL", "--connect-timeout", "5", "--max-time", "60", url, "-o", str(tmp)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if dl.returncode != 0 or not tmp.is_file():
                return
            os.chmod(tmp, 0o755)
            env = {**os.environ, "SUDO_USER": deck_user, "USER": deck_user, "HOME": str(home)}
            args = [str(tmp), "prerelease"] if need_v4 else [str(tmp)]
            subprocess.run(args, env=env, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finally:
            tmp.unlink(missing_ok=True)

        plugin_dir = home / "homebrew/plugins/OPTML"
        if plugin_dir.is_dir():
            for root_d, dirs, files in os.walk(plugin_dir):
                os.chown(root_d, 0, 0)
                for fn in files:
                    os.chown(os.path.join(root_d, fn), 0, 0)
            os.chmod(plugin_dir, 0o755)
            if (plugin_dir / "dist").is_dir():
                os.chmod(plugin_dir / "dist", 0o755)
            if (plugin_dir / "main.py").is_file():
                os.chmod(plugin_dir / "main.py", 0o755)
        _run_q(["systemctl", "restart", "plugin_loader.service"])
    except Exception:
        pass


def auto_update() -> bool:
    """Check GitHub for a newer OPTML commit (ETag-cached, ~0 overhead) and atomically update plugin files."""
    import py_compile, tempfile, urllib.error

    try:
        repo = os.environ.get("OPTML_REPO", "RuneMolzen/OPTML-Steam-Machine").strip()
        ref = os.environ.get("OPTML_REF", "main").strip()
        sha_path, etag_path = STATE / "installed_sha", STATE / "github_etag"
        local_sha = _read(sha_path)
        etag = _read(etag_path) if local_sha else ""

        headers = {"Accept": "application/vnd.github.sha", "User-Agent": "OPTML-Steam-Machine"}
        if etag:
            headers["If-None-Match"] = etag
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/commits/{ref}", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                remote_sha = resp.read().decode("utf-8", "ignore").strip()
                new_etag = (resp.headers.get("ETag") or "").strip()
        except urllib.error.HTTPError as e:
            if e.code == 304:
                return False
            return False

        if not re.fullmatch(r"[0-9a-f]{40}", remote_sha):
            return False
        STATE.mkdir(parents=True, exist_ok=True)
        if remote_sha == local_sha:
            if new_etag and new_etag != etag:
                etag_path.write_text(new_etag + "\n", "utf-8")
            return False

        _, _, home = _deck_user()
        plugin_dir = home / "homebrew/plugins/OPTML"
        dist_dir = plugin_dir / "dist"
        if not plugin_dir.is_dir():
            return False

        with tempfile.TemporaryDirectory(prefix="optml-upd-") as td:
            tgz = Path(td) / "src.tar.gz"
            dl = subprocess.run(
                ["curl", "-fsSL", "--connect-timeout", "5", "--max-time", "45", f"https://codeload.github.com/{repo}/tar.gz/{remote_sha}", "-o", str(tgz)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if dl.returncode != 0 or not tgz.is_file():
                return False
            with tarfile.open(tgz, "r:gz") as tf:
                tf.extractall(td)
            roots = [p for p in Path(td).iterdir() if p.is_dir()]
            if not roots:
                return False
            src_pkg = roots[0] / "decky-optml"
            files_map = [
                (src_pkg / "plugin.json", plugin_dir / "plugin.json", 0o644),
                (src_pkg / "package.json", plugin_dir / "package.json", 0o644),
                (src_pkg / "main.py", plugin_dir / "main.py", 0o755),
                (src_pkg / "dist/index.js", dist_dir / "index.js", 0o644),
            ]
            for src, _, _ in files_map:
                if not src.is_file() or src.stat().st_size == 0:
                    return False
            py_compile.compile(str(src_pkg / "main.py"), doraise=True)

            dist_dir.mkdir(parents=True, exist_ok=True)
            for src, dst, mode in files_map:
                tmp_dst = dst.with_suffix(dst.suffix + ".tmp")
                shutil.copyfile(src, tmp_dst)
                os.chown(tmp_dst, 0, 0)
                os.chmod(tmp_dst, mode)
                os.replace(tmp_dst, dst)
            os.chown(plugin_dir, 0, 0)
            os.chown(dist_dir, 0, 0)
            os.chmod(plugin_dir, 0o755)
            os.chmod(dist_dir, 0o755)

        sha_path.write_text(remote_sha + "\n", "utf-8")
        if new_etag:
            etag_path.write_text(new_etag + "\n", "utf-8")
        _run_q([sys.executable, str(plugin_dir / "main.py"), "sync-hooks"])
        ensure_decky_compat()
        _run_q(["systemctl", "restart", "plugin_loader.service"])
        return True
    except Exception:
        return False


if __name__ == "__main__":
    act = sys.argv[1] if len(sys.argv) > 1 else ""
    if act == "boot":
        boot_or_resume_apply(True)
    elif act == "resume":
        boot_or_resume_apply(False)
    elif act == "mark-stable":
        _write_unclean(0)
        cfg = load_config()
        if cfg.get("cpu.hybrid_pin_background"):
            _, _, z4c_c = _hybrid_cpus()
            if z4c_c:
                _pin_bg_procs(z4c_c)
        ensure_decky_compat()
    elif act == "auto-update":
        auto_update()
    elif act == "sync-hooks":
        apply_proton_settings(load_config())
    elif act == "factory-reset-guard":
        factory_reset_guard()
    elif act == "init":
        if not CONFIG_PATH.is_file():
            reset_all(False)
        else:
            apply_config(load_config(), force_od_reset=False)
        set_boot_flag("hdmi-frl", False)
        set_boot_flag("overdrive", True)
    elif act == "uninstall":
        reset_all(True)

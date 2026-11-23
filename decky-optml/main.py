import asyncio
import importlib.util
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import decky

OPTML_SCRIPT = "/etc/optml/optml.py"


def _load_optml_module():
    optml_path = Path(OPTML_SCRIPT)
    spec = importlib.util.spec_from_file_location("optml_core", str(optml_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {optml_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sudo_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sudo", "-n", "/usr/bin/python3", OPTML_SCRIPT, *args],
        capture_output=True,
        text=True,
        check=True,
    )


class Plugin:
    optml: Any = None
    runtime_cfg: dict[str, Any] | None = None
    lock: asyncio.Lock

    async def _main(self):
        self.lock = asyncio.Lock()
        try:
            self.optml = await asyncio.to_thread(_load_optml_module)
            self.runtime_cfg = await asyncio.to_thread(self.optml.load_config)
        except Exception as exc:
            decky.logger.error(f"Failed to initialize OPTML backend: {exc}")

    async def _unload(self):
        pass

    def _ensure_loaded(self):
        if self.optml is None:
            self.optml = _load_optml_module()
        if self.runtime_cfg is None:
            self.runtime_cfg = self.optml.load_config()

    def _build_response(self, warnings: list[str] | None = None) -> dict[str, Any]:
        self._ensure_loaded()
        if os.geteuid() == 0:
            state = self.optml.get_full_state()
        else:
            cp = _sudo_cli(["status", "--json"])
            state = json.loads(cp.stdout)
        saved_cfg = state["config"]
        active_cfg = dict(self.runtime_cfg) if self.runtime_cfg is not None else dict(saved_cfg)
        # Remove any deprecated keys not in current schema
        active_cfg = {k: active_cfg.get(k, v) for k, v in saved_cfg.items()}
        state["active_config"] = active_cfg
        state["is_temp_active"] = active_cfg != saved_cfg
        return {
            "ok": True,
            "warnings": warnings or [],
            "state": state,
        }

    async def get_state(self) -> dict[str, Any]:
        async with self.lock:
            try:
                return await asyncio.to_thread(self._build_response)
            except Exception as exc:
                decky.logger.error(f"get_state error: {exc}")
                return {"ok": False, "error": str(exc)}

    async def apply_settings(self, updates: dict[str, Any], persist: bool = True) -> dict[str, Any]:
        async with self.lock:
            try:
                def _run():
                    self._ensure_loaded()
                    base = dict(self.runtime_cfg) if self.runtime_cfg else self.optml.load_config()
                    for k, raw_val in updates.items():
                        if k in self.optml.SCHEMA:
                            base[k] = self.optml.parse_value(k, raw_val)
                    if os.geteuid() == 0:
                        warnings = self.optml.apply_config(base, force_od_reset=True)
                        self.runtime_cfg = dict(base)
                        if persist:
                            self.optml.save_config(base)
                            self.optml.write_unclean_count(0)
                            self.optml.LAST_SAFE_REASON_PATH.unlink(missing_ok=True)
                    else:
                        cli_args = ["set"]
                        if not persist:
                            cli_args.append("--temp")
                        cli_args.extend(f"{k}={v}" for k, v in base.items() if k in self.optml.SCHEMA)
                        cp = _sudo_cli(cli_args)
                        warnings = [ln for ln in cp.stderr.splitlines() if ln.strip()]
                        self.runtime_cfg = dict(base)
                    return self._build_response(warnings)

                return await asyncio.to_thread(_run)
            except Exception as exc:
                decky.logger.error(f"apply_settings error: {exc}")
                return {"ok": False, "error": str(exc)}

    async def apply_preset(self, preset_name: str, persist: bool = True) -> dict[str, Any]:
        async with self.lock:
            try:
                def _run():
                    self._ensure_loaded()
                    if preset_name not in self.optml.PRESETS:
                        raise ValueError(f"Unknown preset '{preset_name}'")
                    cfg = dict(self.optml.PRESETS[preset_name])
                    if os.geteuid() == 0:
                        warnings = self.optml.apply_config(cfg, force_od_reset=True)
                        self.runtime_cfg = dict(cfg)
                        if persist:
                            self.optml.save_config(cfg)
                            self.optml.write_unclean_count(0)
                            self.optml.LAST_SAFE_REASON_PATH.unlink(missing_ok=True)
                    else:
                        cli_args = ["preset"]
                        if not persist:
                            cli_args.append("--temp")
                        cli_args.append(preset_name)
                        cp = _sudo_cli(cli_args)
                        warnings = [ln for ln in cp.stderr.splitlines() if ln.strip()]
                        self.runtime_cfg = dict(cfg)
                    return self._build_response(warnings)

                return await asyncio.to_thread(_run)
            except Exception as exc:
                decky.logger.error(f"apply_preset error: {exc}")
                return {"ok": False, "error": str(exc)}

    async def reset_stock(self) -> dict[str, Any]:
        async with self.lock:
            try:
                def _run():
                    self._ensure_loaded()
                    if os.geteuid() == 0:
                        self.optml.cmd_reset()
                    else:
                        _sudo_cli(["reset"])
                    self.runtime_cfg = self.optml.stock_config()
                    return self._build_response([])

                return await asyncio.to_thread(_run)
            except Exception as exc:
                decky.logger.error(f"reset_stock error: {exc}")
                return {"ok": False, "error": str(exc)}

    async def set_overdrive_boot(self, enable: bool) -> dict[str, Any]:
        async with self.lock:
            try:
                def _run():
                    self._ensure_loaded()
                    action = "enable" if enable else "disable"
                    if os.geteuid() == 0:
                        self.optml.cmd_overdrive_boot(action)
                    else:
                        _sudo_cli(["overdrive-boot", action])
                    return self._build_response([])

                return await asyncio.to_thread(_run)
            except Exception as exc:
                decky.logger.error(f"set_overdrive_boot error: {exc}")
                return {"ok": False, "error": str(exc)}

    async def reboot_system(self) -> dict[str, Any]:
        try:
            cmd = ["systemctl", "reboot"] if os.geteuid() == 0 else ["sudo", "-n", "systemctl", "reboot"]
            subprocess.Popen(cmd)
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

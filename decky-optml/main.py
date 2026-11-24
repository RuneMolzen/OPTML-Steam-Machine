import asyncio
import importlib.util
import json
import os
import subprocess
from collections.abc import Callable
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
    ge_task: asyncio.Task | None = None
    ge_install_state: dict[str, Any]

    async def _main(self):
        self.lock = asyncio.Lock()
        self.ge_install_state = {"status": "idle", "pct": 0, "detail": "", "tag": "", "already_present": False}
        try:
            self.optml = await asyncio.to_thread(_load_optml_module)
            self.runtime_cfg = await asyncio.to_thread(self.optml.load_config)
        except Exception as exc:
            decky.logger.error(f"Failed to initialize OPTML backend: {exc}")

    async def _unload(self):
        if self.ge_task and not self.ge_task.done():
            self.ge_task.cancel()

    def _ensure_loaded(self):
        if self.optml is None:
            self.optml = _load_optml_module()
        if self.runtime_cfg is None:
            self.runtime_cfg = self.optml.load_config()

    def _build_response(
        self,
        warnings: list[str] | None = None,
        saved_preset: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._ensure_loaded()
        if os.geteuid() == 0:
            state = self.optml.get_full_state(include_telemetry=False)
        else:
            cp = _sudo_cli(["status", "--json", "--no-telemetry"])
            state = json.loads(cp.stdout)
        saved_cfg = state["config"]
        active_cfg = dict(self.runtime_cfg) if self.runtime_cfg is not None else dict(saved_cfg)
        active_cfg = {k: active_cfg.get(k, v) for k, v in saved_cfg.items()}
        state["active_config"] = active_cfg
        state["is_temp_active"] = active_cfg != saved_cfg
        if state["is_temp_active"] and os.geteuid() == 0:
            state["diagnostics"] = self.optml.get_active_diagnostics(active_cfg)
        state["ge_install"] = dict(
            getattr(self, "ge_install_state", {"status": "idle", "pct": 0, "detail": "", "tag": "", "already_present": False})
        )
        resp: dict[str, Any] = {
            "ok": True,
            "warnings": warnings or [],
            "state": state,
        }
        if saved_preset is not None:
            resp["preset"] = saved_preset
        return resp

    async def _run_locked(self, label: str, fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        async with self.lock:
            try:
                return await asyncio.to_thread(fn)
            except Exception as exc:
                decky.logger.error(f"{label} error: {exc}")
                return {"ok": False, "error": str(exc)}

    def _apply_and_persist_cfg(self, cfg: dict[str, Any], persist: bool) -> list[str]:
        if os.geteuid() == 0:
            warnings = self.optml.apply_config(cfg, force_od_reset=True)
            self.runtime_cfg = dict(cfg)
            if persist:
                self.optml.save_config(cfg)
                self.optml.write_unclean_count(0)
                self.optml.LAST_SAFE_REASON_PATH.unlink(missing_ok=True)
            return warnings
        cli_args = ["set"]
        if not persist:
            cli_args.append("--temp")
        cli_args.extend(f"{k}={v}" for k, v in cfg.items() if k in self.optml.SCHEMA)
        cp = _sudo_cli(cli_args)
        self.runtime_cfg = dict(cfg)
        return [ln for ln in cp.stderr.splitlines() if ln.strip()]

    async def get_state(self) -> dict[str, Any]:
        return await self._run_locked("get_state", self._build_response)

    async def apply_settings(self, updates: dict[str, Any], persist: bool = True) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            base = dict(self.runtime_cfg) if self.runtime_cfg else self.optml.load_config()
            for k, raw_val in updates.items():
                if k in self.optml.SCHEMA:
                    base[k] = self.optml.parse_value(k, raw_val)
            warnings = self._apply_and_persist_cfg(base, persist)
            return self._build_response(warnings)

        return await self._run_locked("apply_settings", _work)

    async def save_preset(
        self,
        draft_cfg: dict[str, Any],
        name: str = "",
        preset_id: str | None = None,
    ) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            base = dict(self.runtime_cfg) if self.runtime_cfg else self.optml.load_config()
            if isinstance(draft_cfg, dict):
                for k, raw_val in draft_cfg.items():
                    if k in self.optml.SCHEMA:
                        base[k] = self.optml.parse_value(k, raw_val)
            if os.geteuid() == 0:
                entry = self.optml.save_user_preset(
                    base,
                    name=name,
                    preset_id=preset_id,
                    overwrite_by_name=False,
                )
            else:
                cli_args = ["preset", "save", "--json-config", json.dumps(base)]
                if preset_id:
                    cli_args.extend(["--id", preset_id])
                if name.strip():
                    cli_args.append(name.strip())
                _sudo_cli(cli_args)
                entry = None
            return self._build_response([], saved_preset=entry)

        return await self._run_locked("save_preset", _work)

    async def load_preset(self, preset_id: str, persist: bool = True) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            entry = self.optml.find_user_preset(preset_id)
            if entry is None:
                raise ValueError(f"Preset '{preset_id}' not found.")
            warnings = self._apply_and_persist_cfg(dict(entry["config"]), persist)
            return self._build_response(warnings, saved_preset=entry)

        return await self._run_locked("load_preset", _work)

    async def rename_preset(self, preset_id: str, new_name: str) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            if os.geteuid() == 0:
                entry = self.optml.rename_user_preset(preset_id, new_name)
            else:
                _sudo_cli(["preset", "rename", preset_id, new_name])
                entry = None
            return self._build_response([], saved_preset=entry)

        return await self._run_locked("rename_preset", _work)

    async def delete_preset(self, preset_id: str) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            if os.geteuid() == 0:
                self.optml.delete_user_preset(preset_id)
            else:
                _sudo_cli(["preset", "delete", preset_id])
            return self._build_response([])

        return await self._run_locked("delete_preset", _work)

    async def reset_stock(self) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            if os.geteuid() == 0:
                self.optml.cmd_reset()
            else:
                _sudo_cli(["reset"])
            self.runtime_cfg = self.optml.stock_config()
            return self._build_response([])

        return await self._run_locked("reset_stock", _work)

    async def set_boot_flag(self, flag_key: str, enable: bool) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            action = "enable" if enable else "disable"
            if os.geteuid() == 0:
                self.optml.cmd_boot_flag(flag_key, action)
            else:
                _sudo_cli([f"{flag_key}-boot", action])
            return self._build_response([])

        return await self._run_locked(f"set_boot_flag({flag_key})", _work)

    async def update_game_upscaler(
        self,
        app_id: str,
        updates: dict[str, Any],
        game_name: str = "",
    ) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            if os.geteuid() == 0:
                self.optml.set_game_upscaler(app_id, updates, game_name=game_name)
            else:
                cli_args = ["game-upscaler", "set", str(app_id)]
                if game_name:
                    cli_args.extend(["--name", game_name])
                cli_args.extend(f"{k}={v}" for k, v in updates.items())
                _sudo_cli(cli_args)
            return self._build_response([])

        return await self._run_locked("update_game_upscaler", _work)

    async def reset_game_upscaler(self, app_id: str) -> dict[str, Any]:
        def _work() -> dict[str, Any]:
            self._ensure_loaded()
            if os.geteuid() == 0:
                self.optml.reset_game_upscaler(app_id)
            else:
                _sudo_cli(["game-upscaler", "reset", str(app_id)])
            return self._build_response([])

        return await self._run_locked("reset_game_upscaler", _work)

    async def install_ge_proton(self) -> dict[str, Any]:
        if self.ge_task and not self.ge_task.done():
            return await self.get_state()

        self.ge_install_state = {
            "status": "checking",
            "pct": 2,
            "detail": "Checking latest GE-Proton release on GitHub...",
            "tag": "",
            "already_present": False,
        }

        def _progress(status: str, pct: int, detail: str, tag: str = "") -> None:
            self.ge_install_state = {
                "status": status,
                "pct": pct,
                "detail": detail,
                "tag": tag,
                "already_present": self.ge_install_state.get("already_present", False),
            }

        async def _bg_job() -> None:
            try:
                def _run_dl():
                    self._ensure_loaded()
                    if os.geteuid() == 0:
                        return self.optml.install_latest_ge_proton(progress_cb=_progress)
                    cp = _sudo_cli(["ge-proton", "install"])
                    return {"installed": cp.stdout.strip(), "already_present": "bereits" in cp.stdout or "already" in cp.stdout.lower()}

                res = await asyncio.to_thread(_run_dl)
                if isinstance(res, dict):
                    self.ge_install_state["already_present"] = bool(res.get("already_present"))
                    if res.get("installed"):
                        self.ge_install_state["tag"] = str(res["installed"])
            except Exception as exc:
                decky.logger.error(f"install_ge_proton error: {exc}")
                self.ge_install_state = {
                    "status": "error",
                    "pct": 0,
                    "detail": str(exc),
                    "tag": "",
                    "already_present": False,
                }

        self.ge_task = asyncio.create_task(_bg_job())
        return await self.get_state()

    async def restart_steam_client(self) -> dict[str, Any]:
        try:
            _, _, _ = self.optml._deck_user_info() if self.optml else (1000, 1000, Path("/home/deck"))
            cmd = (
                [
                    "sudo",
                    "-n",
                    "-u",
                    "deck",
                    "env",
                    "XDG_RUNTIME_DIR=/run/user/1000",
                    "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus",
                    "systemctl",
                    "--user",
                    "restart",
                    "steam-launcher.service",
                ]
                if os.geteuid() == 0
                else ["systemctl", "--user", "restart", "steam-launcher.service"]
            )
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    async def reboot_system(self) -> dict[str, Any]:
        try:
            cmd = ["systemctl", "reboot"] if os.geteuid() == 0 else ["sudo", "-n", "systemctl", "reboot"]
            subprocess.Popen(cmd)
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

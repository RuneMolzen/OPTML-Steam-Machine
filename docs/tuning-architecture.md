# Architecture & Fail-Safe Design (OPTML Tuning)

## 1. Minimalist Single-Plugin Architecture

OPTML consists of just **3 runtime code files** with zero external Python dependencies and no separate CLI layer:

| File | Role |
|---|---|
| [`decky-optml/main.py`](../decky-optml/main.py) | Unified Decky root backend (`Plugin` RPCs) **and** systemd lifecycle entrypoint (`boot`, `resume`, `mark-stable`, `auto-update`, `sync-hooks`, `factory-reset-guard`, `init`, `uninstall`). |
| [`decky-optml/src/index.tsx`](../decky-optml/src/index.tsx) | Minimalist React QAM UI (`Hardware`, `Proton`, `Status` tabs with gamepad-focusable cards, deduped triggers & debounced live sliders), compiled via Rollup into `decky-optml/dist/index.js`. |
| [`scripts/install.sh`](../scripts/install.sh) | Standalone installer & `--uninstall` script (auto-matches Decky `v3.x`/`v4+` to SteamUI Webpack vs. ESModule format, deploys plugin to `/home/deck/homebrew/plugins/OPTML`, wires systemd units & timers). |

---

## 2. State & Hardware Interfaces

- **Persistent State (`/etc/optml/`):**
  - `config.json`: Global hardware/kernel/Vulkan keys validated against `SCHEMA` in `main.py`.
  - `presets.json`: User-saved custom presets (preserved across stock resets).
  - `game_upscalers.json`: Per-game (`SteamAppId`) and `_default` upscaler configs, mirrored to `/home/deck/.config/optml/game_upscalers.json` so `SteamLinuxRuntime` (pressure-vessel) containers can read it on game launch via a self-cleaning `user_settings.py` hook inside installed Proton runtimes.
  - `state/boot_flags.json`, `state/installed_sha`, `state/github_etag`, `state/unclean_boots`: Minimal persistent lifecycle state.
- **Hardware & OS Interfaces:**
  - **GPU (`0000:03:00.0`):** `pp_od_clk_voltage`, `pp_power_profile_mode` (incl. `6 CUSTOM` GFX+FCLK rows), `power_dpm_force_performance_level`, `hwmon/power1_cap` + on-demand sensor snapshot (`freq1/2`, `in0`, `power1_average`, `temp1..3`).
  - **PCIe & NVMe:** Dynamic PCIe Cap `0x10` `DevCtl` `MaxReadReq` (`512 B ↔ 4096 B`) on GPU & NVMe; `/sys/class/nvme/nvme*/power/pm_qos_latency_tolerance_us` (`0 µs` APST) & `/sys/block/nvme*n*/queue/*`.
  - **CPU SMU (`0000:00:00.0` PCI `0xB8/0xBC`):** `MP1` (`0x03B10528` / `0x03B10578` / `0x03B10998`) opcodes `0x14..0x1C`, `0x23` (`STAPM`, `Fast/Slow PPT`, `Time`, `TDC`, `EDC`, `Tctl`) and `0x11/0x12` (bias), guarded against future kernel PCI restrictions.
  - **Hybrid & OS:** `amd_pstate_prefcore_ranking` (`196` Zen 4 vs. `144` Zen 4c), `dynamic_epp`, `cpuidle/state3/disable`, `scx.service` (`scx_lavd`), systemd cgroup v2 `AllowedCPUs=` drop-ins + `os.sched_setaffinity`, `/proc/irq/*/smp_affinity_list`, `/sys/kernel/mm/{transparent_hugepage,lru_gen}`, `/proc/sys/{vm,kernel,net}/*`, and `/sys/class/powercap/intel-rapl:*/energy_uj` (`0444` for `mangoapp`).
  - **Gamescope Live Control (`DISPLAY=:0`):** `GAMESCOPE_NEW_SCALING_FILTER`, `GAMESCOPE_FSR_SHARPNESS`, `GAMESCOPE_XWAYLAND_MODE_CONTROL`, and real compositor feedback via `GAMESCOPE_FSR_FEEDBACK` & `GAMESCOPE_DISPLAY_REFRESH_RATE_FEEDBACK`.

---

## 3. Systemd Persistence, Auto-Update & Fail-Safe Guards

1. **`optml-apply.service` (`main.py boot`):** Increments `/etc/optml/state/unclean_boots` before applying non-stock settings. If `unclean_boots >= 2` or `/home/deck/OPTML_SAFE_MODE` / `/efi/OPTML_SAFE_MODE` exists, backs up `config.json` → `config.failed.json` and resets to factory stock.
2. **`optml-mark-stable.timer` (`45s` → `main.py mark-stable`):** Clears `unclean_boots`, re-pins `steamwebhelper` to Zen 4c, restores saved GRUB boot flags if a SteamOS A/B update switched slots (`sync_boot_flags`), and self-heals Decky Loader if SteamUI switched Webpack ↔ ESModule (`ensure_decky_compat`).
3. **`optml-autoupdate.timer` (`60s` post-boot + every `3h` awake → `main.py auto-update`):** `WakeSystem=false`, `Persistent=false`, `Nice=19`, `IOSchedulingClass=idle`. Checks GitHub `main` via ETag (`304 Not Modified`), validates & `py_compile`-checks updates atomically, refreshes Proton hooks (`sync-hooks`), and restarts `plugin_loader.service` without touching user config.
4. **`optml-resume.service` (`main.py resume`):** Re-applies `config.json` after S3/S0ix sleep.
5. **`optml-factory-reset-guard.service` (`ExecStop` → `main.py factory-reset-guard`):** Checks `/dev/disk/by-partsets/shared/esp` (`efi/steamos/factory-reset/*.cfg`) on shutdown; when a SteamOS Factory Reset is pending, scrubs all OPTML kernel flags from `/etc/default/grub` and **both Slot A & Slot B `/dev/disk/by-partsets/{A,B}/efi` (`EFI/steamos/grub.cfg`)** so zero kernel modifications survive a factory reset.

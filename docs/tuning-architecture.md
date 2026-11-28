# Architecture & Fail-Safe Design (OPTML Tuning)

## 1. Minimalist Single-Plugin Architecture

OPTML consists of just **3 runtime code files** with zero external Python dependencies and no separate CLI layer:

| File | Role |
|---|---|
| [`decky-optml/main.py`](../decky-optml/main.py) | Unified Decky root backend (`Plugin` RPCs) **and** systemd lifecycle entrypoint (`boot`, `resume`, `mark-stable`, `factory-reset-guard`, `init`, `uninstall`). |
| [`decky-optml/src/index.tsx`](../decky-optml/src/index.tsx) | Minimalist React QAM UI (`Hardware`, `Proton`, `Status` tabs), compiled via Rollup into `decky-optml/dist/index.js`. |
| [`scripts/install.sh`](../scripts/install.sh) | Standalone installer & `--uninstall` script (auto-installs Decky Loader if missing, deploys plugin to `/home/deck/homebrew/plugins/OPTML`, wires systemd units). |

---

## 2. State & Hardware Interfaces

- **Persistent State (`/etc/optml/`):**
  - `config.json`: 43 global hardware/kernel/Vulkan keys validated against `SCHEMA` in `main.py`.
  - `presets.json`: User-saved custom presets (preserved across stock resets).
  - `game_upscalers.json`: Per-game (`SteamAppId`) and `_default` upscaler configs injected on launch via a self-cleaning `user_settings.py` hook inside installed Proton runtimes (automatically removed when all Proton/upscaler options are stock).
- **Hardware Interfaces:**
  - **GPU (`0000:03:00.0`):** `pp_od_clk_voltage`, `pp_power_profile_mode`, `power_dpm_force_performance_level`, `hwmon/power1_cap`.
  - **CPU SMU (`0000:00:00.0` PCI `0xB8/0xBC`):** `MP1` (`0x03B10528` / `0x03B10578` / `0x03B10998`) opcodes `0x14..0x1C`, `0x23` (`STAPM`, `Fast/Slow PPT`, `Time`, `TDC`, `EDC`, `Tctl`) and `0x11/0x12` (bias).
  - **Hybrid & OS:** `amd_pstate_prefcore_ranking` (`196` Zen 4 vs. `144` Zen 4c), `dynamic_epp`, `scx.service` (`scx_lavd`), `os.sched_setaffinity`, `/proc/irq/*/smp_affinity_list`, `/proc/sys/vm/*`, and `/sys/class/powercap/intel-rapl:*/energy_uj` (`0444` for `mangoapp`).

---

## 3. Systemd Persistence & Fail-Safe Guards

1. **`optml-apply.service` (`main.py boot`):** Increments `/etc/optml/state/unclean_boots` before applying non-stock settings. If `unclean_boots >= 2` or `/home/deck/OPTML_SAFE_MODE` / `/efi/OPTML_SAFE_MODE` exists, backs up `config.json` → `config.failed.json` and resets to factory stock.
2. **`optml-mark-stable.timer` (`45s` → `main.py mark-stable`):** Resets `unclean_boots` to `0` after 45s clean uptime.
3. **`optml-resume.service` (`main.py resume`):** Re-applies `config.json` after S3/S0ix sleep.
4. **`optml-factory-reset-guard.service` (`ExecStop` → `main.py factory-reset-guard`):** Checks `/dev/disk/by-partsets/shared/esp` (`efi/steamos/factory-reset/*.cfg`) on shutdown; when a SteamOS Factory Reset is pending, scrubs all OPTML kernel flags from `/etc/default/grub` and **both Slot A & Slot B `/dev/disk/by-partsets/{A,B}/efi` (`EFI/steamos/grub.cfg`)** so zero kernel modifications survive a factory reset.

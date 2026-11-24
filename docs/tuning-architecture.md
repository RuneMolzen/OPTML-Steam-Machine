# OPTML Architecture, Parameter Reference & Fail-Safe Design

This document provides the technical reference for developers and power users working on the **OPTML** performance framework (`scripts/optml.py`) and the **OPTML Tuning** SteamOS Quick Access Menu (QAM) plugin (`decky-optml/`).

---

## 1. System Architecture

OPTML uses a two-layer design so that both the **in-game controller overlay** and the **command-line interface** share a single source of truth, validation schema, and crash-recovery state:

1. **Core Hardware Engine & CLI (`/etc/optml/optml.py`, source in [`scripts/optml.py`](../scripts/optml.py)):**
   - Zero external Python dependencies (uses standard library `struct`, `mmap`, `json`, `os`, `subprocess`).
   - Directly programs:
     - **GPU (`0000:03:00.0`, Navi 33 `SMU 13.0.7`):** `pp_od_clk_voltage`, `pp_power_profile_mode`, `power_dpm_force_performance_level`, `hwmon/power1_cap`, plus `gpu_metrics` (`v1.3` `average_gfxclk_frequency`) so live telemetry remains accurate even during between-frame GFXOFF micro-sleeps.
     - **CPU (`0000:00:00.0`, Phoenix2 `SMU 76.3.0`):** Direct PCI config space SMN mailbox (`0xB8` index / `0xBC` data) to `MP1` (`0x03B10528` / `0x03B10578` / `0x03B10998`) and `PSMU` (`0x03B10A20` / `0x03B10A80` / `0x03B10A88`), physical memory readback of `PM Table 0x004c0009` via `/dev/mem`, and `k10temp` thermal fallback.
     - **Hybrid CPU Scheduler & P-State:** Dynamically classifies **Zen 4** (`prefcore=196`, CPUs `0, 4, 6, 10`) vs. **Zen 4c** (`prefcore=144`, CPUs `1, 2, 3, 5, 7, 8, 9, 11`), configures `amd_pstate` EPP and per-tier `scaling_max_freq`, pins background daemons (`steamwebhelper`, `PluginLoader`, `pipewire`, `gpu-trace`, `cupsd`, OS services) to Zen 4c threads via `os.sched_setaffinity`, and optionally offloads hardware I/O interrupts (`xhci_hcd`, `amdgpu`, `nvme0q0`, network) to Zen 4c via `/proc/irq/*/smp_affinity_list`.
     - **Unified Cooling Fan, Memory & Services:** Coordinates cleanly with Valve's `jupiter-fan-control.service` (`/usr/share/jupiter-fan-control/fremont-config.yaml`, `500..1800 RPM` via `steamdeck_hwmon/fan1_target`), configures `/proc/sys` (`vm.swappiness`, `vm.compaction_proactiveness`, `vm.page_lock_unfairness`, `vm.dirty_bytes`, `kernel.split_lock_mitigate`, `transparent_hugepage/enabled`), and manages reversible pausing of non-essential debug/print daemons via `/run/optml-trimmed-services.json`.
     - **Proton, Per-Game Upscalers & Vulkan Stack:** Discovers installed Proton / GE-Proton runtimes and Steam games, stores **per-game upscaler settings** keyed by `SteamAppId` in `/etc/optml/game_upscalers.json` (applied automatically on launch via `user_settings.py` without touching other games or requiring save slots), syncs global Vulkan variables into `~/.config/environment.d/90-optml-proton.conf`, and provides a SHA-512-verified `x86_64` `GE-Proton` installer (`optml ge-proton install`).
     - **User Custom Presets (`/etc/optml/presets.json`):** Stores user-created, optionally named presets for global Hardware/Vulkan settings separately from `/etc/optml/config.json` and `/etc/optml/game_upscalers.json`.
2. **In-Game SteamOS QAM Overlay (`/home/deck/homebrew/plugins/OPTML`, source in [`decky-optml/`](../decky-optml/)):**
   - Runs inside **Decky Loader (`plugin_loader.service`)** injected into Steam GamepadUI (`Ctrl+Shift+Tab` or Controller `Guide + A` / `...` menu).
   - Backend (`decky-optml/main.py`, `"flags": ["root"]` with an additional `sudo -n` CLI fallback if ever invoked unprivileged) imports `/etc/optml/optml.py` in-process and queries `get_full_state(include_telemetry=False)` asynchronously via `asyncio.to_thread` — skipping `/dev/mem` PM table and `gpu_metrics` reads so the QAM opens in `<5 ms` with **zero live-telemetry clutter or SMU polling**.
   - Frontend (`decky-optml/src/index.tsx`, compiled with Rollup + `@decky/ui` into `decky-optml/dist/index.js`) features a gamepad-highlighted **3-Tab Switcher** (**`Hardware`**, **`Proton`**, and read-only **`Status`** diagnostics), automatic `Router.MainRunningApp` + `reaper` active-game detection for per-game upscaling, user-saveable custom presets, collapsible category accordions, focus-anchored inline selectors, and zero-SSD-write temporary test modes.

---

## 2. Complete Parameter Reference (Live vs. Per-Game vs. Reboot Required)

### A. Global Live Runtime & Vulkan/Proton Parameters (44 Options — `/etc/optml/config.json`)

> For detailed explanations of how every option and sub-mode impacts FPS, frametimes, power consumption, and stability, see **[`docs/options-reference.md`](./options-reference.md)**.

| Key | Type | Factory Stock | Allowed Range / Values | Hardware Interface | Summary |
|---|---|---|---|---|---|
| `gpu.vddgfx_offset_mv` | `int` | `0` | `-100 .. 0` mV | `pp_od_clk_voltage` (`vo`) | **GPU Curve/Voltage Offset** (negative = undervolt for higher boost or ~15% lower watts) |
| `gpu.sclk_max_mhz` | `int` | `2450` | `500 .. 2550` MHz | `pp_od_clk_voltage` (`s 1`) | **GPU max boost clock** (`>2450` OC; `2000–2150` efficiency sweet-spot) |
| `gpu.sclk_min_mhz` | `int` | `255` | `255 .. 2550` MHz | `pp_od_clk_voltage` (`s 0`) | GPU minimum active 3D clock |
| `gpu.mclk_max_mhz` | `int` | `1125` | `456 .. 1200` MHz | `pp_od_clk_voltage` (`m 1`) | **Samsung GDDR6 VRAM clock** (`1125` = 18.0 Gbps, `1200` = 19.2 Gbps / +6.7% bandwidth) |
| `gpu.power_cap_w` | `int` | `110` | `55 .. 110` W | `hwmon/power1_cap` | GPU TGP power limit (`80–90 W` + UV = high-efficiency sweet-spot) |
| `gpu.power_profile` | `enum` | `default` | `default`, `3d_fullscreen`, `vr`, `compute`, `power_saving`, `video`, `window_3d` | `pp_power_profile_mode` | SMU clock/Infinity Cache hysteresis profile |
| `gpu.dpm_level` | `enum` | `auto` | `auto`, `high`, `low` | `power_dpm_force_performance_level` | DPM state override (keep `auto` for normal idle GFXOFF) |
| `cpu.scx_scheduler` | `enum` | `off` | `off`, `autopilot`, `performance`, `balanced`, `powersave` | `scx.service` (`scx_lavd`) | **Valve `scx_lavd` hybrid BPF scheduler** (gaming deadlines & core-compaction sleep) |
| `cpu.hybrid_pin_background` | `bool` | `false` | `true`, `false` | `sched_setaffinity` | Pins background OS/Steam/audio/debug processes to 4× Zen 4c efficiency cores |
| `cpu.irq_pin_zen4c` | `bool` | `false` | `true`, `false` | `/proc/irq/*/smp_affinity_list` | Offloads USB/network/GPU/NVMe-admin hardware interrupts onto 4× Zen 4c cores |
| `cpu.epp` | `enum` | `balance_performance` | `performance`, `balance_performance`, `dynamic`, `balance_power`, `power` | `cpufreq/energy_performance_preference` + `dynamic_epp` | `amd_pstate` Energy Performance Preference (`dynamic` = auto workload scaling) |
| `cpu.stapm_limit_w` | `int` | `28` | `10 .. 30` W | `MP1 0x14` | CPU sustained power limit STAPM (SMU ceiling: `30 W`) |
| `cpu.slow_limit_w` | `int` | `41` | `10 .. 43` W | `MP1 0x16` + `0x23` | CPU PPT Slow & APU Slow limit (SMU ceiling: `43 W`) |
| `cpu.fast_limit_w` | `int` | `51` | `15 .. 53` W | `MP1 0x15` | CPU PPT Fast peak limit (SMU ceiling: `53 W`) |
| `cpu.stapm_time_s` | `auto\|int` | `auto` | `auto` (`275s`) or `10 .. 3600` s | `MP1 0x18` | **STAPM time constant** — keeps `43 W` Slow PPT boost window open longer |
| `cpu.slow_time_s` | `auto\|int` | `auto` | `auto` (`5s`) or `1 .. 300` s | `MP1 0x17` | Slow PPT averaging window |
| `cpu.boost` | `bool` | `true` | `true`, `false` | `cpufreq/boost` | CPU Core Performance Boost (`false` = efficient `3.20 GHz` base cap) |
| `cpu.zen4_max_khz` | `int` | `4863535` | `421838 .. 4863535` kHz | `cpu{0,4,6,10}/scaling_max_freq` | Max clock cap for **2× Zen 4 Classic** cores (`4.86 GHz`) |
| `cpu.zen4c_max_khz` | `int` | `4863535` | `421838 .. 4863535` kHz | `cpu{1..3,5,7..9,11}/scaling_max_freq` | Max clock cap for **4× Zen 4c Dense** cores (HW Fmax `3.57 GHz`) |
| `cpu.thm_limit_c` | `int` | `100` | `65 .. 100` °C | `MP1 0x19` | CPU thermal throttle target (`Tctl` / `TjMax`) |
| `cpu.tdc_limit_a` | `int` | `54` | `20 .. 75` A | `MP1 0x1A` | CPU VRM sustained current limit (TDC VDD) |
| `cpu.edc_limit_a` | `int` | `105` | `35 .. 130` A | `MP1 0x1C` | CPU VRM peak current limit (EDC VDD) |
| `cpu.smu_perf_mode` | `enum` | `auto` | `auto`, `max_performance`, `power_saving` | `MP1 0x11 / 0x12` | Internal SMU performance/efficiency bias |
| `fan.system_rpm` | `auto\|int` | `auto` | `auto` or `500 .. 1800` RPM | `steamdeck_hwmon/fan1_target` + `jupiter-fan-control` | Unified Fremont CPU/GPU cooling fan target RPM |
| `sys.pcie_aspm` | `enum` | `default` | `default`, `performance`, `powersave`, `powersupersave` | `pcie_aspm/parameters/policy` | PCIe Gen4 link power saving vs. wake latency |
| `sys.nmi_watchdog` | `int` | `1` | `0`, `1` | `kernel.nmi_watchdog` | Periodic PMU debug interrupts (`0` = deeper CPU sleep & lower jitter) |
| `sys.mem_latency_tune` | `bool` | `false` | `true`, `false` | `vm.compaction_proactiveness`, `page_lock_unfairness`, `dirty_bytes` | Disables proactive THP compaction spikes & bounds dirty writeback bursts (`256/64 MiB`) |
| `sys.trim_bg_services` | `bool` | `false` | `true`, `false` | `systemctl` + `/run/optml-trimmed-services.json` | Pauses `gpu-trace`, `steamos-devkit`, `steamos-log-submitter`, and `cups` daemons |
| `sys.cpu_power_sensor_fix` | `bool` | `true` | `true`, `false` | `/sys/class/powercap/intel-rapl:*/energy_uj` + `gamescope-mangoapp.service` | Grants read-only `0444` access to RAPL `energy_uj` so SteamOS Performance Overlay displays real CPU wattage instead of `0.0W` |
| `sys.swappiness` | `int` | `60` | `0 .. 200` | `vm.swappiness` | ZRAM swap compression aggressiveness (`15..20` recommended for gaming) |
| `sys.thp` | `enum` | `always` | `always`, `madvise`, `never` | `transparent_hugepage/enabled` | 2 MB Transparent Huge Pages policy |
| `sys.split_lock_mitigate` | `int` | `0` | `0`, `1` | `kernel.split_lock_mitigate` | x86 split-lock throttling (`0` avoids Proton frame spikes) |
| `ssd.wear_guard` | `bool` | `false` | `true`, `false` | `mount -o remount,noatime` + `fstrim.timer` | Eliminates read-timestamp SSD writes on `/home` & `/var` + enables weekly NVMe TRIM |
| `ssd.ram_logs` | `bool` | `false` | `true`, `false` | `journald` volatile + `/run/*.log` symlinks | Redirects continuous system & fan daemon logs (`86,400+/day`) into RAM `tmpfs` |
| `ssd.writeback_s` | `int` | `5` | `5 .. 60` s | `vm.dirty_writeback_centisecs` | Coalesces frequent small file/shader-cache writes in RAM before flushing to SSD |
| `proton.vkd3d_8gb_vram` | `bool` | `false` | `true`, `false` | `VKD3D_CONFIG=no_upload_hvv` | Saves 0.5–1.2 GB VRAM on 8 GB ReBAR GPUs in DX12 |
| `proton.radv_nircache` | `bool` | `false` | `true`, `false` | `RADV_PERFTEST` (`nircache`) | Caches compiled Mesa 26 RADV NIR shader intermediates |
| `proton.radv_transfer_queue` | `bool` | `false` | `true`, `false` | `RADV_PERFTEST` (`transfer_queue`) | Enables async SDMA Vulkan transfer queues |
| `proton.shader_cache_gb` | `enum` | `default` | `default`, `4g`, `10g`, `20g` | `MESA_SHADER_CACHE_MAX_SIZE` | Expands persistent RADV Vulkan shader cache cap |
| `proton.mesa_anti_lag` | `enum` | `auto` | `auto`, `force_on`, `force_off` | `ENABLE/DISABLE_LAYER_MESA_ANTI_LAG` + `DXVK_LATENCY_SLEEP` + `VKD3D_SWAPCHAIN_LATENCY_FRAMES=1` | Controls AMD Vulkan Anti-Lag 2 + universal 1-frame DXVK/VKD3D latency sleep |
| `proton.ntsync` | `bool` | `false` | `true`, `false` | `PROTON_USE_NTSYNC=1` | Activates Linux 7.2 `/dev/ntsync` fast synchronization |
| `proton.wayland` | `bool` | `false` | `true`, `false` | `PROTON_ENABLE_WAYLAND=1` | Native Wine Wayland driver (bypasses Xwayland) |
| `proton.wayland_hdr` | `bool` | `false` | `true`, `false` | `PROTON_ENABLE_HDR=1` | Enables Wayland HDR when `proton.wayland` is active |
| `proton.dxvk_frame_pace` | `enum` | `off` | `off`, `low_latency`, `30`, `40`, `60`, `120` | `DXVK_LATENCY_SLEEP` + `DXVK/VKD3D_FRAME_RATE` | Driver-level low-latency sleep & internal FPS limiter |

### A2. Per-Game Upscaler Parameters (`/etc/optml/game_upscalers.json` — Keyed by `SteamAppId`)

| Key | Type | Default | Allowed Values | Proton / Gamescope Mechanism | Summary |
|---|---|---|---|---|---|
| `force_render_res` | `enum` | `native` | `native`, `2560x1440`, `2560x1080`, `1920x1080`, `1600x900`, `1280x720` | `SteamClient.Apps.SetAppResolutionOverride` | Forces sub-native render resolution for games lacking built-in upscalers (e.g. *Hades II*) |
| `gamescope_upscaler` | `enum` | `default` | `default`, `fsr`, `nis`, `sgsr`, `nearest` | `gamescopectl scaling_filter` | Universal Gamescope hardware spatial upscaler (`FSR 1.0`, `SGSR 1`, `NIS`, `Nearest`) |
| `gamescope_sharpness` | `int` | `5` | `0 .. 20` | `gamescopectl scaling_sharpness` | Gamescope spatial upscaler sharpness (`0` = max sharpness) |
| `cas_sharpen` | `int` | `0` | `0 .. 100` | `ENABLE_VKBASALT=1` + `VKBASALT_CONFIG_FILE` | Universal AMD FidelityFX CAS Vulkan sharpening % (works even at 100% native res in GE-Proton) |
| `fsr4_rdna3` | `bool` | `false` | `true`, `false` | `PROTON_FSR4_UPGRADE=1` + `PROTON_FSR4_RDNA3_UPGRADE=1` + `wmma_rdna3_workaround` | Upgrades DX12 FSR 3.1 to AI FSR 4 (INT8) for this game |
| `fsr4_hud` | `bool` | `false` | `true`, `false` | `PROTON_FSR4_INDICATOR=1` + `FSR4_WATERMARK=1` | Shows top-left FSR 4 watermark in this game |
| `upscaler_dll_upgrade` | `bool` | `false` | `true`, `false` | `PROTON_FSR3_UPGRADE=1` + `PROTON_XESS_UPGRADE=1` | Upgrades bundled FSR 3.x & Intel XeSS DLLs in GE-Proton |
| `dlss_nvapi` | `bool` | `false` | `true`, `false` | `PROTON_FORCE_NVAPI=1` + `PROTON_DLSS_UPGRADE=1` | Unlocks DLSS/FG menus for OptiScaler mods in this game only |
| `wine_fsr` | `enum` | `off` | `off`, `ultra_quality`, `quality`, `balanced`, `performance` | `WINE_FULLSCREEN_FSR` + `WINE_FULLSCREEN_FSR_MODE` | Legacy Wine fshack spatial FSR 1 fallback |
| `wine_fsr_strength` | `int` | `2` | `0 .. 5` | `WINE_FULLSCREEN_FSR_STRENGTH` | Legacy Fullscreen FSR 1 sharpening (`0` = sharpest) |

*(Note: GPU OverDrive sliders `gpu.vddgfx_offset_mv`, `gpu.sclk_*`, and `gpu.mclk_max_mhz` apply live without reboot as long as the one-time bootloader unlock below is enabled — `install.sh` enables it automatically.)*

### B. Bootloader Parameters (`[Reboot Required]`)

| Option | Stock | Unlocked | Mechanism | Description |
|---|---|---|---|---|
| **GPU OverDrive Kernel Unlock** (`optml overdrive-boot enable\|disable`) | `0xfff7bfff` | `0xfff7ffff` | `amdgpu.ppfeaturemask` in `/etc/default/grub` + `update-grub` | Sets Bit 14 (`PP_OVERDRIVE_MASK = 0x4000`) so the `amdgpu` kernel driver exposes `pp_od_clk_voltage`. **Requires a reboot only when toggled on/off.** |
| **HDMI 2.1 FRL >60Hz Unlock** (`optml hdmi-frl-boot enable\|disable`) | `0x2` | `0x402` | `amdgpu.dcfeaturemask` in `/etc/default/grub` + `update-grub` | Sets Bit 10 (`0x400`, `dc->config.enable_hdmi_frl`) to unlock native HDMI 2.1 FRL 48 Gbps + DSC 1.2a (`120–360 Hz` UWQHD / `120–240 Hz` 4K) on `HDMI-A-1`. |
| **Zen 4 SRSO Safe-RET Bypass** (`optml srso-boot enable\|disable`) | `Safe RET` | `spec_rstack_overflow=off` | `spec_rstack_overflow=off` in `/etc/default/grub` + `update-grub` | Bypasses Zen 4 `srso_alias_untrain_ret` return-thunk overhead on kernel returns for +2–6% CPU/draw-call throughput. |

### C. Intentionally Excluded / Hardware-Locked Controls
- **Automatic 1-Click UV/OC Optimizer:** Intentionally omitted because RDNA3 (`Navi 33`, `SMU 13.0.7`) exposes no pre-failure voltage-margin counters, crashes `gamescope` (`VK_ERROR_DEVICE_LOST`) upon crossing `VDDGFX` stability limits, and produces severe synthetic-load false positives relative to real partial-load `2450–2550 MHz` gaming transients.
- **Deactivated GPU CUs (4 of 32):** Physically blown via OTP eFuses (`CC_GC_SHADER_ARRAY_CONFIG = 0xfff80001`, `WRITE_DIS = 1`). See [GPU CU Unlock Analysis](./gpu-cu-unlock-analysis.md).
- **Runtime CPU Curve Optimizer (`MP1 0x4B/0x4C`, `PSMU 0x53/0x5D`):** Rejected (`rsp = 0xff`) by Phoenix2 `SMU 76.3.0` unless unlocked via hardware SPI BIOS modification.
- **Direct OS Writes to `AmdSetupPHX` UEFI NVRAM:** Blocked at runtime by `AmdVariableProtection = 0x01` (`Authenticated Write`).

---

## 3. Persistence & 4-Stage Fail-Safe Recovery

All persistent settings live in `/etc/optml/config.json` (stored on SteamOS's persistent `/etc` overlay so it survives OS updates). Systemd units manage lifecycle and crash protection:

- `optml-apply.service`: Runs at boot (`optml apply --boot`). If config differs from stock, increments `/etc/optml/state/unclean_boots` **before** touching hardware.
- `optml-mark-stable.timer` + `optml-mark-stable.service`: Clears `unclean_boots` to `0` once the system stays up cleanly for **45 seconds**.
- `optml-resume.service`: Re-applies `/etc/optml/config.json` after S3/S0ix sleep/hibernation so SMU and OverDrive settings survive suspend.

### Recovery Paths
1. **Automatic Boot-Crash-Guard:** If two consecutive boots crash or hang within 45 seconds (`unclean_boots >= 2`), the next boot backs up the offending profile to `/etc/optml/config.failed.json`, resets `/etc/optml/config.json` to factory stock, records the event in `/etc/optml/state/last_safe_mode_reason` (displayed in both the QAM overlay and `optml status`), and boots cleanly at stock clocks.
2. **In-Game QAM / CLI Reset:** Clicking **Reset All to Factory Stock** in the QAM overlay or running `optml reset` via SSH/terminal immediately restores all hardware registers and persistent state.
3. **Zero-Command File Trigger:** Creating an empty file at `/home/deck/OPTML_SAFE_MODE` or `/efi/OPTML_SAFE_MODE` (accessible even from an external USB boot stick mounting the FAT32 EFI partition) forces a full stock reset on the next boot.
4. **Bootloader Stock Backups:** Original GRUB configurations are preserved at `/etc/default/grub.optml-stock` and `/efi/EFI/steamos/grub.cfg.optml-stock`, and `optml overdrive-boot disable` cleanly removes the kernel flag.

---

## 4. Building & Developing the Decky QAM Plugin

Pre-built frontend assets (`decky-optml/dist/index.js`) are included in the repository so end users do not need Node.js on SteamOS. To modify the QAM UI (`decky-optml/src/index.tsx`):

```bash
cd decky-optml
npm install --legacy-peer-deps
npm run build
```

Then deploy to your Steam Machine:
```bash
# Directly on the Steam Machine:
./scripts/install.sh

# Or remotely over SSH:
./scripts/install-remote.sh steam-machine
```

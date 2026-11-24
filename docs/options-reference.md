# Complete Options & Presets Reference (OPTML Steam Machine)

This guide documents **every tunable setting and preset** exposed in the **OPTML Tuning** SteamOS Quick Access Menu (QAM) overlay and the `optml` CLI, detailing how each option works and its real-world impact on **gaming performance (FPS / frametimes), power efficiency (Watts), thermals, and stability**.

> **Maintenance Rule:** Whenever an option or preset is added, modified, or removed in `scripts/optml.py` or `decky-optml/src/index.tsx`, this document and [`docs/tuning-architecture.md`](./tuning-architecture.md) must be updated in lockstep.

---

## 1. User-Saved Custom Presets (`/etc/optml/presets.json`)

Instead of fixed, hardcoded presets, OPTML lets you **save, optionally name, overwrite, rename, and delete your own custom presets** directly inside the SteamOS Quick Access Menu (QAM) or via the `optml` CLI:

- **Optional Naming:** Clicking **`+ Save Current as Preset...`** in the QAM (or running `optml preset save` without a name) automatically names the preset **`Preset 1`**, **`Preset 2`**, etc. If desired, you can enter a custom name (e.g., `110W Max UV`, `Cyberpunk`, `Silent Indie`) using the Steam virtual keyboard or a physical keyboard, or rename any preset later.
- **Preserved Across Resets:** Custom presets are stored separately in `/etc/optml/presets.json`. Clicking **Reset All to Factory Stock** (or triggering the 45-second Boot-Crash-Guard) resets active hardware settings to stock **without deleting your saved presets**.
- **Why There Is No "1-Click Auto-UV/OC Optimizer" Button:**
  - On RDNA3 (`Navi 33`, `SMU 13.0.7`), `VDDGFX_OFFSET` shifts an adaptive `GFX_PCC_DFLL` voltage-frequency curve that exposes **no pre-crash error/margin counters**. Crossing the stability limit immediately triggers an `amdgpu` GFX ring hang / GPU reset (`VK_ERROR_DEVICE_LOST`), crashing `gamescope` and the active game.
  - Worse, steady synthetic 110 W stress shaders run around `2050–2250 MHz` and routinely pass `-65` to `-85 mV` ("false positives"), whereas real games crash at partial-load `2450–2550 MHz` peaks and `di/dt` load transients beyond `-35` to `-50 mV`. Meanwhile, Samsung GDDR6 (`MCLK`) masks unstable clocks via silent hardware EDC retries that reduce bandwidth before crashing.
  - The reliable workflow is to test undervolts/clocks in real games with **`Persist Across Reboots = OFF`**, then save proven configurations as named Custom Presets.

---

## 2. GPU OverDrive & Efficiency Options (Live — No Reboot Required)

### `gpu.vddgfx_offset_mv` — GPU Curve / Voltage Offset (Undervolt)
- **Range:** `-100 .. 0 mV` | **Stock:** `0 mV` | **UI Step:** `5 mV`
- **How it works:** Acts as RDNA3's **GPU Curve Optimizer**, shifting the entire `VDDGFX` voltage-frequency curve downward via `SMU 13.0.7`.
- **Impact:**
  - **At full 110 W TGP:** Because `Power = C × V² × f`, lowering voltage lets the GPU reach **higher sustained boost clocks** before hitting the 110 W power ceiling, while running cooler.
  - **With an FPS cap or reduced TGP (e.g., 85 W):** Delivers the **exact same clock/FPS at ~10–18% lower GPU power consumption**.
  - **Stability note:** Typical silicon is 100% rock-solid around `-25` to `-40 mV`. Going too negative (`-60` to `-100 mV`) can cause driver resets or game crashes in transient loads (test with `Persist Across Reboots = OFF` first).

### `gpu.sclk_max_mhz` — GPU Max Boost Clock (`SCLK`)
- **Range:** `500 .. 2550 MHz` | **OverDrive Default:** `2450 MHz`
- **How it works:** Sets the upper clock ceiling (`OD_SCLK` State 1) of the Navi 33 shader core.
- **Impact:**
  - **Raising (`2500–2550 MHz`):** Increases peak shader/raster throughput when combined with undervolting in GPU-bound scenes that stay below 110 W.
  - **Lowering (`1950–2150 MHz`):** Forces the GPU to operate inside RDNA3's flattest, most efficient V/F region — cutting power draw and fan noise substantially for only a small FPS reduction.

### `gpu.mclk_max_mhz` — VRAM Clock (Samsung GDDR6 `MCLK`)
- **Range:** `456 .. 1200 MHz` | **Stock:** `1125 MHz` (`18.0 Gbps` = `288 GB/s`)
- **How it works:** Controls the maximum memory clock (`OD_MCLK` State 1) across the 128-bit bus (`4× Samsung K4ZAF325BC`).
- **Impact:** Because all 64 ROPs are active on a narrow 128-bit bus, Navi 33 is frequently **memory-bandwidth bound** at 1080p/1440p. Raising `MCLK` to **`1175–1200 MHz` (`18.8–19.2 Gbps` = up to `307.2 GB/s`, +6.7% bandwidth)** provides "free" extra FPS with almost zero extra power draw. GDDR6 uses hardware error-check/retry (EDC): if pushed beyond stability, FPS regresses slightly before artifacts appear.

### `gpu.power_cap_w` — GPU Power Limit (TGP)
- **Range:** `55 .. 110 W` | **Stock & Firmware Max:** `110 W`
- **How it works:** Sets the SMU's total board/package power cap (`hwmon/power1_cap`).
- **Impact:** `110 W` provides generous headroom for 28 CUs. Reducing to **`80–90 W`** (especially paired with `-30 mV` undervolt) shaves **20–30 W of heat** while retaining ~95–98% of peak gaming performance. Lowering to `55–65 W` creates a cool, silent eco console mode.

### `gpu.power_profile` — GPU Workload Profile
- **Values:** `default`, `3d_fullscreen`, `vr`, `compute`, `window_3d`, `power_saving`, `video` | **Stock:** `default`
- **How it works:** Switches internal `SMU 13.0.7` clock-ramping thresholds, idle hysteresis timers, and Infinity Cache (`FCLK`) minimum frequency rules (`pp_power_profile_mode`):
  - **`default` (`0 BOOTUP_DEFAULT`):** Factory general-purpose profile (`Gfx_IdleHystLimit = 0`). Drops `SCLK` and `FCLK` immediately during brief CPU-limited pauses, which can cause minor frame-pacing hiccups when a heavy frame suddenly arrives.
  - **`3d_fullscreen` (`1 3D_FULL_SCREEN` — Recommended for Gaming):** Raises idle hysteresis (`Gfx_IdleHystLimit = 2`) and adjusts `Fclk_MinActiveFreqType` so GPU and Infinity Cache clocks stay ready across frame boundaries, improving 1% lows without wasting idle desktop power.
  - **`vr` (`4 VR`):** Minimizes clock ramp-up latency (`Gfx_MinActiveFreq = 1000 MHz` while active) for strict frame-time deadlines.
  - **`compute` (`5 COMPUTE`):** Holds active `SCLK >= 1000 MHz` during active compute/shader workloads, preventing clock dips during heavy shader compilation or ray-tracing/compute passes.
  - **`window_3d` (`7 WINDOW_3D`):** Similar to `3d_fullscreen` tuned for composited/windowed 3D apps.
  - **`power_saving` (`2 POWER_SAVING`):** Disables `Gfx_BoosterFreq` (`0 MHz`), preventing brief load spikes from jumping GPU clocks/voltage — ideal for saving energy in 2D, indie, or turn-based games.
  - **`video` (`3 VIDEO`):** Optimized for hardware VCN video decoding at minimal GFX clock power.

### `gpu.sclk_min_mhz` — GPU Min Active Clock (`SCLK`)
- **Range:** `255 .. 2550 MHz` | **Stock:** `255 MHz`
- **How it works:** Sets `OD_SCLK` State 0 (minimum active 3D clock; does not prevent `0 MHz` GFXOFF sleep when completely idle).
- **Impact:** Raising slightly (e.g., `500–800 MHz`) can smooth out games with erratic GPU utilization spikes, at the cost of slightly higher light-load power draw. Keep at `255 MHz` for best efficiency.

### `gpu.dpm_level` — GPU DPM State Override
- **Values:** `auto`, `high`, `low` | **Stock:** `auto`
- **Impact:**
  - **`auto` (Recommended):** Full dynamic scaling from `2 W` GFXOFF deep sleep up to max OverDrive boost.
  - **`high`:** Locks `SCLK`, `MCLK`, and `FCLK` to their highest DPM state permanently (disables idle sleep; use only for synthetic benchmarking).
  - **`low`:** Forces lowest clocks (`255 MHz` GPU / `96 MHz` VRAM where display allows) for ultra-low-power background downloads or desktop tasks.

---

## 3. CPU SMU, Scheduler & Hybrid Core Options (Live — No Reboot Required)

*(Hardware Architecture Note: Fremont's `AMD Custom CPU 1772` is a hybrid Phoenix2 silicon with **2× Zen 4 Classic cores** [`CPU 0, 4, 6, 10` boosting to **`4863.5 MHz`**] and **4× Zen 4c Dense cores** [`CPU 1–3, 5, 7–9, 11` maxing out at **`3573.2 MHz`**].)*

### `cpu.scx_scheduler` — SteamOS Hybrid BPF Scheduler (`scx_lavd`)
- **Values:** `off`, `autopilot`, `performance`, `balanced`, `powersave` | **Stock:** `off`
- **How it works:** Dynamically loads Valve & Igalia's **Latency-criticality Aware Virtual Deadline (`scx_lavd`)** kernel `sched_ext` scheduler, which natively understands Phoenix2's asymmetric Zen 4 / Zen 4c topology and game thread futex/frame deadlines:
  - **`off`:** Uses the standard Linux EEVDF scheduler.
  - **`autopilot`:** Automatically switches between `powersave`, `balanced`, and `performance` based on live CPU utilization.
  - **`performance`:** Prioritizes the 2× `4.86 GHz` Zen 4 big cores for latency-critical game threads and disables core compaction for best 1%-low FPS stability.
  - **`balanced`:** Combines deadline-aware game scheduling with opportunistic core compaction for lower power draw.
  - **`powersave`:** Enables aggressive **Core Compaction**, packing active threads onto minimal Zen 4c efficiency cores (`CPU 1, 2, 3, 5`) so unused Zen 4 cores remain in deep `CC6` power-gated sleep.

### `cpu.hybrid_pin_background` — Pin Background Tasks to Zen 4c
- **Values:** `false`, `true` | **Stock:** `false`
- **How it works:** Uses CPU affinity masks (`sched_setaffinity`) to confine `steamwebhelper`, `PluginLoader`, PipeWire audio, `gpu-trace`, `cupsd`, `fwupd`, and Linux background daemons strictly to the 4× Zen 4c cores (`CPU 1–3, 5, 7–9, 11`).
- **Impact:** Improves **both gaming performance and energy efficiency**: primary game threads get uncontested access to the `+36%` higher-clocked Zen 4 cores (`4.86 GHz`), while background browser/OS wakeups stop waking the high-voltage Zen 4 cores out of deep sleep.

### `cpu.irq_pin_zen4c` — Offload Hardware I/O Interrupts to Zen 4c
- **Values:** `false`, `true` | **Stock:** `false`
- **How it works:** Out of the box on Fremont, hardware interrupt lines (`smp_affinity_list=0-11`) for `xhci_hcd` (USB controller / high-rate gamepad polling), Gigabit Ethernet (`enp5s0`), Wi-Fi, `amdgpu`, and `nvme0q0` admin queues can fire on all 12 threads — preempting the 2× `4.86 GHz` Zen 4 gaming cores mid-frame. Enabling this option routes those I/O IRQs onto the 4× Zen 4c cores (`1-3,5,7-9,11`) while leaving per-CPU kernel-managed NVMe MSI-X queues untouched.
- **Impact:** Reduces 0.1% / 1% low frametime jitter in CPU- and draw-call-heavy games with zero compatibility risk.

### `cpu.epp` — CPU Energy / Performance Preference (`amd_pstate`)
- **Values:** `performance`, `balance_performance`, `dynamic`, `balance_power`, `power` | **Stock:** `balance_performance`
- **How it works:** Controls the hardware CPPC Energy Performance Preference hint inside `amd-pstate-epp` (plus `amd_pstate/dynamic_epp`):
  - **`performance`:** Fastest frequency ramp-up to maximum boost; eliminates CPU clock-scaling lag in CPU-bound games.
  - **`balance_performance` (Stock):** Balanced responsiveness and idle downclocking.
  - **`dynamic`:** Enables kernel-managed `amd_pstate/dynamic_epp`, adapting EPP automatically between power saving at low load and high performance under load.
  - **`balance_power`:** Keeps CPU voltages and clocks noticeably lower during light/medium loads, saving significant CPU wattage with minimal impact on GPU-bound games.
  - **`power`:** Restricts CPU close to base/minimum frequencies for maximum energy savings.

### `cpu.stapm_limit_w`, `cpu.slow_limit_w`, `cpu.fast_limit_w` — CPU Package Power Limits
- **Ranges & Ceilings:**
  - `cpu.stapm_limit_w` (Sustained Power): `10 .. 30 W` (Stock: `28 W`, SMU Max: `30 W`)
  - `cpu.slow_limit_w` (Medium Boost): `10 .. 43 W` (Stock: `41 W`, SMU Max: `43 W`)
  - `cpu.fast_limit_w` (Short Peak Burst): `15 .. 53 W` (Stock: `51 W`, SMU Max: `53 W`)
- **Impact:** Raising to **`30 / 43 / 53 W`** maximizes multi-core sustained clocks (shader compilation, decompression, heavy simulation games). Lowering to **`18–22 W`** (or `15 W` in Ultra-Eco) dramatically lowers CPU heat and shared chassis fan noise with near-zero FPS loss in GPU-limited games.

### `cpu.stapm_time_s` & `cpu.slow_time_s` — CPU Boost Window Durations
- **Ranges:** `cpu.stapm_time_s`: `auto` (`275 s`) or `10 .. 3600 s` | `cpu.slow_time_s`: `auto` (`5 s`) or `1 .. 300 s`
- **How it works:** Controls the SMU time constants (`MP1 0x18` / `0x17`) before CPU power steps down from `Fast` (`53 W`) → `Slow` (`43 W`) → `STAPM` (`30 W`).
- **Impact:** Setting `cpu.stapm_time_s` to **`600–1800 s`** effectively unlocks sustained `43 W` CPU boost across long gaming sessions before the `30 W` STAPM clamp engages.

### `cpu.boost` — CPU Core Performance Boost
- **Values:** `true`, `false` | **Stock:** `true`
- **Impact:** When `true`, cores boost up to `4.86 GHz` (Zen 4) / `3.57 GHz` (Zen 4c). Setting `false` caps all cores at their ultra-efficient **`3.20 GHz` base clock**, cutting peak CPU voltage (`~1.46 V` → `<1.0 V`) and power consumption dramatically for GPU-bound 1440p/4K or indie gaming.

### `cpu.zen4_max_khz` & `cpu.zen4c_max_khz` — Per-Tier CPU Max Clock Caps
- **Ranges:** `421838 .. 4863535 kHz` (`1600 .. 4864 MHz` / `3573 MHz` in QAM UI) | **Stock:** `4863535` (Uncapped)
- **Impact:** Because runtime CPU Curve Optimizer is locked in Phoenix2 `SMU 76.3.0`, capping `Zen 4 Max Clock` slightly from `4864 MHz` to **`4200–4400 MHz`** shaves off the steepest, least efficient top end of the Zen 4 voltage curve — acting as a highly effective **efficiency cap** that lowers CPU power and temps while preserving >90% of boost clock speed.

### `cpu.thm_limit_c` — CPU Thermal Target (`Tctl`)
- **Range:** `65 .. 100 °C` | **Stock:** `100 °C`
- **Impact:** Acts like AMD's PBO Thermal Limit (`TjMax`). Setting e.g. **`80–85 °C`** makes the SMU smoothly trim boost voltage/frequency before the CPU gets hot enough to spin up the cooling fan loudly.

### `cpu.tdc_limit_a` & `cpu.edc_limit_a` — CPU VRM Current Limits
- **Ranges:** `TDC`: `20 .. 75 A` (Stock: `54 A`) | `EDC`: `35 .. 130 A` (Stock: `105 A`)
- **Impact:** Controls sustained (`TDC`) and peak transient (`EDC`) VRM current. Lowering `EDC` to **`75–85 A`** curbs microsecond current/voltage spikes in light-threaded loads for better efficiency; raising to `115–120 A` ensures zero current throttling under all-core AVX loads.

### `cpu.smu_perf_mode` — CPU SMU Perf Bias
- **Values:** `auto`, `max_performance`, `power_saving` | **Stock:** `auto`
- **Impact:** Sends AMD's internal AC/DC performance setpoint hint (`MP1 0x11` / `0x12`) to bias internal CCLK boost setpoints toward peak clocks or energy efficiency.

---

## 4. SSD Lifespan, Memory & Kernel Options (Live — No Reboot Required)

### `sys.mem_latency_tune` — Memory & I/O Anti-Stutter
- **Values:** `false` (Stock), `true` (Recommended for Gaming)
- **Why it matters on Fremont:** By default, SteamOS sets `vm.compaction_proactiveness = 20` alongside `THP = always` (`[always]`), causing `kcompactd0` to proactively scan and migrate physical 4 KB RAM pages in the background to form 2 MB blocks, while `vm.dirty_ratio = 20` (`~3.2 GiB` dirty buffer) allows multi-gigabyte writeback stalls and `vm.page_lock_unfairness = 5` permits page-lock contention under heavy asset streaming.
- **How it works:** Sets `vm.compaction_proactiveness = 0`, `vm.page_lock_unfairness = 1`, `vm.dirty_bytes = 268435456` (`256 MiB`), and `vm.dirty_background_bytes = 67108864` (`64 MiB`). Switching `OFF` cleanly restores stock (`20`, `5`, `dirty_ratio = 20` / `dirty_background_ratio = 10`).
- **Impact:** Eliminates background memory-compaction micro-stutters and smooths out NVMe shader-cache / save-file flushes into sub-millisecond background bursts.

### `ssd.wear_guard` — SSD Wear Guard (`noatime` + Weekly NVMe `fstrim`)
- **Values:** `false` (Stock), `true` (Recommended)
- **Why it matters on Fremont:** Out of the box, Fremont mounts `/home` and `/var` (`ext4` on the Kingston TLC NVMe SSD) with `relatime` and ships with `fstrim.timer` **disabled** (`discard` is only set on the `/` btrfs OS partition). Without periodic TRIM on `/home`, deleting/updating large Steam games and shader caches leaves stale blocks unannounced to the SSD controller, increasing TLC NAND **Write Amplification (WAF)**.
- **How it works:**
  1. Live-remounts `/home` and `/var` with **`noatime`** so merely reading game files never triggers metadata inode writes to the SSD.
  2. Enables systemd's **`fstrim.timer`** (weekly background NVMe TRIM) so freed blocks are cleanly reported to the SSD controller.
- **Impact:** Extends NVMe SSD lifespan and maintains peak sustained write speeds with **zero performance loss** (and slightly faster file reads).

### `ssd.ram_logs` — Keep System & Fan Logs in RAM (`tmpfs`)
- **Values:** `false` (Stock), `true` (Recommended for maximum SSD longevity)
- **Why it matters on Fremont:** By default, `jupiter-fan-control.service` uses a pre-release config (`log_write_ratio: 1` in `fremont-config.yaml`) that writes CSV sensor rows to `/var/log/jupiter-fan-control.log` **every single second (~86,400 disk writes/day)**, alongside `systemd-journald` flushing logs to `/var/log/journal` on the NVMe SSD.
- **How it works:** Configures `systemd-journald` to use volatile RAM storage (`Storage=volatile`, capped at `32 MB` in `/run/log/journal`) and redirects `/var/log/jupiter-fan-control.log` and `/var/log/gpu-trace-daemon.log` via symlinks into `/run/` (`tmpfs` in RAM).
- **Impact:** Eliminates tens of thousands of daily background SSD write transactions with **0% gaming overhead**. *(Note: logs clear on reboot while this option is enabled; switch `OFF` if diagnosing a persistent crash across reboots.)*

### `ssd.writeback_s` — SSD Dirty Writeback Interval
- **Range:** `5 .. 60 s` | **Stock:** `5 s` | **Recommended:** `15 .. 30 s`
- **How it works:** Sets `/proc/sys/vm/dirty_writeback_centisecs` (`seconds × 100`), controlling how frequently the Linux kernel flushes modified ("dirty") RAM cache pages out to the NVMe SSD.
- **Impact:** Increasing from `5 s` to **`15–30 s`** allows repeated small writes to the same file blocks (e.g., Vulkan/Fossilize shader cache updates, Steam config saves, telemetry temp files) to merge in DDR5 RAM before touching NAND flash — cutting random SSD erase/write cycles and reducing background I/O micro-stutters.

### `fan.system_rpm` — Unified System Cooling Fan
- **Range:** `auto` or `500 .. 1800 RPM` | **Stock:** `auto`
- **How it works:** Controls Fremont's unified large CPU+GPU cooling fan (`steamdeck_hwmon/fan1_target`). In `auto` mode, Valve's `jupiter-fan-control.service` dynamically regulates RPM (`500..1800 RPM`) from CPU and GPU hotspot temperatures. Setting a manual RPM cleanly pauses `jupiter-fan-control` and holds your exact target speed (e.g., `1300–1600 RPM` for pre-cooling heavy overclocks, or `600–750 RPM` for silent light loads).

### `sys.pcie_aspm` — PCIe Link Power Saving (ASPM)
- **Values:** `default`, `performance`, `powersave`, `powersupersave` | **Stock:** `default`
- **How it works:** Configures `/sys/module/pcie_aspm/parameters/policy` across the PCIe Gen4 switch (`1002:1478/1479`), discrete GPU link, Kingston NVMe SSD, and Wi-Fi controller:
  - **`default`:** Factory BIOS link policy.
  - **`performance`:** Prevents PCIe links from entering L0s/L1 sleep states, eliminating microsecond PCIe wake-up latencies during asset streaming.
  - **`powersave`:** Enables L1 link power saving during idle bus intervals — lowers idle/part-load platform power with negligible gaming impact.
  - **`powersupersave`:** Enables deepest L1.1/L1.2 PCIe substates for maximum idle/media energy savings.

### `sys.nmi_watchdog` — Kernel NMI Watchdog (`Disable NMI Watchdog Interrupts` in QAM)
- **Values:** `1` (Stock / Enabled), `0` (Disabled — Recommended)
- **How it works:** Controls `/proc/sys/kernel/nmi_watchdog`. When `1`, the kernel reserves a hardware Performance Monitoring Unit (PMU) counter and fires periodic Non-Maskable Interrupts across all 12 CPU threads to detect hard kernel lockups.
- **Impact:** Setting `0` (ON in QAM's *Disable NMI Watchdog* toggle) eliminates periodic NMI wakeups on all cores, allowing **deeper uninterrupted CPU C-state sleep (saving idle watts)** and preventing NMI-induced micro-jitters in games.

### `sys.swappiness` — VM Swappiness (RAM Compression Aggressiveness)
- **Range:** `0 .. 200` | **Stock:** `60` | **Gaming Sweet-Spot:** `15 .. 20`
- **What it is & how it works:** SteamOS uses **`zram`** (`7.7 GiB` compressed swap block device inside RAM using `zstd`, rather than slow SSD swap). `vm.swappiness` tells the Linux memory manager how aggressively to reclaim and compress inactive anonymous memory pages (game/application RAM) vs. dropping clean filesystem page cache:
  - **At `60` (Stock):** Linux begins compressing application/game memory pages into `zram` relatively early, spending CPU cycles on `zstd` compression/decompression even when plenty of reclaimable file cache exists.
  - **At `15–20` (Recommended for Gaming):** Linux strongly prefers keeping active game textures/data uncompressed in fast physical DDR5 RAM and drops old file cache first, while still utilizing `zram` smoothly whenever 16 GiB RAM genuinely fills up.
  - **At `0`:** Avoids swapping until RAM is almost completely exhausted (not recommended, as sudden memory spikes can trigger `earlyoom`).

### `sys.thp` — Transparent Huge Pages (THP)
- **Values:** `always`, `madvise`, `never` | **Stock:** `always`
- **How it works:** Controls whether Linux backs memory allocations with `2 MB` Huge Pages instead of standard `4 KB` pages:
  - **`always` (Stock):** Automatically promotes large allocations to `2 MB` pages, reducing CPU TLB (address translation) misses and boosting FPS in most modern 64-bit games.
  - **`madvise`:** Allocates `2 MB` pages only to applications (like Proton/JVM/modern engines) that explicitly request them via `madvise(MADV_HUGEPAGE)`, avoiding background memory bloat or compaction latency spikes.
  - **`never`:** Uses `4 KB` pages exclusively.

### `sys.trim_bg_services` — Pause Non-Essential Debug & Print Daemons
- **Values:** `false` (Stock), `true`
- **How it works:** Stops non-essential background services running by default on Fremont (`gpu-trace.service`, `steamos-devkit-service.service`, `steamos-log-submitter.service`, and the `cups.service` desktop printer spooler) and records which ones were active in `/run/optml-trimmed-services.json` so switching `OFF` cleanly restarts them without modifying `/usr` unit files.
- **Impact:** Frees background RAM and eliminates periodic debug/trace/spooler wakeups without affecting Steam, audio, Wi-Fi, Bluetooth, Decky, fan control, or SSH.

### `sys.cpu_power_sensor_fix` — Fix SteamOS Performance Overlay `0.0W` CPU Sensor
- **Values:** `true` (Default / Recommended), `false` (Stock `0400` lock)
- **Root-Cause Discovery on Fremont (`linux-neptune-72`):** Linux 7.2 mounts `/sys/class/powercap/intel-rapl:0/energy_uj` (AMD Phoenix2 RAPL package energy counter) with `0400 root:root` permissions for CVE-2020-8694 mitigation, and `k10temp` (`hwmon3`) exposes no `power1_input`. Because SteamOS's built-in Performance Overlay daemon (`/usr/bin/mangoapp`, `gamescope-mangoapp.service`) runs unprivileged as `deck`, it fails with `Rapl: energy_uj is not accessible` and permanently displays **`0.0W` CPU** while GPU wattage and clocks work normally.
- **How it works:** Sets read-only `0444` permissions on `/sys/class/powercap/intel-rapl:*/energy_uj` at boot/apply and seamlessly restarts `gamescope-mangoapp.service` if `mangoapp` had not yet opened the energy counter descriptor.
- **Impact:** Immediately restores accurate, real-time CPU package wattage in the native SteamOS Performance Overlay with zero polling overhead from OPTML.

### `sys.split_lock_mitigate` — Split-Lock Mitigation
- **Values:** `0` (Stock / Off), `1` (Enabled)
- **How it works:** Some older or anti-cheat-heavy Windows games running under Proton execute atomic instructions across cache-line boundaries ("split locks").
- **Impact:** Keep at **`0` (OFF)**: when set to `1`, the Linux kernel intentionally stalls offending game threads with a severe latency penalty, causing massive FPS drops/stutters.

---

## 5. Per-Game Upscaling & Global Proton/Vulkan Stack (`Proton` Tab) & Live Verification (`Status` Tab)

The **`Proton`** QAM tab separates **Per-Game Upscaling** (stored automatically per Steam AppID in `/etc/optml/game_upscalers.json`, with no manual save/preset UI) from **Global Vulkan & Proton Engine Tweaks** (stored in `/etc/optml/config.json`), while the 3rd **`Status`** tab inspects the live game process (`/proc/<pid>/environ`, `/proc/<pid>/maps`, `/proc/<pid>/fd`, XWayland window geometry, and kernel sysfs) to verify which options are **actually active (`✓ ACTIVE`)** vs. **configured-but-inactive (`⚠ NOT ACTIVE`)** with actionable explanations.

OPTML installs a lightweight, non-destructive `user_settings.py` hook inside every installed Proton / GE-Proton runtime (preserving any pre-existing `user_settings.py` as `user_settings.optml-stock.py`). Whenever Steam launches a game, `user_settings.py` reads `SteamAppId` from the launch environment, merges the global Vulkan/Proton settings, and automatically applies **only that specific game's remembered upscaler settings** (while per-game Steam Launch Options still take priority via `os.environ.setdefault`).

> **Step 1 — `GE-Proton` Prerequisite, Verification & Steam Discovery:** At the top of the `Proton` tab (`1. Proton Runtime (Prerequisite)`), OPTML checks whether **GE-Proton** (`GE-Proton*-x86_64`) is installed and verified (`proton`, `compatibilitytool.vdf`, and `files/bin/wine` intact). Clicking **`Verify / Check for GE-Proton Update`** checks GitHub without re-downloading when already up to date. Because the Steam client scans `~/.local/share/Steam/compatibilitytools.d/` **only once at Steam startup**, OPTML also inspects `compat_log.txt` and surfaces a 1-click **`Restart Steam Client Now (Load GE-Proton)`** button whenever a newly installed GE-Proton has not yet been loaded into Steam's `Properties → Compatibility` dropdown.

### A. Automatic Per-Game & Global-Default Upscaling (`/etc/optml/game_upscalers.json`)
- **When NO game is open (`Scope: Global Default`):** Toggling any upscaler option edits the **`_default`** baseline in `/etc/optml/game_upscalers.json`. Every game that has not yet been individually customized automatically inherits this Global Default on launch!
- **When a game IS open (`Active Game: <Title>`):** QAM automatically locks onto the running game. Toggling any option saves a per-game override specifically for that `SteamAppId` (even an explicit `OFF` override when Global Default is `ON`), with a 1-click **`Reset This Game to Global Default`** button whenever customized:

- **`force_render_res` — Force Render Resolution for Any Game (`native`, `2560x1440`, `2560x1080`, `1920x1080`, `1600x900`, `1280x720`):**
  Forces sub-native rendering via Steam's per-app Gamescope container resolution (`SetAppResolutionOverride`) so games **without** any built-in FSR/DLSS/XeSS (e.g. *Hades II*) render fewer pixels (such as `2560×1080` on a `3440×1440` 21:9 ultrawide = `-44%` pixel load) and are hardware-upscaled to native monitor resolution by Gamescope. Takes effect on next game start.
- **`gamescope_upscaler` & `gamescope_sharpness` — Universal Spatial Upscaler (`default`, `fsr`, `sgsr`, `nis`, `nearest`; Sharpness `0 .. 20`):**
  Controls Gamescope's hardware compute upscaler (`gamescopectl scaling_filter` / `scaling_sharpness`) live and at game launch across **all** Proton versions (`AMD FSR 1.0`, `Snapdragon SGSR 1 + RCAS`, `NVIDIA NIS v1.0.3`, or integer `Nearest`). Engages automatically whenever the game renders below native display resolution.
- **`cas_sharpen` — Universal FidelityFX CAS Vulkan Sharpening (`0 .. 100%`):**
  Injects GE-Proton's built-in `vkBasalt` Vulkan post-processing layer (`ENABLE_VKBASALT=1` with an auto-generated per-app `vkBasalt_<appid>.conf`) to apply **AMD FidelityFX Contrast Adaptive Sharpening (CAS)** directly to the Vulkan swapchain — working in **every** DX9/DX11/DX12/Vulkan game even at `100%` native resolution (toggleable live in-game with the `Home` key).
- **`fsr4_rdna3` — FSR 4 AI Upgrade (RDNA3 INT8):**
  Sets `PROTON_FSR4_UPGRADE=1`, `PROTON_FSR4_RDNA3_UPGRADE=1`, `DXIL_SPIRV_CONFIG=wmma_rdna3_workaround`, and `DISABLE_LAYER_MESA_ANTI_LAG=1` for this game only. Upgrades DirectX 12 **FSR 3.1** titles to AI-driven **AMD FSR 4 (INT8 WMMA)** on Fremont's Navi 33 GPU (+15–30% FPS when stepping down one upscaler quality tier at equal or cleaner image stability).
- **`fsr4_hud` — Show FSR 4 Watermark** *(shown when `fsr4_rdna3` is ON)*:
  Sets `PROTON_FSR4_INDICATOR=1` and `FSR4_WATERMARK=1` to confirm active FSR 4 engagement in-game.
- **`upscaler_dll_upgrade` — Upgrade Bundled FSR 3.1 & XeSS DLLs:**
  Sets `PROTON_FSR3_UPGRADE=1` and `PROTON_XESS_UPGRADE=1` in GE-Proton so outdated bundled FidelityFX FSR 3.x and Intel XeSS (`libxess.dll`, accelerated via RDNA3 INT8 `DP4a`) libraries are automatically replaced with the newest SDK versions for this game.
- **`dlss_nvapi` — Unlock DLSS / NVAPI Inputs (OptiScaler & FG Mods):**
  Sets `PROTON_FORCE_NVAPI=1`, `DXVK_ENABLE_NVAPI=1`, `DXVK_NVAPI_ALLOW_OTHER_DRIVERS=1`, and `PROTON_DLSS_UPGRADE=1` **strictly for this game** — unlocking greyed-out NVIDIA DLSS / Frame Generation menus for *OptiScaler* / *DLSSG-to-FSR3* mods without breaking native AMD FSR detection in any other game.
- **`wine_fsr` & `wine_fsr_strength` — Legacy Wine Fullscreen FSR 1 (`off`, `ultra_quality`, `quality`, `balanced`, `performance`; Sharpness `0 .. 5`):**
  CLI-accessible fallback (`WINE_FULLSCREEN_FSR=1`) for custom Proton builds such as Proton-CachyOS that retain the legacy fshack spatial upscaler.

### B. Global Vulkan, RADV & Proton Engine Options (`/etc/optml/config.json`)

### `proton.vkd3d_8gb_vram` — 8 GB VRAM ReBAR Spill Guard (`no_upload_hvv`)
- **Values:** `false` (Stock), `true` (Strongly Recommended for DX12 AAA Games)
- **Why it matters on Fremont:** Fremont's Navi 33 has **8 GB GDDR6** with full **8 GB Resizable BAR (`HOST_VISIBLE` VRAM)** enabled. Without this guard, `vkd3d-proton` exposes the entire 8 GB VRAM pool for DirectX 12 CPU upload heaps, causing texture-heavy DX12 games to exhaust 8 GB VRAM prematurely and spill over PCIe into system RAM (-20% to -50% FPS drops).
- **Impact:** Sets `VKD3D_CONFIG=no_upload_hvv`, saving **500–1200 MB of usable VRAM** in DirectX 12 games and preventing catastrophic 8 GB VRAM-spill stutters.

### `proton.radv_nircache` & `proton.radv_transfer_queue` — Mesa 26 RADV Accelerators
- **Values:** `false` (Stock), `true`
- **How it works:** Configures `RADV_PERFTEST` in Fremont's `vulkan-radeon 26.2`:
  - **`nircache`:** Caches compiled RADV NIR shader intermediates on disk/memory to speed up pipeline creation and cut traversal shader-compile micro-stutters.
  - **`transfer_queue`:** Activates Navi 33's dedicated asynchronous `SDMA0`/`SDMA1` DMA queues for background Vulkan texture/asset uploads concurrently with 3D rendering.

### `proton.shader_cache_gb` — Mesa Shader Cache Size Cap
- **Values:** `default` (~1 GB), `4g`, `10g` (Recommended), `20g`
- **Impact:** Sets `MESA_SHADER_CACHE_MAX_SIZE` so large Unreal Engine 5 / DX12 shader caches are never evicted and recompiled when switching across multiple installed games.

### `proton.mesa_anti_lag` — AMD Vulkan Anti-Lag 2 + Universal 1-Frame Low-Latency
- **Values:** `auto` (Stock), `force_on` (Universal Low-Latency), `force_off`
- **Impact:** In `auto` mode, only games natively calling `VK_AMD_anti_lag` engage Anti-Lag 2. Setting **`force_on`** enables `ENABLE_LAYER_MESA_ANTI_LAG=1` **and** injects `DXVK_LATENCY_SLEEP=1` + `VKD3D_SWAPCHAIN_LATENCY_FRAMES=1` (cutting VKD3D-Proton's default 3-frame swapchain latency queue down to 1 frame) so **every** DX9/DX11/DX12 game (including *Hades II*) gets measurably lower input latency! Automatically bypassed for any game that has `fsr4_rdna3` enabled.

### `proton.ntsync` — Kernel 7.2 `ntsync` Synchronization (`PROTON_USE_NTSYNC`)
- **Values:** `false` (Stock), `true`
- **Impact:** Sets `PROTON_USE_NTSYNC=1` so both Valve Proton 11 and GE-Proton utilize Fremont's built-in `/dev/ntsync` Linux 7.2 kernel driver instead of futex `fsync`, cutting Wine thread-synchronization overhead and improving 1% lows in CPU-intensive games.

### `proton.wayland` & `proton.wayland_hdr` — Native Wine Wayland & Wayland HDR
- **Values:** `false` (Stock), `true`
- **Impact:** `proton.wayland` sets `PROTON_ENABLE_WAYLAND=1` to bypass Xwayland translation latency in GE-Proton; `proton.wayland_hdr` (shown only when `proton.wayland` is `true`, avoiding washed-out HDR WSI overrides on SDR Xwayland screens) sets `PROTON_ENABLE_HDR=1`.

### `proton.dxvk_frame_pace` — Driver-Level Frame Pacing & Latency Sleep
- **Values:** `off` (Stock), `low_latency`, `30`, `40`, `60`, `120`
- **Impact:** Enables `DXVK_LATENCY_SLEEP=1` (and optional engine-side `DXVK_FRAME_RATE` / `VKD3D_FRAME_RATE` caps at `30`, `40`, `60`, or `120` FPS), delivering noticeably lower input lag and tighter frame-time variance than external compositor frame limiters.

---

## 6. Bootloader Options (`[Reboot Required]`)

### `GPU OverDrive Kernel Unlock` (`optml overdrive-boot enable|disable`)
- **Stock:** `0xfff7bfff` (Disabled) | **Unlocked:** `0xfff7ffff` (Enabled)
- **How it works:** Appends `amdgpu.ppfeaturemask=0xfff7ffff` to `GRUB_CMDLINE_LINUX_DEFAULT` in `/etc/default/grub` and updates `/efi/EFI/steamos/grub.cfg` to set Bit 14 (`PP_OVERDRIVE_MASK`).
- **Impact:** **Enabling this flag itself does not overclock or alter stock behavior** — it simply unlocks `/sys/class/drm/card0/device/pp_od_clk_voltage` so that `gpu.vddgfx_offset_mv`, `gpu.sclk_max_mhz`, `gpu.sclk_min_mhz`, and `gpu.mclk_max_mhz` can be adjusted live at runtime without any further reboots. Only toggling this GRUB flag on or off requires a system restart.

### `HDMI 2.1 FRL >60Hz Unlock` (`optml hdmi-frl-boot enable|disable`)
- **Stock:** `amdgpu.dcfeaturemask=0x2` (HDMI 2.0 TMDS `600 MHz` = 18 Gbps cap) | **Unlocked:** `amdgpu.dcfeaturemask=0x402` (`DC_HDMI_FRL_MASK` enabled)
- **Root-Cause Discovery on Fremont (`linux-neptune-72`):** Valve compiled full native AMD HDMI 2.1 Fixed Rate Link (`4×12 Gbps = 48 Gbps` `dcn321_hpo_frl_*`) + VESA DSC 1.2a support into Fremont's kernel, yet left `dc->config.enable_hdmi_frl` (`dc + 0x4f6`) gated off behind `amdgpu.dcfeaturemask` bit `0x400` (`0x2` by default). Without bit `0x400`, `populate_hdmi_info_from_connector()` ignores the monitor's HDMI Forum VSDB FRL/DSC capabilities (`max_frl_rate = 0`) and prunes every mode exceeding `600 MHz` pixel clock (capping `3440×1440` and `4K` displays to `60 Hz` over `HDMI-A-1`).
- **Impact:** Setting `amdgpu.dcfeaturemask=0x402` in GRUB unlocks native **HDMI 2.1 FRL up to 48 Gbps + DSC 1.2a** on `HDMI-A-1` (enabling `120 Hz / 240 Hz / 360 Hz` at `3440×1440` and `120–240 Hz` at `4K` with an Ultra High Speed HDMI 2.1 cable, with automatic fallback to TMDS if link training ever fails). Alternatively, connecting via **`DP-1` (DisplayPort 1.4 HBR3 + DSC)** supports high refresh rates and VRR out of the box.

### `Zen 4 SRSO Safe-RET Bypass` (`optml srso-boot enable|disable`)
- **Stock:** `Safe RET` active | **Bypassed:** `spec_rstack_overflow=off`
- **How it works:** Adds or removes `spec_rstack_overflow=off` in `/etc/default/grub` and runs `update-grub`. By default, Linux enables AMD Zen 4's software `Safe RET` (`srso_alias_untrain_ret`) mitigation for Speculative Return Stack Overflow (`CVE-2023-20569`, a local speculative side-channel relevant primarily to multi-tenant cloud VMs).
- **Impact:** Eliminates return-thunk overhead on every kernel function return (`futex`, `ntsync`, `drm_ioctl` Vulkan submissions, VFS reads), delivering **+2–6% higher CPU/draw-call throughput** in CPU-bound Proton/DXVK/VKD3D-Proton games on a dedicated gaming console with zero stability risk.

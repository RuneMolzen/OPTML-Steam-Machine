# Complete Options & Presets Reference (OPTML Steam Machine)

This guide documents **every tunable setting and preset** exposed in the **OPTML Tuning** SteamOS Quick Access Menu (QAM) overlay and the `optml` CLI, detailing how each option works and its real-world impact on **gaming performance (FPS / frametimes), power efficiency (Watts), thermals, and stability**.

> **Maintenance Rule:** Whenever an option or preset is added, modified, or removed in `scripts/optml.py` or `decky-optml/src/index.tsx`, this document and [`docs/tuning-architecture.md`](./tuning-architecture.md) must be updated in lockstep.

---

## 1. Built-In Tuning Presets (`optml preset <name>`)

| Preset | Goal | Key Changes & Real-World Effect |
|---|---|---|
| **`stock`** | Factory Baseline | Restores all 25 runtime parameters to Valve's out-of-the-box defaults (`0 mV` offset, `110 W` GPU, `28/41/51 W` CPU, `scx_lavd` off, `swappiness=60`). |
| **`balanced-uv`** | Recommended Daily Gaming | **`-25 mV` GPU undervolt**, **`1175 MHz` (`18.8 Gbps`) VRAM**, `3d_fullscreen` GPU profile, **`scx_lavd` Autopilot**, background pinning to Zen 4c, `30/43/53 W` CPU (`600 s` window), NMI watchdog off, `swappiness=20`, **SSD Wear Guard + `15 s` writeback**. Higher sustained clocks and smoother 1% lows at lower temperatures and reduced SSD wear. |
| **`max-perf`** | Maximum FPS & 1% Lows | **`-35 mV` GPU undervolt**, **`2525 MHz` GPU boost**, **`1200 MHz` (`19.2 Gbps`) VRAM**, `3d_fullscreen`, **`scx_lavd` Performance**, `performance` EPP + `max_performance` SMU bias, `30/43/53 W` CPU (`1800 s` STAPM / `60 s` Slow), `performance` PCIe ASPM, `swappiness=15`, **SSD Wear Guard + `15 s` writeback**. |
| **`quiet-eff`** | Efficiency Sweet-Spot (~95–98% FPS at ~25–30 W Less Power) | **`-30 mV` GPU undervolt**, **`85 W` GPU TGP** + **`2150 MHz` sweet-spot clock cap**, `1175 MHz` VRAM, **`22/28/35 W` CPU** + **`4300 MHz` Zen 4 cap**, **`Dynamic` Auto-EPP**, **`scx_lavd` Balanced**, `powersave` PCIe ASPM, **SSD Wear Guard + RAM Logs + `15 s` writeback**. |
| **`ultra-eco`** | Maximum Energy & SSD Saving (2D / Indie / Retro / Media) | **`-35 mV` GPU undervolt**, **`60 W` GPU TGP**, `1700 MHz` max SCLK, `power_saving` GPU profile, **`15/18/22 W` CPU**, **CPU Boost disabled (`3.20 GHz` cap)**, **`scx_lavd` Powersave (Core Compaction)**, `power` EPP, `powersupersave` PCIe ASPM, **SSD Wear Guard + RAM Logs + `30 s` writeback**. |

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
- **How it works:** Uses CPU affinity masks (`sched_setaffinity`) to confine `steamwebhelper`, `PluginLoader`, PipeWire audio, and Linux background daemons strictly to the 4× Zen 4c cores (`CPU 1–3, 5, 7–9, 11`).
- **Impact:** Improves **both gaming performance and energy efficiency**: primary game threads get uncontested access to the `+36%` higher-clocked Zen 4 cores (`4.86 GHz`), while background browser/OS wakeups stop waking the high-voltage Zen 4 cores out of deep sleep.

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

### `sys.split_lock_mitigate` — Split-Lock Mitigation
- **Values:** `0` (Stock / Off), `1` (Enabled)
- **How it works:** Some older or anti-cheat-heavy Windows games running under Proton execute atomic instructions across cache-line boundaries ("split locks").
- **Impact:** Keep at **`0` (OFF)**: when set to `1`, the Linux kernel intentionally stalls offending game threads with a severe latency penalty, causing massive FPS drops/stutters.

---

## 5. Bootloader Option (`[Reboot Required]`)

### `GPU OverDrive Kernel Unlock` (`optml overdrive-boot enable|disable`)
- **Stock:** `0xfff7bfff` (Disabled) | **Unlocked:** `0xfff7ffff` (Enabled)
- **How it works:** Appends `amdgpu.ppfeaturemask=0xfff7ffff` to `GRUB_CMDLINE_LINUX_DEFAULT` in `/etc/default/grub` and updates `/efi/EFI/steamos/grub.cfg` to set Bit 14 (`PP_OVERDRIVE_MASK`).
- **Impact:** **Enabling this flag itself does not overclock or alter stock behavior** — it simply unlocks `/sys/class/drm/card0/device/pp_od_clk_voltage` so that `gpu.vddgfx_offset_mv`, `gpu.sclk_max_mhz`, `gpu.sclk_min_mhz`, and `gpu.mclk_max_mhz` can be adjusted live at runtime without any further reboots. Only toggling this GRUB flag on or off requires a system restart.

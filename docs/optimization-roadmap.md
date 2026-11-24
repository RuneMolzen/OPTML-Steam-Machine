# Optimization Roadmap & Hidden Performance Analysis: Valve Steam Machine ("Fremont")

Because the 4 disabled GPU Compute Units are physically fused off via on-die OTP eFuses (see [GPU CU Unlock Analysis](./gpu-cu-unlock-analysis.md)), we analyzed the entire Fremont platform across software, SMU/OverDrive, UEFI firmware, and hardware to identify **real, unlockable performance headroom**.

---

## Overview Ranked by Impact & Complexity

| Rank | Area / Lever | Type | Expected Impact | Risk / Effort |
|---|---|---|---|---|
| **1** | **Populate 2nd DDR5 SO-DIMM (`P0 CHANNEL B` is empty!)** | Hardware (Plug & Play) | **+100% CPU RAM bandwidth** (`44.8 → 89.6 GB/s`), major uplift in 1% lows | Very Low |
| **2** | **GPU OverDrive: UV (`VDDGFX`) + Samsung GDDR6 OC (`MCLK`) + `SCLK`** | Kernel Flag + Live Sysfs | Higher sustained boost in 110 W envelope + up to +6.7% VRAM bandwidth | Low–Medium |
| **3** | **Hybrid CPU Optimization (2× Zen 4 @ 4.86 GHz vs. 4× Zen 4c @ 3.57 GHz)** | Live Software / Affinity | Up to **+36% clock headroom** on game threads via background isolation | Very Low |
| **4** | **CPU SMU Power & Boost Window Tuning (`STAPM` / `Slow` / `Fast` / `Time`)** | Live SMU Mailbox | Holds `43 W` / `53 W` CPU boost significantly longer (`SMU 76.3.0`) | Low |
| **5** | **GPU Workload Profiles (`pp_power_profile_mode` = `3d_fullscreen`)** | Live Sysfs | Eliminates part-load `FCLK`/`SCLK` downclocking stutters | Very Low |
| **6** | **External SPI BIOS Modding (`AmdSetupPHX` CBS: DDR5 Timings, PBO, CO)** | 1.8V SPI Flasher (`PSB=0`!) | Tighter SK Hynix DDR5 subtimings, CPU Curve Optimizer & PBO unlock | High (Full SPI backup mandatory) |
| **7** | **Thermal & VRM Mods (PTM7950 / Putty / Shunt / EVC2)** | Physical Hardware Mod | Lower hotspot/VRAM temps or >110 W GPU power envelope | Medium–High |

---

## 1. Biggest Factory Bottleneck: Single-Channel System RAM

- **Finding:** The Fremont motherboard features **2 standard DDR5 SO-DIMM slots** (up to 64 GiB), yet ships from the factory with **only a single 16 GiB module** (SK Hynix `HMCG78AGBSA095N`, 1Rx8 DDR5-5600) in `P0 CHANNEL A` — **`P0 CHANNEL B` is completely unpopulated!**
- **Impact:** The CPU runs at half memory bus width (`44.8 GB/s` instead of `89.6 GB/s`). Because Phoenix2 carries 16 MB of L3 cache, L3 misses in CPU-intensive games hit single-channel latency/bandwidth directly.
- **Upgrade:** Install a matching **16 GiB DDR5-5600 SO-DIMM (`HMCG78AGBSA095N`)** in `P0 CHANNEL B` for instant true Dual-Channel operation without voiding hardware integrity.

---

## 2. GPU Undervolting (UV), VRAM & SCLK Overclocking (`Navi 33` / `SMU 13.0.7`)

### A. Unlocking OverDrive (`amdgpu.ppfeaturemask`)
- SteamOS's Neptune kernel already compiles in full `smu_v13_0_7` OverDrive support (`smu_v13_0_7_od_edit_dpm_table`, `smu_v13_0_7_dump_od_table`, `smu_v13_0_7_set_power_limit`), but masks out Bit 14 (`PP_OVERDRIVE_MASK = 0x4000`) via `0xfff7bfff`.
- Setting `amdgpu.ppfeaturemask=0xfff7ffff` in GRUB unlocks `/sys/class/drm/card0/device/pp_od_clk_voltage` across reboots (automated by [`scripts/install.sh`](../scripts/install.sh)).

### B. Verified Tuning Levers
1. **Samsung GDDR6 VRAM Overclocking (`MCLK` up to `1200 MHz`):**
   - Populated with **Samsung `K4ZAF325BC`** 16-Gbit GDDR6 chips (stock `1124/1125 MHz` = 18 Gbps / `288 GB/s`).
   - With all 64 ROPs enabled on a 128-bit bus, Navi 33 scales directly with memory bandwidth up to the SMU ceiling of **`1200 MHz` (`19.2 Gbps` = `307.2 GB/s`)**.
2. **GPU Undervolting (`VDDGFX_OFFSET` `-100 .. 0 mV`) & `SCLK` (`up to 2550 MHz`):**
   - Negative voltage offsets lower power draw across the entire V/F curve, allowing higher sustained clocks inside the **110 W TGP** cap while reducing hotspot temperatures.
3. **Runtime Workload Profiles (`pp_power_profile_mode`):**
   - Switching from `0 BOOTUP_DEFAULT` to `1 3D_FULL_SCREEN` or `5 COMPUTE` prevents aggressive `SCLK`/`FCLK` downclocking in CPU-bound scenes.

---

## 3. Hybrid CPU (`Phoenix2`) — Thread Pinning, EPP & SMU Power Tuning

### A. Exploiting the Zen 4 vs. Zen 4c Clock Asymmetry
`acpi_cppc` probing of `AMD Custom CPU 1772` (`Family 25, Model 124 / 0x7C`) revealed an asymmetric hybrid layout:
- **2× Zen 4 Classic:** `Core 0` (`CPU 0, 6`) & `Core 4` (`CPU 4, 10`) → **`highest_perf = 196` = `4863.5 MHz`**
- **4× Zen 4c Dense:** `Core 1, 2, 3, 5` (`CPU 1,7 / 2,8 / 3,9 / 5,11`) → **`highest_perf = 144` = `3573.2 MHz`** (`-1.29 GHz` / `-26.5%` lower Fmax!)
- **Live Software Optimizations (implemented in `optml`):**
  1. **Background Isolation (`cpu.hybrid_pin_background=true`) & IRQ Offload (`cpu.irq_pin_zen4c=true`):** Pins `steamwebhelper`, `PluginLoader`, PipeWire audio, debug/OS daemons, and hardware I/O interrupts (`xhci_hcd`, network, `amdgpu`, `nvme0q0`) to the 4 Zen 4c cores (`1-3,5,7-9,11`), keeping the **4.86 GHz Zen 4 cores (`0,4,6,10`)** dedicated to primary game/render threads.
  2. **EPP (`cpu.epp=performance`) & Zen 4 SRSO Bypass (`spec_rstack_overflow=off`):** Eliminates frequency ramp-up latency in `amd_pstate` and removes Zen 4 `Safe RET` kernel return-thunk overhead (+2–6% CPU syscall/draw-call throughput).
  3. **Memory/I/O Latency & Daemon Trimming (`sys.mem_latency_tune=true`, `sys.trim_bg_services=true`):** Disables proactive THP background page-compaction stalls (`vm.compaction_proactiveness=0`, `vm.page_lock_unfairness=1`), caps dirty writeback bursts (`256/64 MiB`), and pauses non-essential debug/print daemons (`gpu-trace`, `steamos-devkit`, `steamos-log-submitter`, `cups`). Note that Valve's Neptune `7.2.7` kernel already enables `MGLRU (0x0007)`, `/dev/ntsync`, `amd_iommu=off`, `Resizable BAR (8 GiB)`, and `dmemcg-booster`.

### B. CPU SMU Power, Current & Time Constants (`SMU 76.3.0`)
- Verified live SMU ceilings via `MP1` (`0x03B10528`): `STAPM` up to **`30 W`** (stock `28 W`), `PPT Slow` up to **`43 W`** (stock `41 W`), `PPT Fast` up to **`53 W`** (stock `51 W`), plus full control over **`stapm_time` (`0x18`, up to `3600 s`)** to sustain the `43 W` Slow PPT budget far longer during extended gaming sessions.
- Runtime Curve Optimizer (`MP1 0x4B/0x4C`, `PSMU 0x53/0x5D`) returns `0xff` (locked in `SMU 76.3.0` unless unlocked via SPI BIOS modding).

---

## 4. Advanced Firmware & Hardware Modding

### A. External 1.8V SPI BIOS Modding (`AmdSetupPHX` / AGESA CBS) — Possible Because `PSB = 0`!
- Full AGESA CBS setup structures (`AmdSetupPHX`, `1667 B` and `AMD_PBS_SETUP`, `1284 B`) exist in UEFI NVRAM, but OS/EFI-Shell tools (*Smokeless_UMAF*) are blocked at runtime by **`AmdVariableProtection = 0x01`**.
- **Key Enabler:** Because Valve **did not fuse AMD Platform Secure Boot (`PSB = 0`)** and `SecureBoot = 0`, an external **1.8V SPI programmer** (e.g., CH341A + 1.8V adapter or RP2040 `serprog`, **always after taking dual verified 1:1 SPI dumps!**) can patch `AmdVariableProtection` / `AmdSetupPHX` in the BIOS image to unlock **DDR5 subtiming tuning, memory clocks >5600 MT/s, PBO, and BIOS-level CPU Curve Optimizer**.

### B. Physical Thermal & Power Mods
1. **Thermal Interface Upgrade (PTM7950 + High-Conductivity Putty):** Phase-change pads on CPU/GPU dies and premium thermal putty on the 4 Samsung GDDR6 chips/VRMs reduce junction and memory temperatures for quieter fan curves and rock-solid `1200 MHz` VRAM clocks.
2. **GPU Shunt Mod / Digital VRM Control (ElmorLabs EVC2):** Only relevant if a heavy overclock saturates the `110 W` TGP ceiling and PSU/VRM thermal budgets are verified under sustained load.

---

## 5. Implementation Status

All safe, reversible software and SMU optimizations above are implemented in [`scripts/optml.py`](../scripts/optml.py) and exposed in-game through the **OPTML Tuning** SteamOS Quick Access Menu plugin ([`decky-optml/`](../decky-optml/)). See [Tuning Architecture & Parameter Reference](./tuning-architecture.md) for full implementation details.

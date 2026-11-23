# OPTML Steam Machine

**OPTML** is a hardware research repository and fail-safe performance tuning suite for the **Valve Steam Machine ("Fremont")** running SteamOS.

It provides both an **in-game, controller-native SteamOS Quick Access Menu (QAM) overlay** and a **persistent command-line tool (`optml`)** to unlock and tune GPU OverDrive (undervolting, core boost, GDDR6 VRAM clocks), hybrid CPU power/scheduling (`2× Zen 4` + `4× Zen 4c`), cooling curves, and kernel latency settings — protected by an automatic boot-crash rollback watchdog.

---

## Key Hardware Findings

1. **GPU Compute Unit (CU) Unlock Investigation (`1002:7481` Semi-Custom Navi 33):**
   - Ships with **28 active CUs** (out of 32 physical CUs on Navi 33 silicon) and **all 64 ROPs enabled**.
   - Direct silicon register inspection (`GC 11.0.2`) proved that the 4 disabled CUs (`WGP 3` in `SE0/SA1` and `SE1/SA1`) are **physically fused off via on-die OTP eFuses** (`CC_GC_SHADER_ARRAY_CONFIG = 0xfff80001`, `WRITE_DIS = 1`), while the VBIOS/driver mask (`GC_USER_SHADER_ARRAY_CONFIG = 0xfff00000`) already leaves all 32 CUs unmasked. They cannot be unlocked via software or VBIOS modding.
2. **Real Unlockable Performance Headroom:**
   - **GPU OverDrive (`SMU 82.92.0`):** Hidden by default behind `amdgpu.ppfeaturemask=0xfff7bfff`. Unlocking Bit 14 exposes live **voltage offset (`-100 .. 0 mV`)**, **SCLK boost (`up to 2550 MHz`)**, and **Samsung GDDR6 VRAM overclocking (`up to 1200 MHz / 19.2 Gbps`)** within the **110 W TGP** envelope.
   - **Asymmetric Hybrid CPU (`AMD Custom CPU 1772` / Phoenix2):** Features **2× Zen 4 Classic cores (`4.86 GHz`)** alongside **4× Zen 4c Dense cores (`3.57 GHz`)**. Pinning background Steam/audio/OS daemons to Zen 4c keeps the `+36%` faster Zen 4 cores dedicated to game threads, while `SMU 76.3.0` allows raising sustained/peak power limits (`30 W STAPM / 43 W Slow / 53 W Fast`) and extending boost windows (`up to 3600 s`).
   - **Factory Single-Channel RAM Bottleneck:** Ships with `1× 16 GiB DDR5-5600` SO-DIMM in `P0 CHANNEL A` while **`P0 CHANNEL B` is empty**. Installing a second SO-DIMM immediately doubles CPU memory bandwidth (`44.8 → 89.6 GB/s`).

---

## Installation

### Option A: Install Directly on the Steam Machine
Clone the repository on your Steam Machine and run the universal installer (no Node.js build tools required — prebuilt QAM plugin bundle is included):

```bash
git clone https://github.com/RuneMolzen/OPTML-Steam-Machine.git
cd OPTML-Steam-Machine
chmod +x scripts/install.sh
./scripts/install.sh
```

### Option B: Remote Install Over SSH
From another machine with SSH access configured (e.g., host alias `steam-machine`):

```bash
./scripts/install-remote.sh steam-machine
```

> **First-Time Note:** `install.sh` automatically installs **Decky Loader** (if not already present), deploys the **OPTML Tuning** QAM plugin, sets up the `optml` systemd persistence + 45s Boot-Crash-Guard services, and enables the GPU OverDrive kernel flag (`amdgpu.ppfeaturemask=0xfff7ffff`). If GPU OverDrive was not previously active in your kernel, **reboot once** after installation so all GPU clock/voltage sliders become live.

---

## Usage: In-Game Controller Overlay (SteamOS Quick Access Menu)

You can adjust clocks, undervolt offsets, power limits, and fan speeds **live while playing a game** using either a controller or keyboard:

1. Open the **SteamOS Quick Access Menu** (same sidebar where the Performance Overlay lives):
   - **Controller:** Press **`Guide / Xbox / Steam + A`** (or the **`...`** Quick Access button)
   - **Keyboard:** Press **`Ctrl + Shift + Tab`**
2. Select the **Plug icon (Decky Loader)** at the bottom of the sidebar and open **OPTML Tuning**.

### Overlay Controls & Features
- **Zero-Overhead On-Demand Telemetry:** Reads GPU `SCLK`, `VRAM MCLK`, `VDDGFX` mV, `PPT` wattage, Edge/Hotspot/VRAM temperatures, CPU `STAPM`/`Slow`/`Fast` draw, `Tctl` temperature, and fan RPM **once on menu open** (`0.00%` background CPU/SMU polling while gaming!), with a 1-click **Refresh Telemetry Snapshot** button and an optional **Live Monitor** toggle that automatically pauses the instant the menu closes.
- **Collapsible Category Accordions & Unclipped Controls (28 Live Runtime Controls — *Zero Reboot Required*):**
  - Categories can be collapsed/expanded with `A` for fast controller navigation, displaying active customization badges (`• N`), unclipped slider values, and inline selectors that preserve focus position:
  - **GPU OverDrive & Efficiency:** Curve/Voltage Offset (`-100 .. 0 mV`), Max Boost Clock (`500 .. 2550 MHz`), Samsung GDDR6 VRAM Clock (`456 .. 1200 MHz`), TGP Power Limit (`55 .. 110 W`), Workload Profile (`3D Fullscreen`, `VR`, `Compute`, `Power Saving`, etc.), Min Clock, DPM Override.
  - **CPU, Scheduler & Hybrid:** SteamOS `scx_lavd` Hybrid BPF Scheduler (`Autopilot`, `Performance`, `Balanced`, `Powersave` Core Compaction), Pin Background Tasks to Zen 4c, `amd_pstate` EPP (including hardware `Dynamic` Auto-EPP), STAPM (`10 .. 30 W`), Slow PPT (`10 .. 43 W`), Fast PPT (`15 .. 53 W`), STAPM/Slow Boost Windows (`up to 3600 s`), Core Boost toggle, separate Zen 4 (`4864 MHz`) & Zen 4c (`3573 MHz`) clock caps, `Tctl` thermal target, VRM `TDC`/`EDC`, SMU Bias.
  - **SSD Lifespan & Memory:** SSD Wear Guard (`noatime` + weekly NVMe `fstrim`), RAM-Only System & Fan Logs (eliminates 86,400+ daily SSD log writes), SSD Writeback Coalescing (`5 .. 60 s`), `vm.swappiness` ZRAM tuning, Transparent Huge Pages (`THP`).
  - **Cooling, PCIe & Latency:** Unified System Fan RPM (`500 .. 1800 RPM`), PCIe Link Power Saving (`ASPM`), NMI Watchdog toggle, Split-Lock Mitigation.
  - Full explanations of how every option affects FPS, power draw, SSD longevity, and stability are in **[`docs/options-reference.md`](./docs/options-reference.md)**.
- **Persistence vs. Safe In-Game Testing:**
  - **Persist Across Reboots (`ON` by default):** Saves settings to `/etc/optml/config.json` so they automatically survive reboots, sleep/resume, and SteamOS updates. Switch **`OFF`** when experimenting with aggressive clocks/undervolts so changes remain temporary until reboot.
  - **Instant Apply on Change (`ON` by default):** Smoothly applies slider movements live after a `450 ms` controller D-Pad debounce, alongside an explicit **Apply Changes** button, **1-Click Presets** (`Balanced UV`, `Max Perf`, `Quiet Efficiency`, `Ultra Eco`), and **Reset All to Factory Stock** at the bottom of the menu.
- **Explicit `[Reboot Required]` Marking:**
  - Only **one** setting requires a reboot when toggled: **Bootloader → `GPU OverDrive Kernel Unlock [Reboot Required]`** (`amdgpu.ppfeaturemask` in GRUB). Once enabled, every GPU and CPU slider applies live in-game without restarting.

---

## Usage: Command-Line Interface (`optml`)

All settings can also be inspected or scripted from a local terminal or over SSH:

```bash
# Show live hardware telemetry, active limits, and saved overrides (add --json for machine-readable JSON)
optml status

# List all tunable keys, factory defaults, allowed ranges, and built-in presets
optml options

# Apply settings immediately AND save persistently across reboots
optml set gpu.vddgfx_offset_mv=-25 gpu.mclk_max_mhz=1175 gpu.power_profile=3d_fullscreen
optml set cpu.stapm_limit_w=30 cpu.slow_limit_w=43 cpu.fast_limit_w=53 cpu.stapm_time_s=600 cpu.epp=performance cpu.hybrid_pin_background=true

# Apply a built-in preset persistently (stock | balanced-uv | max-perf | quiet-eff)
optml preset balanced-uv

# Test aggressive values TEMPORARILY (not written to persistent config; reverts on reboot)
optml set --temp gpu.vddgfx_offset_mv=-60 gpu.sclk_max_mhz=2550

# Immediately reset all GPU, CPU, fan, and kernel settings back to factory stock
optml reset
```

---

## Fail-Safe & Crash Recovery

Every option exposed by OPTML is reversible and guarded against unstable undervolts/overclocks:

1. **Automatic 45-Second Boot-Crash-Guard:** If the machine crashes or fails to complete 45 seconds of uptime twice in a row (`unclean_boots >= 2`), `optml-apply.service` automatically enters **Safe Mode** on the next boot, backs up the unstable profile to `/etc/optml/config.failed.json`, and restores factory stock settings.
2. **One-Click / One-Command Reset:** Click **Reset All to Factory Stock** in the QAM overlay or run `optml reset` over SSH.
3. **File-Based Emergency Reset:** Creating an empty file at `/home/deck/OPTML_SAFE_MODE` or `/efi/OPTML_SAFE_MODE` (on the FAT32 EFI partition) forces an automatic stock reset on the next boot.
4. **Bootloader Rollback:** `optml overdrive-boot disable` removes the GRUB OverDrive parameter (original stock backups are stored at `/etc/default/grub.optml-stock` and `/efi/EFI/steamos/grub.cfg.optml-stock`).

---

## Repository Structure & Documentation

| Path | Description |
|---|---|
| [`docs/options-reference.md`](./docs/options-reference.md) | **User & tuner guide:** plain-language explanation and FPS/wattage/thermal impact of every single option & preset |
| [`docs/hardware-baseline.md`](./docs/hardware-baseline.md) | Complete hardware, VBIOS/VFCT, IP discovery, hybrid CPU, RAM, and SMU telemetry baseline |
| [`docs/gpu-cu-unlock-analysis.md`](./docs/gpu-cu-unlock-analysis.md) | Silicon register proof (`umr`), GFXOFF measurement methodology, eFuse physics & hardware mod analysis |
| [`docs/optimization-roadmap.md`](./docs/optimization-roadmap.md) | Ranked breakdown of software, SMU, dual-channel DDR5, and external 1.8V SPI BIOS modding (`PSB = 0`) |
| [`docs/tuning-architecture.md`](./docs/tuning-architecture.md) | Developer reference: full parameter schema, SMU opcodes, fail-safe design & QAM plugin build guide |
| [`scripts/`](./scripts/) | Core engine/CLI ([`optml.py`](./scripts/optml.py)), universal installer ([`install.sh`](./scripts/install.sh)), and SSH deployer ([`install-remote.sh`](./scripts/install-remote.sh)) |
| [`decky-optml/`](./decky-optml/) | SteamOS Quick Access Menu (Decky Loader) plugin source (`src/index.tsx`, `main.py`) and prebuilt bundle (`dist/index.js`) |


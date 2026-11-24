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

## Installation (Standalone / Any New Steam Machine)

### Option A: Zero-Clone 1-Liner on Any Brand-New Steam Machine
Open a terminal in Desktop Mode (or SSH into the Steam Machine) and run:

```bash
curl -fsSL https://raw.githubusercontent.com/RuneMolzen/OPTML-Steam-Machine/main/scripts/install.sh | bash
```
*(Add `-s -- --with-ge-proton` to also pre-install the latest GE-Proton automatically.)*

### Option B: Install from a Local Clone / USB Drive
```bash
git clone https://github.com/RuneMolzen/OPTML-Steam-Machine.git
cd OPTML-Steam-Machine
chmod +x scripts/install.sh
./scripts/install.sh
```

### Option C: Remote Install Over SSH
From another computer (supports `user@host` or `.env.local`):

```bash
./scripts/install-remote.sh steam-machine
```

> **Fully Automated Out-of-the-Box Setup:** On a brand-new factory Steam Machine, `install.sh` automatically prompts to set a `deck` password if none exists yet, creates a scoped `/etc/sudoers.d/optml` rule, installs **Decky Loader** (if missing) + the prebuilt **OPTML Tuning** QAM plugin (no Node.js needed), enables the `optml` systemd persistence + 45s Boot-Crash-Guard services, fixes the SteamOS `0.0W` CPU overlay bug immediately, and unlocks both **GPU OverDrive** (`amdgpu.ppfeaturemask=0xfff7ffff`) and **HDMI 2.1 FRL >60Hz (up to 360Hz)** (`amdgpu.dcfeaturemask=0x402`) in GRUB. **Reboot once** after first-time installation to activate the GRUB kernel flags.

---

## Usage: In-Game Controller Overlay (SteamOS Quick Access Menu)

You can adjust clocks, undervolt offsets, power limits, and fan speeds **live while playing a game** using either a controller or keyboard:

1. Open the **SteamOS Quick Access Menu** (same sidebar where the Performance Overlay lives):
   - **Controller:** Press **`Guide / Xbox / Steam + A`** (or the **`...`** Quick Access button)
   - **Keyboard:** Press **`Ctrl + Shift + Tab`**
2. Select the **Plug icon (Decky Loader)** at the bottom of the sidebar and open **OPTML Tuning**.

### Overlay Controls & Features
- **Zero-Telemetry, Zero-Polling UI:** The QAM overlay displays **no live telemetry sensors** and performs **zero SMU/PM-table polling** (neither in-game nor while navigating the menu), opening instantaneously in `<5 ms`. Use SteamOS's built-in Gamescope Performance Overlay (`...` → Performance) whenever you want in-game FPS/wattage/temp HUD graphs.
- **User-Saveable & Optionally Nameable Custom Presets:** Save your current slider configuration in `/etc/optml/presets.json` with 1 click (automatically named `Preset 1`, `Preset 2`, ... if left blank, or given a custom name via virtual/physical keyboard), and load, overwrite, rename, or delete presets anytime without losing them during a Factory Reset.
- **Three Dedicated QAM Tabs (`Hardware`, `Proton`, & `Status`):**
  - **`Hardware` Tab (32 Live Runtime Controls):**
    - **GPU OverDrive & Efficiency:** Curve/Voltage Offset (`-100 .. 0 mV`), Max Boost Clock (`500 .. 2550 MHz`), Samsung GDDR6 VRAM Clock (`456 .. 1200 MHz`), TGP Power Limit (`55 .. 110 W`), Workload Profile (`3D Fullscreen`, `VR`, `Compute`, `Power Saving`, etc.), Min Clock, DPM Override.
    - **CPU, Scheduler & Hybrid:** SteamOS `scx_lavd` Hybrid BPF Scheduler (`Autopilot`, `Performance`, `Balanced`, `Powersave` Core Compaction), Pin Background Tasks to Zen 4c, Offload Hardware I/O IRQs to Zen 4c, `amd_pstate` EPP (including hardware `Dynamic` Auto-EPP), STAPM (`10 .. 30 W`), Slow PPT (`10 .. 43 W`), Fast PPT (`15 .. 53 W`), STAPM/Slow Boost Windows (`up to 3600 s`), Core Boost toggle, separate Zen 4 (`4864 MHz`) & Zen 4c (`3573 MHz`) clock caps, `Tctl` thermal target, VRM `TDC`/`EDC`, SMU Bias.
    - **SSD Lifespan & Memory:** Memory & I/O Anti-Stutter (`compaction_proactiveness=0`, `page_lock_unfairness=1`, `256/64 MiB` dirty writeback bounds), SSD Wear Guard (`noatime` + weekly NVMe `fstrim`), RAM-Only System & Fan Logs (eliminates 86,400+ daily SSD log writes), SSD Writeback Coalescing (`5 .. 60 s`), `vm.swappiness` ZRAM tuning, Transparent Huge Pages (`THP`).
    - **Cooling, PCIe & Latency:** Unified System Fan RPM (`500 .. 1800 RPM`), PCIe Link Power Saving (`ASPM`), NMI Watchdog toggle, Pause Debug & Print Daemons (`gpu-trace`, `devkit`, `log-submitter`, `cups`), **SteamOS `0.0W` CPU Overlay Sensor Fix** (RAPL `energy_uj` access for `mangoapp`), Split-Lock Mitigation.
  - **`Proton` Tab (Guided 1 → 2 → 3 → 4 Workflow with Prerequisite Gating):**
    - **1. Proton Runtime (Prerequisite):** Verifies installed `GE-Proton` (`GE-Proton*-x86_64`) without redundant downloads, provides a SHA-512-verified **1-Click `GE-Proton` Installer**, and detects when Steam needs a 1-click **`Restart Steam Client`** to list newly installed GE-Proton in `Properties → Compatibility`.
    - **2. Upscaling (Game / Default):** Edits the **Global Default** when no game is running, and automatically switches to **`Active Game: <Title>`** while playing. Includes **Force Render Resolution** (`2560×1440`, `2560×1080` 21:9, `1080p`, `900p`, `720p`) + **Universal Gamescope Spatial Upscaler** (`AMD FSR 1.0`, `SGSR 1 + RCAS`, `NIS`, `Nearest`) + **Universal FidelityFX CAS Sharpening** (`vkBasalt`) for games without built-in upscalers (like *Hades II*), alongside **FSR 4 AI Upgrade (RDNA3 INT8)**, **Upgrade FSR 3.1 & XeSS DLLs**, and **Unlock DLSS/NVAPI for OptiScaler**.
    - **3. Vulkan & 8 GB VRAM (Always Ready):** **8 GB VRAM ReBAR Spill Guard (`VKD3D_CONFIG=no_upload_hvv`)**, Mesa 26 RADV `nircache` & Async SDMA `transfer_queue`, Expanded Mesa Shader Cache (`4–20 GB`), and **Universal Low-Latency / Anti-Lag 2** (`VK_LAYER_MESA_anti_lag` + `DXVK_LATENCY_SLEEP=1` + 1-frame `VKD3D_SWAPCHAIN_LATENCY_FRAMES=1`).
    - **4. Sync, Wayland & Frame Pacer:** Kernel 7.2 `ntsync` (`PROTON_USE_NTSYNC`), Native Wine Wayland (`PROTON_ENABLE_WAYLAND` + conditional Wayland HDR), and Driver-Level `DXVK_LATENCY_SLEEP` & Internal FPS Caps (`30 / 40 / 60 / 120 FPS`).
  - **`Status` Tab (Read-Only Live Effect & Diagnostics):**
    - Inspects the active game process (`/proc/<pid>/environ`, loaded `.dll`/`.so` modules, `/dev/ntsync` descriptors, XWayland render vs. display resolution, and kernel/SMU sysfs) and clearly marks every setting **`✓ ACTIVE`**, **`◷ ARMED`**, or **`⚠ NOT ACTIVE`** (explaining why an enabled setting has no effect on the current game and how to resolve it).
  - Full explanations of how every option affects FPS, power draw, SSD longevity, and stability are in **[`docs/options-reference.md`](./docs/options-reference.md)**.
- **Persistence vs. Safe In-Game Testing:**
  - **Persist Across Reboots (`ON` by default):** Saves settings to `/etc/optml/config.json` so they automatically survive reboots, sleep/resume, and SteamOS updates. Switch **`OFF`** when experimenting with aggressive clocks/undervolts so changes remain temporary until reboot.
  - **Instant Apply on Change (`ON` by default):** Smoothly applies slider movements live after a `500 ms` controller D-Pad debounce, alongside an explicit **Apply Changes** button, **Saved Custom Presets**, and **Reset All to Factory Stock** at the bottom of the menu.
- **Explicit `[Reboot Required]` Marking:**
  - Only **three** kernel boot flags require a reboot when toggled under **Bootloader**: `GPU OverDrive Kernel Unlock` (`amdgpu.ppfeaturemask=0xfff7ffff`), `HDMI 2.1 FRL >60Hz Unlock` (`amdgpu.dcfeaturemask=0x402` — unlocks native 48 Gbps HDMI 2.1 FRL + DSC up to 360 Hz on `HDMI-A-1`), and `Zen 4 SRSO Bypass` (`spec_rstack_overflow=off`).

---

## Usage: Command-Line Interface (`optml`)

All settings can also be inspected or scripted from a local terminal or over SSH:

```bash
# Show live hardware telemetry, active limits, and saved overrides (add --json or --no-telemetry)
optml status

# List all tunable keys, factory defaults, allowed ranges, and saved custom presets
optml options

# Apply settings immediately AND save persistently across reboots
optml set gpu.vddgfx_offset_mv=-30 gpu.mclk_max_mhz=1175 gpu.power_profile=3d_fullscreen
optml set cpu.stapm_limit_w=30 cpu.slow_limit_w=43 cpu.fast_limit_w=53 cpu.stapm_time_s=600 cpu.epp=performance cpu.hybrid_pin_background=true cpu.irq_pin_zen4c=true sys.mem_latency_tune=true

# Enable global 8 GB DX12 VRAM guard, RADV nircache & Kernel 7.2 NTSync, plus per-game FSR 4 for a specific Steam AppID
optml ge-proton install             # Optional: downloads & SHA-512-verifies latest x86_64 GE-Proton
optml set proton.vkd3d_8gb_vram=true proton.radv_nircache=true proton.shader_cache_gb=10g proton.ntsync=true
optml game-upscaler set 1145350 --name "Hades II" fsr4_rdna3=true upscaler_dll_upgrade=true

# Save, list, load, rename, or delete custom presets
optml preset save                   # Auto-saves as "Preset 1"
optml preset save "110W Max UV"     # Saves with custom name
optml preset list
optml preset load "110W Max UV"     # Add --temp to test until reboot
optml preset rename "Preset 1" "Quiet 85W"
optml preset delete "Quiet 85W"

# Test aggressive values TEMPORARILY (not written to persistent config; reverts on reboot)
optml set --temp gpu.vddgfx_offset_mv=-60 gpu.sclk_max_mhz=2550

# Immediately reset active GPU, CPU, fan, and kernel settings back to factory stock (keeps saved presets)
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


# Hardware & Firmware Baseline: Valve Steam Machine ("Fremont")

Captured on SteamOS Kernel `7.2.7-valve2-2-neptune-72-g31504582a073` (`x86_64`).

## 1. Platform, CPU & System Memory

| Component | Value / Identifier |
|---|---|
| **Product / Board (DMI)** | `Fremont` / `Fremont` |
| **System BIOS** | `F7F0108` (InsydeH2O; tools in `/usr/share/jupiter_bios_updater/`) |
| **CPU** | `AMD Custom CPU 1772` (`Family 25`, `Model 124 / 0x7C`, `Stepping 0`, Microcode `0xa70c005`) |
| **SoC Architecture** | **AMD Phoenix2 (Hybrid: 2× Zen 4 + 4× Zen 4c)**, 6 Cores / 12 Threads, `6× 1 MB L2`, `16 MB L3` |
| **Zen 4 Cores (`prefcore=196`)** | `Core 0` (`CPU 0, 6`) & `Core 4` (`CPU 4, 10`) – Base `3201 MHz`, **Max Boost `4863.5 MHz`** |
| **Zen 4c Cores (`prefcore=144`)** | `Core 1, 2, 3, 5` (`CPU 1,7 / 2,8 / 3,9 / 5,11`) – Base `3201 MHz`, **Max Boost `3573.2 MHz`** |
| **CPU Scaling Driver** | `amd_pstate = active` (`prefcore = enabled`, `boost = 1`, Default EPP: `balance_performance`) |
| **Integrated GPU (iGPU)** | Disabled (`07:00.0` Dummy Function / absent graphics controller `1002:145a`) |
| **System RAM (Factory)** | **16 GiB Single-Channel DDR5-5600 SO-DIMM** (`1.1 V`, 1Rx8, SK Hynix `HMCG78AGBSA095N` in `P0 CHANNEL A`) |
| **Second RAM Slot** | **`P0 CHANNEL B` is EMPTY from factory** (`No Module Installed`; board supports 2 SO-DIMMs up to `64 GiB`) |
| **NVMe Storage** | Kingston `OM3SGP4` PCIe 4.0 NVMe SSD (`2646:502f`, Rev `10`) |
| **Cooling / EC (`hwmon`)** | Unified CPU+GPU fan via `steamdeck_hwmon` + `jupiter-fan-control.service` (`fremont-config.yaml`: `500 .. 1800 RPM`; no separate fan wired to GPU ASIC) |

### Platform Security & UEFI Configuration Variables
- **AMD Platform Secure Boot (PSB):** **Disabled / Not Fused** (`SMN 0x03810994 = 0x00000000`, `SMN 0x03810998 = 0x50001001` → Bit 24 `PLATFORM_SECURE_BOOT_EN = 0`).
- **UEFI Secure Boot:** **Disabled** (`SecureBoot = 0x00`).
- **UEFI Setup Variables (`/sys/firmware/efi/efivars/`):**
  - `AmdSetupPHX` (`1667 B`, AGESA CBS options for CPU/PBO/CO/DDR5) & `AMD_PBS_SETUP` (`1284 B`) exist in NVRAM, but runtime writes from OS/EFI Shell are blocked by `AmdVariableProtection = 0x01` (`attr 0x26`, Authenticated Write).
  - `SD_SETUP_DATA` (`18 B`, `attr 0x07`), `CommonSetup` (`132 B`), and `JupiterFunctionConfigVariable` (`68 B`) are standard NV+BS+RT variables.

### Stock Kernel Boot Parameters (Factory Baseline)
```text
BOOT_IMAGE=/boot/vmlinuz-linux-neptune-72 console=tty1 rd.luks=0 rd.lvm=0 rd.md=0 rd.dm=0 rd.systemd.gpt_auto=no log_buf_len=4M amd_iommu=off amdgpu.lockup_timeout=5000,10000,10000,5000 ttm.pages_min=2097152 amdgpu.sched_hw_submission=4 amdgpu.dcdebugmask=0x20000 audit=0 fsck.mode=auto fsck.repair=preen loglevel=3 splash quiet plymouth.ignore-serial-consoles fbcon=vc:4-6
```

---

## 2. Discrete GPU (Semi-Custom Navi 33)

| Attribute | Value / Details |
|---|---|
| **PCI Device (`03:00.0`)** | `1002:7481` (Rev `0xc7`) – *Navi 33 [Radeon Graphics]* |
| **Subsystem ID** | `1E44:1717` (Valve Corp.) |
| **PCIe Topology** | Via PCIe Switch `1002:1478` (Upstream) / `1002:1479` (Downstream) |
| **PCIe Link** | PCIe 4.0 x8 (`16.0 GT/s`, current width `8` = max) |
| **VBIOS Version** | `113-D7461000-101` (`ver: 022.003.001.037.000001`, Build `00171149`, `2025/12/01`) |
| **VBIOS Source** | System UEFI ACPI table `/sys/firmware/acpi/tables/VFCT` (57,988 bytes; VBIOS image 57,856 bytes) |
| **SMU Firmware (`MP1`)** | `82.92.0` (`0x00525c00`, Driver-IF `0x35`, FW-IF `0x40`) |
| **Other Firmware** | DMCUB `0x07002D00`, IMU `0x0b214700`, RLC `0x61`, MEC `0xa1e`, MES `0x75`, MES_KIQ `0x102` |

### IP Discovery Blocks (`/sys/class/drm/card0/device/ip_discovery/die/0/`)
- **`GC[0]`:** `11.0.2` (RDNA3 / Navi 33, `gfx_v11_0`, `family = 145`, `external_rev_id = 0x10`, `harvest = 0x0`)
- **`MP0[0]` (PSP):** `13.0.7` | **`MP1[0]` (SMU):** `13.0.7` | **`SMUIO[0]`:** `13.0.8` | **`THM[0]`:** `13.0.7` | **`FUSE[0]`:** `13.0.7`
- **`UMC[0..3]`:** 4× `8.11.0` (4× 32-bit = 128-bit memory interface)
- **`DMU[0]` (Display Core):** `3.2.1` (DCN 3.2.1, DP-1 + HDMI-A-1 including DP-HDMI FRL PCON)
- **`MMHUB[0]` / `ATHUB[0]`:** `3.0.2` | **`DF[0]`:** `4.4.0` | **`NBIF[0]`:** `4.3.1` | **`PCIE[0]`:** `7.6.0`
- **`SDMA0[0]` / `SDMA1[0]`:** `6.0.2` | **`UVD/VCN[0]`:** `4.0.4`

---

## 3. Shader, ROP & VRAM Configuration

- **Shader Topology:** `2` Shader Engines (`SE`) × `2` Shader Arrays per SE (`SA`/`SH`) × `8` CUs (`4` WGPs) per SA = **32 physical CU slots (16 WGPs)**
- **Active CUs:** **28 CUs (14 WGPs)** (`cu_bitmap`: `SE0/SA0 = 0xff`, `SE0/SA1 = 0x3f`, `SE1/SA0 = 0xff`, `SE1/SA1 = 0x3f`)
- **Render Backends (ROPs):** **All 8 RBs active (64 ROPs)** (`backend_enable_mask = 0xff`, `num_rbs = 8`)
- **Address Config:** `GB_ADDR_CONFIG = 0x00000343` (`835`)
- **VRAM:** **8176 MB GDDR6** across **128-bit** (`288 GB/s` at 18 Gbps), populated with **Samsung `K4ZAF325BC`** 16-Gbit dies (`mem_info_vram_vendor = samsung`; VBIOS `vram_info` also includes profiles for SK Hynix `H56G42AS8DX014` and Micron `MT61M512M32E`)
- **Resizable BAR:** Fully enabled (**8192 MB BAR**, `vis_vram_size == vram_size == 8,573,157,376 bytes`), GTT `8192 MB`

---

## 4. Clocks, Power Limits & Power Management

### DPM States (`/sys/class/drm/card0/device/pp_dpm_*`)
| Domain | States | P-State / Note |
|---|---|---|
| **`SCLK` (GFX)** | `S: 0 MHz` (GFXOFF), `1: 255 MHz`, `2: 2209 MHz` (Stock) | `PSTATE_SCLK`: `1476 MHz` |
| **`MCLK` (VRAM)** | `0: 96 MHz`, `1: 456 MHz`, `2: 772 MHz`, `3: 1124 MHz` | `1124 MHz` = **18 Gbps GDDR6** (`PSTATE_MCLK`) |
| **`FCLK` (Infinity Cache / Fabric)** | `0: 500 MHz`, `1: 1341 MHz`, `2: 2161 MHz` | – |
| **`SOCCLK`** | `0: 417 MHz`, `1: 685 MHz`, `2: 1280 MHz` | – |

### Power Budgets & SMU Feature Masks
- **GPU TGP (`hwmon` `power1_cap*`):**
  - `power1_cap_default`: **110 W** (`110000000 µW`)
  - `power1_cap_max`: **110 W** (`110000000 µW`)
  - `power1_cap_min`: **55 W** (`55000000 µW`)
- **Idle Behavior:** BOCO Runtime-PM + SMU/IMU GFXOFF active (`0 MHz SCLK`, `96 MHz MCLK`, `18 mV VDDGFX`, ~`2.0 W` average SoC).
- **Kernel `amdgpu.ppfeaturemask`:** Factory `0xfff7bfff` (Bit 14 `PP_OVERDRIVE_MASK = 0x4000` masked out); unlocked by OPTML to **`0xfff7ffff`**.
- **Verified GPU OverDrive Bounds (`pp_od_clk_voltage`, SMU `82.92.0`):**
  - `OD_SCLK`: Default `255 MHz` (State 0) / `2450 MHz` (State 1), allowed range **`255 .. 2550 MHz`**
  - `OD_MCLK`: Default `97 MHz` (State 0) / `1125 MHz` (State 1), allowed range **`97 .. 1200 MHz` (`19.2 Gbps`)**
  - `OD_VDDGFX_OFFSET`: Default `0 mV`, allowed range **`-100 .. 0 mV`**
  - `GPU Fan` (`hwmon`): `0 .. 4900 RPM`, `pwm1_enable = 2` (Auto) or `1` (Manual `0..255`)
- **CPU SMU (`MP1` / `PSMU` `76.3.0`, `PM Table 0x004c0009`):**
  - Factory limits: `STAPM = 28 W` (SMU ceiling `30 W`), `PPT Slow / APU Slow = 41 W` (SMU ceiling `43 W`), `PPT Fast = 51 W` (SMU ceiling `53 W`), `TDC VDD = 54 A`, `TDC SoC = 16 A`, `EDC VDD = 105 A`, `Tctl = 100 °C`.
  - Runtime SMU commands for power/current/thermal limits (`0x14..0x1c`, `0x23`), time constants (`stapm_time 0x18`, `slow_time 0x17`), and perf bias (`0x11/0x12`) are unlocked (`rsp = 0x01`); runtime Curve Optimizer (`0x4B/0x4C`, `PSMU 0x53/0x5D`) is locked in `SMU 76.3.0` (`rsp = 0xff`).
- **VBIOS `powerplayinfo` (`DataTable[32]`):** Rev `4.2` (52-byte Combo-PPT header, `table_size = 0x0c07` / 3079 bytes; base table managed by SMU `82.92.0`).
- **GPU Workload Profiles (`pp_power_profile_mode`):** Defaults to `0 BOOTUP_DEFAULT*` (`Gfx_IdleHystLimit=0`, `Gfx_BoosterFreq=800`); profiles `1 3D_FULL_SCREEN`, `4 VR`, `5 COMPUTE` (`Gfx_MinActiveFreq=1000`), and `6 CUSTOM` are switchable at runtime.
- **SMU `SMC Feature Mask` (`pp_features`):** `0x0001a3bdf1ffffff` (`OPTIMIZED_VMIN`, `GFX_PCC_DFLL`, `GFX_DCS`, `GFX_IMU`, `MEM_TEMP_READ` enabled; `GFX_EDC` and `SMARTSHIFT` disabled).

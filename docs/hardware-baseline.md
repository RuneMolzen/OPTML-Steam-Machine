# Hardware Baseline & Silicon Findings: Valve Steam Machine ("Fremont")

Captured on SteamOS Kernel `7.2.7-valve2-2-neptune-72` (`BIOS F7F0108`).

## 1. Platform & Hybrid CPU (`AMD Custom CPU 1772` / Phoenix2)
- **Topology:** `Family 25, Model 0x7C` — **6 Cores / 12 Threads** (`16 MB L3`):
  - **2× Zen 4 Classic (`prefcore=196`):** `CPU 0, 6` & `CPU 4, 10` — Base `3201 MHz`, Max Boost **`4863.5 MHz`**.
  - **4× Zen 4c Dense (`prefcore=144`):** `CPU 1–3, 5, 7–9, 11` — Base `3201 MHz`, Max Boost **`3573.2 MHz`**.
- **CPU SMU (`76.3.0`, `PM Table 0x004c0009`):** Stock `28 / 41 / 51 W` (`STAPM / Slow / Fast`), live-unlockable up to **`30 / 43 / 53 W`** (`TDC 54 A`, `EDC 105 A`, `Tctl 100 °C`). Runtime CO (`0x4B/0x4C`) returns `0xff` (locked).
- **System Memory Bottleneck:** Ships with **`1× 16 GiB DDR5-5600` SO-DIMM** (`SK Hynix HMCG78AGBSA095N`) in `P0 CHANNEL A`; **`P0 CHANNEL B` is empty** (`44.8 GB/s` single-channel → `89.6 GB/s` with 2nd SO-DIMM).
- **Storage & Cooling:** Kingston `OM3SGP4` PCIe 4.0 NVMe SSD; unified fan (`500..1800 RPM`) via `steamdeck_hwmon` + `jupiter-fan-control.service`.
- **Platform Security:** **AMD PSB = 0 (Not Fused)** (`SMN 0x03810998 = 0x50001001`, Bit 24 `0`) and `SecureBoot = 0`. Runtime `AmdSetupPHX` NVRAM writes are blocked by `AmdVariableProtection = 0x01`, but external 1.8V SPI BIOS modding remains viable because `PSB = 0`.

## 2. Discrete GPU (`1002:7481` Semi-Custom Navi 33 · `GC 11.0.2`)
- **Config:** PCIe 4.0 x8 (`1E44:1717`), VBIOS `113-D7461000-101` (ACPI `VFCT`), `SMU 82.92.0` (`13.0.7`), **28 active CUs** (out of 32), **all 64 ROPs active** (`backend_enable_mask = 0xff`), **8 GB Samsung GDDR6** (`K4ZAF325BC`, 128-bit, full 8 GB ReBAR).
- **OverDrive (`pp_od_clk_voltage`):** Masked at stock (`ppfeaturemask=0xfff7bfff`), unlocked via `0xfff7ffff`: `SCLK 255..2550 MHz` (OD default `2450`), `MCLK 97..1200 MHz` (stock `1125` = 18 Gbps, `1200` = 19.2 Gbps), `VDDGFX_OFFSET -100..0 mV`, `TGP 55..110 W`.

## 3. GPU CU Unlock Proof (`umr` Silicon Register Dump)
Waking `GC` from GFXOFF (`uint32(0)` → `/sys/kernel/debug/dri/0/amdgpu_gfxoff`) proved the 4 disabled CUs cannot be unlocked by software or VBIOS:
- **`GC_USER_SHADER_ARRAY_CONFIG` (VBIOS/driver soft-mask):** `0xfff00000` on all 4 Shader Arrays (0 CUs soft-masked).
- **`CC_GC_SHADER_ARRAY_CONFIG` (OTP eFuse hardware strap):** `0xfff00001` on `SE0/SH0` & `SE1/SH0` (8 CUs each), and **`0xfff80001` (`WRITE_DIS=1`)** on `SE0/SH1` & `SE1/SH1` (`WGP 3` physically fused off on-die).

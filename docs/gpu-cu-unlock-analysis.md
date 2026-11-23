# GPU Compute Unit (CU) Unlock Analysis (Navi 33 / `1002:7481`)

## 1. Objective & Verdict

- **Hypothesis:** The semi-custom Navi 33 GPU (`1002:7481`) ships with **28 active CUs**, whereas full Navi 33 silicon (`GC 11.0.2`) physically contains **32 CUs (16 WGPs)**. The primary question was whether the disabled 4 CUs (2 WGPs) are merely soft-masked via VBIOS/driver and therefore unlockable.
- **Verdict:** **No — unlocking the 4 disabled CUs via software, kernel driver, VBIOS modding, or external programmers is impossible.**
  Live silicon register reads prove that the 2 disabled Workgroup Processors (`WGP 3` in `SE0/SA1` and `WGP 3` in `SE1/SA1`) are **not** soft-masked, but **physically fused off via on-die OTP eFuses (`CC_GC_SHADER_ARRAY_CONFIG = 0xfff80001`)** with hardware write-lock asserted (`WRITE_DIS = 1`).

---

## 2. RDNA3 (`GC 11.0.2`) Shader Harvesting Architecture

On RDNA3, pairs of Compute Units form a **Workgroup Processor (WGP)** (`4 WGPs = 8 CUs` per Shader Array). Hardware determines inactive WGPs per Shader Array from the bitwise OR of two registers (bits `[31:16] = INACTIVE_WGPS`):

1. **`GC_USER_SHADER_ARRAY_CONFIG`** (`GC` segment 1 `0xA000 + 0x5b90 = 0xFB90`, byte offset `0x3EE40`):
   - Software / VBIOS / RLC soft-mask. Historic VBIOS CU unlocks (such as Polaris/Vega) only worked when CUs were disabled exclusively in this register.
2. **`CC_GC_SHADER_ARRAY_CONFIG`** (`GC` segment 0 `0x1260 + 0x100f = 0x226F`, byte offset `0x89BC`):
   - Hardware harvesting strap populated directly from the on-die fusebox (`FUSE 13.0.7`) during cold reset.
   - Bit `0` (`WRITE_DIS`) hardware-locks the register against MMIO writes once boot initialization completes.

---

## 3. Platform Measurement Pitfalls on "Fremont"

Direct register inspection with `umr` on the Steam Machine requires handling two platform specifics:

1. **SMU/IMU GFXOFF powers down `VDDGFX` at idle (`18 mV`):**
   - While GFXOFF is engaged (`0 MHz SCLK`), all MMIO reads in the `GC` power domain (even `regGB_ADDR_CONFIG` and `regGRBM_STATUS`) return `0x00000000` — even if `power_dpm_force_performance_level = high` is set.
   - `umr --gfxoff` fails because PCI ID `0x7481` is absent from upstream `pci.did` and `amdgpu_gfxoff_status` returns `-EINVAL` on `SMU 13.0.7`.
   - **Solution:** Write binary `uint32(0)` to `/sys/kernel/debug/dri/0/amdgpu_gfxoff` (`PPSMC_MSG_DisallowGfxOff` wakes `VDDGFX` to ~`553 mV` / `575 MHz SCLK`, confirming `regGB_ADDR_CONFIG == 0x00000343`), read the registers, and immediately write `uint32(1)` back.
2. **Compressed `umr` database on SteamOS:**
   - `/usr/share/umr/database/database.tar.zst` must be extracted to a temporary directory and passed via `umr -dbp /tmp/umr_db` so `umr` resolves IP discovery (`amd7481.gfx1102`) and register bitfields.

---

## 4. Live Silicon Register Dump (All 4 Shader Arrays)

| Bank (`SE` / `SA`) | Kernel `cu_bitmap` | `GC_USER_SHADER_ARRAY_CONFIG` | `CC_GC_SHADER_ARRAY_CONFIG` | `CC_RB_BACKEND_DISABLE` | Active Units |
|---|---|---|---|---|---|
| **`SE=0, SH=0`** | `0x000000ff` | `0xfff00000` (`INACTIVE=0xfff0`) | `0xfff00001` (`INACTIVE=0xfff0`, `WRITE_DIS=1`) | `0x00000001` | 4/4 WGPs (8 CUs), all RBs |
| **`SE=0, SH=1`** | `0x0000003f` | `0xfff00000` (`INACTIVE=0xfff0`) | **`0xfff80001`** (`INACTIVE=0xfff8`, `WRITE_DIS=1`) | `0x00000001` | **3/4 WGPs (6 CUs) – WGP 3 fused off** |
| **`SE=1, SH=0`** | `0x000000ff` | `0xfff00000` (`INACTIVE=0xfff0`) | `0xfff00001` (`INACTIVE=0xfff0`, `WRITE_DIS=1`) | `0x00000001` | 4/4 WGPs (8 CUs), all RBs |
| **`SE=1, SH=1`** | `0x0000003f` | `0xfff00000` (`INACTIVE=0xfff0`) | **`0xfff80001`** (`INACTIVE=0xfff8`, `WRITE_DIS=1`) | `0x00000001` | **3/4 WGPs (6 CUs) – WGP 3 fused off** |

### Bitmask Decoding
- **`0xfff0` (`1111_1111_1111_0000b`):** Masks out non-existent WGP indices `4..15`; all 4 physical WGPs (`0..3`) are enabled.
- **`0xfff8` (`1111_1111_1111_1000b`):** Bit 3 (`WGP 3` = CUs 6 & 7) is additionally blown inactive.

---

## 5. Why Software / Firmware Bypass Is Impossible

1. **Zero Soft-Masking Present:** `GC_USER_SHADER_ARRAY_CONFIG` is already `0xfff00000` on every Shader Array (allowing all 32 CUs), and `ip_discovery/die/0/GC/0/harvest` is `0x0`. Neither VBIOS nor `amdgpu` disables any CUs.
2. **Physical Wafer Binning (OTP eFuses):** The GPU is a factory-harvested Navi 33 salvage die (matching RX 7600M / RX 7600S silicon binning) where `WGP 3` in `SE0/SA1` and `SE1/SA1` was permanently severed during ATE wafer testing.
3. **Hardware Write-Lock & PSP Root-of-Trust:** `WRITE_DIS = 1` blocks MMIO writes to `CC_GC_SHADER_ARRAY_CONFIG`, PSP `13.0.7` enforces cryptographic firmware signatures, and the VBIOS resides inside motherboard UEFI (`VFCT`).

---

## 6. Can Hardware Modding Tools Unlock Blown eFuses?

Short answer: **For already-blown harvesting eFuses (such as the 4 GPU CUs), practically no — even with specialized hardware equipment.** However, it is essential to distinguish between *already-blown* harvesting eFuses and *unblown* security eFuses:

### A. Physical Nature of TSMC N6/N4 eFuses
- An eFuse in 6nm/4nm CMOS is **not an erasable floating-gate memory cell** (unlike SPI NOR flash or EEPROM). It is a **physically ruptured silicide/metal micro-link (~100 nm feature size)** buried beneath >10 metal layers inside the flip-chip die.
- During wafer sort, ATE applies a programming current pulse that permanently electromigrates the conductive link open (`0 → 1`). No electrical erase mechanism exists.

### B. Evaluation of Hardware Attack Vectors on CU eFuses
1. **External Programmers / Bus Interposers (CH341A/Dediprog SPI flashers, ElmorLabs EVC2 I2C/PMBus):**
   - **Ineffective for CUs.** Fusebox readout (`FUSE 13.0.7`) and distribution into `CC_GC_SHADER_ARRAY_CONFIG` happen **strictly on-die** during cold reset and never traverse any external package pin or SPI/I2C bus.
2. **Hardware Fault Injection (Voltage / EM Glitching during Cold Reset):**
   - *Theory:* Injecting a nanosecond voltage glitch into `VDDP`/`VDDCR_SOC` during sense-amplifier latching to force a `0` read.
   - *Why impractical:* `FUSE 13.0.x` + `PSP 13.0.7` validate fuse row parity/CRC (aborting PSP boot on corruption), any successful glitch would be **non-persistent** (requiring re-glitching on every cold boot), and harvested salvage dies typically contain real SRAM/ALU defects in at least one disabled WGP that immediately cause GPU hangs or artifacts.
3. **Semiconductor Failure-Analysis Lab (Focused Ion Beam / FIB Circuit Edit):**
   - Requires flip-chip backside thinning in a vacuum chamber, proprietary GDSII layout coordinates among 13.3 billion transistors, and defect-free WGPs — economically and practically unviable.

### C. Crucial Contrast: Unblown Security eFuse (`AMD PSB = 0`) on the CPU!
While *blown* harvesting eFuses are irreversible, probing the Phoenix2 CPU PSP registers revealed that Valve **did NOT blow AMD Platform Secure Boot (PSB)** (`SMN 0x03810998 = 0x50001001`, Bit 24 `PLATFORM_SECURE_BOOT_EN = 0`). Consequently, the SoC still accepts modified motherboard UEFI images flashed via an external **1.8V SPI programmer** (e.g., to unlock hidden AGESA CBS / DDR5 timing / PBO / Curve Optimizer menus despite `AmdVariableProtection = 1`).

---

## 7. Read-Only Verification Command

```bash
sudo -n python3 -c '
import os, shutil, struct, subprocess, tempfile, time

db = tempfile.mkdtemp(prefix="umr_db_")
fd = os.open("/sys/kernel/debug/dri/0/amdgpu_gfxoff", os.O_WRONLY)
try:
    subprocess.run(f"zstd -dc /usr/share/umr/database/database.tar.zst | tar -xf - -C {db}", shell=True, check=True)
    os.write(fd, struct.pack("<I", 0))
    time.sleep(0.1)
    for se in (0, 1):
        for sh in (0, 1):
            print(f"=== SE={se} SH={sh} ===")
            for reg in ("regCC_GC_SHADER_ARRAY_CONFIG", "regGC_USER_SHADER_ARRAY_CONFIG"):
                out = subprocess.check_output(
                    ["umr", "-dbp", db, "-O", "bits", "-b", str(se), str(sh), "0", "-r", f"amd7481.gfx1102.{reg}"],
                    stderr=subprocess.DEVNULL, text=True
                )
                print(out.strip())
finally:
    os.write(fd, struct.pack("<I", 1))
    os.close(fd)
    shutil.rmtree(db, ignore_errors=True)
'
```

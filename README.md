# OPTML Steam Machine ("Fremont")

Minimalist, fail-safe **Decky Loader** Quick Access Menu (QAM) performance, latency & Proton tuning plugin for the **Valve Steam Machine ("Fremont")** on SteamOS.

- **Pure QAM UI (Zero CLI Bloat, Zero Background Polling):** Single Python backend (`decky-optml/main.py`) + prebuilt React QAM frontend (`decky-optml/dist/index.js`). Opens in `<5 ms` with on-demand hardware telemetry snapshots only.
- **Hardware Findings:** 4 disabled Navi 33 GPU CUs (`28/32`) are permanently OTP eFused (`CC_GC_SHADER_ARRAY_CONFIG = 0xfff80001`). Real software headroom comes from **GPU OverDrive** (`VDDGFX` undervolt, `SCLK` up to `2550 MHz`, Samsung GDDR6 `MCLK` up to `1200 MHz`, `6 CUSTOM` GFX+FCLK profile), **Phoenix2 Hybrid CPU** (`2× Zen 4 @ 4.86 GHz` + `4× Zen 4c @ 3.57 GHz`, `30/43/53 W` SMU limits, `scx_lavd` 2 ms slice, cgroup v2 Zen 4c isolation, `mitigations=off`), **PCIe 4096 B MRRS & NVMe 0 µs APST**, and **8 GB DX12 VRAM / RADV / GE-Proton / Live Gamescope** tuning. *(Hardware tip: `P0 CHANNEL B` SO-DIMM slot is empty from factory — adding a second 16 GiB DDR5-5600 stick doubles CPU RAM bandwidth.)*

---

## Install / Uninstall

Run in SteamOS Desktop Mode terminal (or over SSH):

```bash
# 1-Line Install (auto-matches Decky v3/v4 to SteamUI + prebuilt OPTML plugin + auto-updater)
curl -fsSL https://raw.githubusercontent.com/RuneMolzen/OPTML-Steam-Machine/main/scripts/install.sh | bash

# Optional: clean 100% Uninstall (restores stock settings, cgroups, Proton hooks & A/B EFI GRUB)
curl -fsSL https://raw.githubusercontent.com/RuneMolzen/OPTML-Steam-Machine/main/scripts/install.sh | bash -s -- --uninstall
```

*(First-time install: **reboot once** so `amdgpu.ppfeaturemask=0xfff7ffff` unlocks GPU OverDrive.)*

---

## Usage (In-Game Overlay)

Press **`Guide / Steam + A`** (or **`...`** / **`Ctrl + Shift + Tab`**) → **Plug Icon** → **OPTML Tuning**:

1. **`Hardware` Tab:** Custom Presets, Persist/Temp toggle, GPU OverDrive (UV, SCLK, VRAM, TGP, `6 CUSTOM` GFX+FCLK profile, DPM), Hybrid CPU (`scx_lavd` + 2 ms slice, cgroup v2 Zen 4c isolation & IRQ pinning, C3 disable, `dynamic` EPP, `30/43/53 W` SMU limits, per-tier clocks, Tctl, TDC/EDC), Memory/THP/MGLRU Anti-Stutter, **NVMe Zero-Stutter I/O (0 µs APST)**, **PCIe 4096 B DMA Reads**, **TCP BBR + FQ**, 0.0W Overlay CPU fix, and Bootloader flags (`OverDrive`, `mitigations=off`, `SRSO`).
2. **`Proton` Tab:** 1-click SHA-512-verified **GE-Proton** installer, per-game / Global-Default upscaling (**Live** Force Render Res via `GAMESCOPE_XWAYLAND_MODE_CONTROL`, **Live** Gamescope `FSR 1 / SGSR / NIS` & sharpness via X11 compositor atoms, `vkBasalt` CAS, **FSR 4 INT8**, FSR 3.1/XeSS DLL upgrade, OptiScaler NVAPI), **8 GB VRAM Spill Guard**, RADV `nircache` / `transfer_queue`, Anti-Lag 2, Kernel 7.2 `ntsync`, Wine Wayland (Desktop Mode), and DXVK frame pacing.
3. **`Status` Tab:** Gamepad-scrollable real-time read-only verification (`✓ ACTIVE` / `◷ ARMED` / `— N/A` / `💡 TIP` / `⚠ NOT ACTIVE`) with real Render → Output resolution, Gamescope `FSR_FEEDBACK`, on-demand Silicon Snapshot (`SCLK`, `MCLK`, `mV`, `W`, `Edge/Hotspot/VRAM/CPU °C`), and contextual Optimization Tips.

---

## Fail-Safe & SteamOS Update Resilience

- **45s Boot-Crash-Guard:** Two failed boots within 45s automatically roll back `/etc/optml/config.json` to factory stock (saving `config.failed.json`). Creating `/home/deck/OPTML_SAFE_MODE` or `/efi/OPTML_SAFE_MODE` also forces stock on next boot.
- **Self-Healing Across SteamOS A/B & Steam Client Updates:** `optml-mark-stable.timer` (once 45s post-boot) verifies Decky Loader matches SteamUI's JS format (legacy Webpack `v3.x` vs. Vite/ESModule `v4+`), re-pins `steamwebhelper` to Zen 4c, and restores enabled GRUB boot flags if a SteamOS A/B OS update switched slots.
- **Sleep-Safe Auto-Update:** `optml-autoupdate.timer` checks GitHub `main` via ETag (`304 Not Modified`, zero rate-limit burn) 60s after boot and every 3h while awake (`WakeSystem=false`, `Persistent=false`, `Nice=19`, `IOSchedulingClass=idle`).
- **SteamOS Factory-Reset EFI Guard:** SteamOS's built-in Factory Reset wipes `/home`, `/var`, and `/etc` without wiping `/efi`. `optml-factory-reset-guard.service` detects pending factory resets on `/dev/disk/by-partsets/shared/esp` at shutdown and scrubs all OPTML kernel flags from both **Slot A and Slot B `/efi` partitions** automatically.

---

## Docs & Development

- [`docs/options-reference.md`](./docs/options-reference.md) — Every option's mechanism & impact
- [`docs/tuning-architecture.md`](./docs/tuning-architecture.md) — Architecture, schema & SMU/Bootloader reference
- [`docs/hardware-baseline.md`](./docs/hardware-baseline.md) — Fremont hardware, eFuse proof & register baseline

Rebuild frontend after editing `decky-optml/src/index.tsx`:
```bash
cd decky-optml && npm run build
```

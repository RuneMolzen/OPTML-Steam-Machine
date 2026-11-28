# Options Reference (OPTML Tuning)

Concise reference for every control in the **OPTML Tuning** Decky QAM plugin.

---

## 1. Presets & Mode (`Hardware` Tab)
- **Custom Presets (`/etc/optml/presets.json`):** Save, load, overwrite, rename, or delete configurations (auto-named `Preset 1..N` if left blank). Preserved across stock resets.
- **Persist Across Reboots:** `ON` saves to `/etc/optml/config.json` (protected by the 45s Boot-Crash-Guard). `OFF` applies in RAM only until reboot (zero SSD writes — use when testing aggressive undervolts).
- **Instant Apply:** `ON` applies changes 450 ms after slider input; `OFF` stages changes for manual **Apply**.

---

## 2. GPU OverDrive & Power (`Navi 33` `1002:7481` · `SMU 13.0.7`)
- **`gpu.vddgfx_offset_mv` (`-100 .. 0 mV`, Stock `0`):** Shifts the RDNA3 `VDDGFX` V/F curve downward. `-25` to `-40 mV` yields higher boost inside 110 W or ~15% lower GPU watts at capped FPS.
- **`gpu.sclk_max_mhz` (`500 .. 2550 MHz`, Default `2450`):** Peak shader clock ceiling (`2500–2550` OC; `2000–2150` high-efficiency sweet-spot).
- **`gpu.mclk_max_mhz` (`456 .. 1200 MHz`, Stock `1125`):** Samsung GDDR6 clock (`1125` = 18 Gbps / 288 GB/s; `1200` = 19.2 Gbps / 307.2 GB/s, +6.7% bandwidth at near-zero extra watts).
- **`gpu.power_cap_w` (`55 .. 110 W`, Stock `110`):** Total GPU package power (`80–90 W` + UV cuts 20–30 W heat for ~97% FPS).
- **`gpu.power_profile` (`default`, `3d_fullscreen`, `vr`, `compute`, `window_3d`, `power_saving`, `video`):** `SMU` clock/FCLK hysteresis (`3d_fullscreen` keeps clocks awake across frame boundaries).
- **`gpu.sclk_min_mhz` (`255 .. 2550 MHz`, Stock `255`):** Min active 3D clock (does not block `0 MHz` idle GFXOFF).
- **`gpu.dpm_level` (`auto`, `high`, `low`, Stock `auto`):** Dynamic scaling (`auto`) vs. locked max (`high`) / min (`low`) states.

---

## 3. CPU & Hybrid Core Tuning (`Phoenix2`: `2× Zen 4 @ 4.86 GHz` + `4× Zen 4c @ 3.57 GHz`)
- **`cpu.scx_scheduler` (`off`, `autopilot`, `performance`, `balanced`, `powersave`):** SteamOS `scx_lavd` BPF scheduler (`performance` prioritizes 4.86 GHz Zen 4 for game threads; `powersave` compacts threads onto Zen 4c).
- **`cpu.hybrid_pin_background` (`bool`, Stock `false`):** Confines `steamwebhelper`, `PluginLoader`, PipeWire, and OS daemons to 4× Zen 4c (`CPU 1–3,5,7–9,11`) so 2× Zen 4 (`CPU 0,4,6,10`) stay dedicated to games.
- **`cpu.irq_pin_zen4c` (`bool`, Stock `false`):** Routes `xhci_hcd`, network, `amdgpu`, and `nvme0q0` hardware IRQs to Zen 4c to prevent mid-frame Zen 4 preemption.
- **`cpu.epp` (`performance`, `balance_performance`, `dynamic`, `balance_power`, `power`):** `amd_pstate` Energy Performance Preference (`dynamic` enables hardware `dynamic_epp`).
- **`cpu.stapm_limit_w` (`10..30 W`, Stock `28`), `cpu.slow_limit_w` (`10..43 W`, Stock `41`), `cpu.fast_limit_w` (`15..53 W`, Stock `51`):** Sustained, medium, and burst CPU package power limits via `MP1` SMU.
- **`cpu.stapm_time_s` (`auto`=275s or `10..3600 s`) & `cpu.slow_time_s` (`auto`=5s or `1..300 s`):** SMU boost duration windows (`600–1800 s` sustains 43 W Slow PPT across long sessions).
- **`cpu.boost` (`bool`, Stock `true`):** Core Performance Boost (`false` caps at ultra-efficient `3.20 GHz` base).
- **`cpu.zen4_max_khz` & `cpu.zen4c_max_khz` (`421838 .. 4863535 kHz`):** Independent clock ceilings for Zen 4 (`4864 MHz`) and Zen 4c (`3573 MHz`).
- **`cpu.thm_limit_c` (`65..100 °C`, Stock `100`):** SMU `Tctl` thermal throttle target (`80–85 °C` caps heat/fan speed).
- **`cpu.tdc_limit_a` (`20..75 A`, Stock `54`) & `cpu.edc_limit_a` (`35..130 A`, Stock `105`):** Sustained and peak VRM current limits.
- **`cpu.smu_perf_mode` (`auto`, `max_performance`, `power_saving`):** Internal SMU boost setpoint bias.

---

## 4. Memory, SSD, PCIe & Latency
- **`sys.mem_latency_tune` (`bool`, Stock `false`):** Sets `compaction_proactiveness=0`, `page_lock_unfairness=1`, and `256/64 MiB` dirty writeback bounds to eliminate THP compaction and I/O stalls.
- **`ssd.wear_guard` (`bool`, Stock `false`):** Live-remounts `/home` & `/var` with `noatime` and enables weekly `fstrim.timer`.
- **`ssd.ram_logs` (`bool`, Stock `false`):** Moves `systemd-journald` (`32 MB` cap) and `gpu-trace` logs into `/run` RAM `tmpfs` *(never touches `jupiter-fan-control`)*.
- **`ssd.writeback_s` (`5..60 s`, Stock `5`):** Dirty page flush interval (`15–30 s` coalesces small SSD writes in RAM).
- **`sys.swappiness` (`0..200`, Stock `60`):** ZRAM swap eagerness (`15–20` keeps game assets uncompressed in DDR5 RAM longer).
- **`sys.thp` (`always`, `madvise`, `never`, Stock `always`):** 2 MB Transparent Huge Pages policy.
- **`sys.pcie_aspm` (`default`, `performance`, `powersave`, `powersupersave`):** PCIe Gen4 link power policy.
- **`sys.nmi_watchdog` (`1` Stock, `0` Disabled):** Disabling stops periodic PMU debug interrupts across all 12 threads.
- **`sys.trim_bg_services` (`bool`, Stock `false`):** Pauses `gpu-trace`, `steamos-devkit`, `steamos-log-submitter`, and `cups` (restored cleanly when switched `OFF`).
- **`sys.cpu_power_sensor_fix` (`bool`, Default `true`):** Sets `0444` on `/sys/class/powercap/intel-rapl:*/energy_uj` so SteamOS's Performance Overlay (`mangoapp`) shows real CPU wattage instead of `0.0W`.
- **`sys.split_lock_mitigate` (`0` Stock, `1` On):** Keep `0` to prevent kernel stalls on unaligned Proton instructions.

---

## 5. GE-Proton, Per-Game Upscaling & Vulkan (`Proton` Tab)
### Per-Game / Global-Default Upscaling (`/etc/optml/game_upscalers.json`)
Edits `_default` when no game is running, or overrides the active `SteamAppId` when a game is open:
- **`force_render_res` (`native`, `2560x1440`, `2560x1080`, `1920x1080`, `1600x900`, `1280x720`):** Sets Steam's per-app container resolution (`SetAppResolutionOverride`) so non-FSR games render sub-natively for Gamescope upscaling (restart game).
- **`gamescope_upscaler` (`default`, `fsr`, `sgsr`, `nis`, `nearest`) & `gamescope_sharpness` (`0..20`):** Live hardware spatial upscaler via `gamescopectl`.
- **`cas_sharpen` (`0..100%`):** Vulkan swapchain FidelityFX CAS via GE-Proton `vkBasalt` (`Home` toggles in-game).
- **`fsr4_rdna3` & `fsr4_hud` (`bool`):** Upgrades DX12 FSR 3.1 games to AI **FSR 4 (RDNA3 INT8 WMMA)** in GE-Proton (auto-bypasses Anti-Lag 2).
- **`upscaler_dll_upgrade` (`bool`):** Auto-upgrades bundled FSR 3.1 & XeSS DLLs in GE-Proton.
- **`dlss_nvapi` (`bool`):** Exposes NVAPI/DLSS inputs strictly for games with OptiScaler / FG mods.

### Global Vulkan & Sync (`/etc/optml/config.json`)
- **`proton.vkd3d_8gb_vram` (`bool`):** Sets `VKD3D_CONFIG=no_upload_hvv` to save `0.5–1.2 GB` VRAM on 8 GB ReBAR GPUs in DX12.
- **`proton.radv_nircache` & `proton.radv_transfer_queue` (`bool`):** Enables Mesa 26 `RADV_PERFTEST` NIR caching and async SDMA DMA queues.
- **`proton.shader_cache_gb` (`default`, `4g`, `10g`, `20g`):** Sets `MESA_SHADER_CACHE_MAX_SIZE`.
- **`proton.mesa_anti_lag` (`auto`, `force_on`, `force_off`):** `force_on` enables `VK_LAYER_MESA_anti_lag` + `DXVK_LATENCY_SLEEP=1` + `VKD3D_SWAPCHAIN_LATENCY_FRAMES=1`.
- **`proton.ntsync` (`bool`):** Enables Linux 7.2 `/dev/ntsync` (`PROTON_USE_NTSYNC=1`).
- **`proton.wayland` & `proton.wayland_hdr` (`bool`):** Enables native Wine Wayland (`PROTON_ENABLE_WAYLAND=1`) and optional `PROTON_ENABLE_HDR=1` in GE-Proton.
- **`proton.dxvk_frame_pace` (`off`, `low_latency`, `30`, `40`, `60`, `120`):** Driver-level latency sleep & FPS cap.

---

## 6. Bootloader (`[Reboot Req.]`) & Excluded Unsafe Controls
- **`GPU OverDrive Unlock` (`amdgpu.ppfeaturemask=0xfff7ffff`):** Exposes `pp_od_clk_voltage` without altering stock clocks until sliders are moved.
- **`Zen 4 SRSO Bypass` (`spec_rstack_overflow=off`):** Bypasses Zen 4 `Safe RET` return-thunk overhead (+2–6% CPU syscall/draw-call speed).
- **Intentionally Excluded (Safety):**
  1. **`amdgpu.dcfeaturemask=0x402` (HDMI 2.1 FRL):** Disabled & auto-scrubbed — Linux 7.2's inverted `200 ms` (`5 Hz`) `hdmi_frl_status_polling_work` causes periodic **5 FPS** display-lock stalls and disables HDMI VRR (use `DP-1` DisplayPort for >60 Hz + VRR).
  2. **Manual EC Fan Override (`steamdeck_hwmon/fan1_target`):** Omitted so `jupiter-fan-control.service` retains uninterrupted ownership of Fremont's Embedded Controller thermal loop across AC standby/reboots.

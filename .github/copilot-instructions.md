# Agent Instructions (OPTML Steam Machine)

- **Minimalist Codebase:** OPTML is a pure Decky QAM plugin (`decky-optml/main.py` + `decky-optml/src/index.tsx` → `dist/index.js` + `scripts/install.sh`). There is **no** separate CLI tool — keep all code compact, dependency-free, and free of dead code or background telemetry polling.
- **Context First & Token Efficiency:** Read `docs/` (`options-reference.md`, `tuning-architecture.md`, `hardware-baseline.md`) first before probing hardware. Keep searches, commands, and edits minimal.
- **Fail-Safe Hardware Rules:** Never re-enable `amdgpu.dcfeaturemask=0x402` (causes Linux 7.2 `5 FPS` FRL polling stalls & breaks VRR) or manual `steamdeck_hwmon/fan1_target` overrides. Every persistent setting must remain reversible via `Reset All`, the 45s Boot-Crash-Guard, and `optml-factory-reset-guard.service` (which scrubs A/B `/efi` GRUB configs before SteamOS Factory Resets). Update `docs/options-reference.md` and `docs/tuning-architecture.md` whenever options change, and rebuild `decky-optml/dist/index.js` (`npm run build`) when `src/index.tsx` changes.
- **Secrets:** Never commit credentials or local IPs (keep strictly in `.env.local`).

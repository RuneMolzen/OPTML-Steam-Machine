#!/usr/bin/env bash
# Universal Installer for OPTML Steam Machine ("Fremont")
# Installs:
#   1. Persistent & fail-safe OPTML backend/CLI (/etc/optml/optml.py + systemd services)
#   2. Kernel GPU OverDrive unlock (amdgpu.ppfeaturemask=0xfff7ffff in GRUB, with stock backup)
#   3. Decky Loader (if not already installed) + OPTML Tuning Quick Access Menu (QAM) plugin
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "${SCRIPT_DIR}/optml.py" ] && [ -d "${SCRIPT_DIR}/../decky-optml" ]; then
  SRC_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
elif [ -d "/tmp/optml-stage" ]; then
  SRC_ROOT="/tmp/optml-stage"
else
  echo "Error: Could not find OPTML source files." >&2
  exit 1
fi

SUDO="sudo"
if [ "$(id -u)" -eq 0 ]; then
  SUDO=""
elif sudo -n true 2>/dev/null; then
  SUDO="sudo -n"
fi

DECK_USER="${SUDO_USER:-deck}"
if ! id "${DECK_USER}" >/dev/null 2>&1; then
  DECK_USER="deck"
fi
DECK_HOME="$(getent passwd "${DECK_USER}" | cut -d: -f6)"

echo "[1/4] Installing OPTML core CLI and systemd persistence + 45s Boot-Crash-Guard..."
$SUDO mkdir -p /etc/optml/bin /etc/optml/state "${DECK_HOME}/.local/bin"
$SUDO install -m 0755 "${SRC_ROOT}/scripts/optml.py" /etc/optml/optml.py

$SUDO ln -sf /etc/optml/optml.py /etc/optml/bin/optml
$SUDO ln -sf /etc/optml/optml.py /usr/local/bin/optml 2>/dev/null || true
$SUDO ln -sf /etc/optml/optml.py "${DECK_HOME}/.local/bin/optml"
$SUDO chown -R "${DECK_USER}:${DECK_USER}" "${DECK_HOME}/.local"

$SUDO tee /etc/profile.d/optml.sh >/dev/null <<EOF
case ":\$PATH:" in
  *:/etc/optml/bin:*) ;;
  *) export PATH="/etc/optml/bin:${DECK_HOME}/.local/bin:\$PATH" ;;
esac
EOF
$SUDO chmod 0644 /etc/profile.d/optml.sh

if ! grep -q '/etc/optml/bin' /etc/environment 2>/dev/null; then
  echo "PATH=\"/etc/optml/bin:${DECK_HOME}/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/bin\"" | $SUDO tee -a /etc/environment >/dev/null
fi
if ! grep -q '/etc/optml/bin' "${DECK_HOME}/.bashrc" 2>/dev/null; then
  echo "export PATH=\"/etc/optml/bin:${DECK_HOME}/.local/bin:\$PATH\"" | $SUDO tee -a "${DECK_HOME}/.bashrc" >/dev/null
  $SUDO chown "${DECK_USER}:${DECK_USER}" "${DECK_HOME}/.bashrc"
fi

$SUDO tee /etc/systemd/system/optml-apply.service >/dev/null <<'EOF'
[Unit]
Description=OPTML Persistent Performance & Tuning Apply (with Boot-Crash Safe-Guard)
After=local-fs.target systemd-modules-load.service multi-user.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /etc/optml/optml.py apply --boot
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

$SUDO tee /etc/systemd/system/optml-mark-stable.service >/dev/null <<'EOF'
[Unit]
Description=OPTML Mark Boot Stable (clear Boot-Crash counter after 45s uptime)

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /etc/optml/optml.py mark-stable
EOF

$SUDO tee /etc/systemd/system/optml-mark-stable.timer >/dev/null <<'EOF'
[Unit]
Description=OPTML Boot Stability Watchdog Timer (45s)

[Timer]
OnBootSec=45s
Unit=optml-mark-stable.service

[Install]
WantedBy=timers.target
EOF

$SUDO tee /etc/systemd/system/optml-resume.service >/dev/null <<'EOF'
[Unit]
Description=OPTML Re-Apply Performance Settings After Suspend/Resume
After=suspend.target hibernate.target hybrid-sleep.target suspend-then-hibernate.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /etc/optml/optml.py apply

[Install]
WantedBy=suspend.target hibernate.target hybrid-sleep.target suspend-then-hibernate.target
EOF

if [ ! -f /etc/optml/config.json ]; then
  $SUDO /usr/bin/python3 /etc/optml/optml.py reset >/dev/null
fi

$SUDO systemctl daemon-reload
$SUDO systemctl enable optml-apply.service optml-mark-stable.timer optml-resume.service
$SUDO systemctl start optml-apply.service optml-mark-stable.timer

echo "[2/4] Ensuring GPU OverDrive kernel unlock (amdgpu.ppfeaturemask=0xfff7ffff)..."
[ ! -f /etc/default/grub.optml-stock ] && [ -f /etc/default/grub ] && $SUDO cp -a /etc/default/grub /etc/default/grub.optml-stock
[ ! -f /efi/EFI/steamos/grub.cfg.optml-stock ] && [ -f /efi/EFI/steamos/grub.cfg ] && $SUDO cp -a /efi/EFI/steamos/grub.cfg /efi/EFI/steamos/grub.cfg.optml-stock
$SUDO /usr/bin/python3 /etc/optml/optml.py overdrive-boot enable

echo "[3/4] Checking Decky Loader (SteamOS Quick Access Menu integration)..."
$SUDO -u "${DECK_USER}" touch "${DECK_HOME}/.steam/steam/.cef-enable-remote-debugging" 2>/dev/null || true
if [ ! -x "${DECK_HOME}/homebrew/services/PluginLoader" ]; then
  echo "  -> Decky Loader not found; installing official release..."
  TMP_DECKY="$(mktemp /tmp/install_decky_XXXXXX.sh)"
  curl -fsSL https://github.com/SteamDeckHomebrew/decky-installer/raw/main/cli/install_release.sh -o "${TMP_DECKY}"
  chmod +x "${TMP_DECKY}"
  sudo -u "${DECK_USER}" $SUDO "${TMP_DECKY}"
  rm -f "${TMP_DECKY}"
fi

echo "[4/4] Installing OPTML Tuning QAM Plugin into ${DECK_HOME}/homebrew/plugins/OPTML..."
PLUGIN_DEST="${DECK_HOME}/homebrew/plugins/OPTML"
$SUDO rm -rf "${PLUGIN_DEST}"
$SUDO mkdir -p "${PLUGIN_DEST}/dist"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/plugin.json" "${PLUGIN_DEST}/plugin.json"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/package.json" "${PLUGIN_DEST}/package.json"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/main.py" "${PLUGIN_DEST}/main.py"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/dist/index.js" "${PLUGIN_DEST}/dist/index.js"
$SUDO chown -R root:root "${PLUGIN_DEST}"
$SUDO chmod 0755 "${PLUGIN_DEST}" "${PLUGIN_DEST}/dist"

$SUDO systemctl restart plugin_loader.service
echo "OPTML installation complete! Open the SteamOS Quick Access Menu (Ctrl+Shift+Tab or Guide + A -> Plug Icon -> OPTML Tuning)."

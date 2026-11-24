#!/usr/bin/env bash
# Universal Standalone & One-Liner Installer for OPTML Steam Machine ("Fremont")
# Works in all 3 modes:
#   1. Local clone / USB drive:   ./scripts/install.sh
#   2. Remote SSH deploy:         ./scripts/install-remote.sh [user@host]
#   3. Zero-clone 1-liner on a brand-new Steam Machine:
#        curl -fsSL https://raw.githubusercontent.com/RuneMolzen/OPTML-Steam-Machine/main/scripts/install.sh | bash
#
# Optional flags:
#   --with-ge-proton    Automatically download & SHA-512-verify latest GE-Proton during setup
#   --no-hdmi-frl       Skip enabling HDMI 2.1 FRL 48 Gbps (>60Hz up to 360Hz) in GRUB
set -euo pipefail

WITH_GE_PROTON=0
ENABLE_HDMI_FRL=1
for arg in "$@"; do
  case "$arg" in
    --with-ge-proton) WITH_GE_PROTON=1 ;;
    --no-hdmi-frl) ENABLE_HDMI_FRL=0 ;;
  esac
done

CLEANUP_DIR=""
trap '[ -n "${CLEANUP_DIR}" ] && rm -rf "${CLEANUP_DIR}"' EXIT

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

if [ -n "${SCRIPT_DIR}" ] && [ -f "${SCRIPT_DIR}/optml.py" ] && [ -d "${SCRIPT_DIR}/../decky-optml" ]; then
  SRC_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
elif [ -d "/tmp/optml-stage/scripts" ] && [ -d "/tmp/optml-stage/decky-optml" ]; then
  SRC_ROOT="/tmp/optml-stage"
else
  REPO_SLUG="${OPTML_REPO:-RuneMolzen/OPTML-Steam-Machine}"
  REPO_REF="${OPTML_REF:-main}"
  echo "[0/5] Downloading latest OPTML bundle from GitHub (${REPO_SLUG}@${REPO_REF})..."
  CLEANUP_DIR="$(mktemp -d /tmp/optml-fetch-XXXXXX)"
  curl -fsSL "https://codeload.github.com/${REPO_SLUG}/tar.gz/refs/heads/${REPO_REF}" | tar -xz -C "${CLEANUP_DIR}"
  SRC_ROOT="$(find "${CLEANUP_DIR}" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
  if [ -z "${SRC_ROOT}" ] || [ ! -f "${SRC_ROOT}/scripts/optml.py" ]; then
    echo "Error: Downloaded archive did not contain scripts/optml.py." >&2
    exit 1
  fi
fi

DECK_USER="${SUDO_USER:-deck}"
if [ "${DECK_USER}" = "root" ] || ! id "${DECK_USER}" >/dev/null 2>&1; then
  DECK_USER="deck"
fi
DECK_HOME="$(getent passwd "${DECK_USER}" | cut -d: -f6)"

if [ "$(id -u)" -eq 0 ]; then
  SUDO=""
elif sudo -n true 2>/dev/null; then
  SUDO="sudo -n"
else
  # On a brand-new factory Steam Machine, ensure 'deck' has a password set once, then cache sudo credentials
  if passwd -S "${DECK_USER}" 2>/dev/null | awk '{print $2}' | grep -Eq '^(NP|L)$'; then
    echo "=== First-Time Steam Machine Setup: Please set a Linux password for '${DECK_USER}' ==="
    passwd "${DECK_USER}" </dev/tty
  fi
  echo "Authenticating sudo once for installation..."
  sudo -v </dev/tty
  SUDO="sudo"
fi

echo "[1/5] Installing OPTML core CLI, scoped sudoers rule & 45s Boot-Crash-Guard..."
$SUDO mkdir -p /etc/optml/bin /etc/optml/state /etc/sudoers.d "${DECK_HOME}/.local/bin"
$SUDO install -m 0755 "${SRC_ROOT}/scripts/optml.py" /etc/optml/optml.py

# Grant passwordless root execution strictly for /etc/optml/optml.py so CLI & QAM work on any fresh Steam Machine
OPTML_SUDOERS="/etc/sudoers.d/optml"
echo "${DECK_USER} ALL=(root) NOPASSWD: /usr/bin/python3 /etc/optml/optml.py *, /etc/optml/optml.py *, /usr/bin/systemctl reboot" | $SUDO tee "${OPTML_SUDOERS}" >/dev/null
$SUDO chmod 0440 "${OPTML_SUDOERS}"
if command -v visudo >/dev/null 2>&1 && ! $SUDO visudo -cf "${OPTML_SUDOERS}" >/dev/null 2>&1; then
  $SUDO rm -f "${OPTML_SUDOERS}"
fi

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
else
  # Re-apply active config (also activates the 0.0W CPU power sensor RAPL fix immediately)
  $SUDO /usr/bin/python3 /etc/optml/optml.py apply >/dev/null
fi

$SUDO systemctl daemon-reload
$SUDO systemctl enable optml-apply.service optml-mark-stable.timer optml-resume.service
$SUDO systemctl start optml-apply.service optml-mark-stable.timer

echo "[2/5] Ensuring GPU OverDrive & HDMI 2.1 FRL (>60Hz) kernel unlocks in GRUB..."
[ ! -f /etc/default/grub.optml-stock ] && [ -f /etc/default/grub ] && $SUDO cp -a /etc/default/grub /etc/default/grub.optml-stock
[ ! -f /efi/EFI/steamos/grub.cfg.optml-stock ] && [ -f /efi/EFI/steamos/grub.cfg ] && $SUDO cp -a /efi/EFI/steamos/grub.cfg /efi/EFI/steamos/grub.cfg.optml-stock
$SUDO /usr/bin/python3 /etc/optml/optml.py overdrive-boot enable
if [ "${ENABLE_HDMI_FRL}" -eq 1 ]; then
  $SUDO /usr/bin/python3 /etc/optml/optml.py hdmi-frl-boot enable
fi

echo "[3/5] Checking Decky Loader (SteamOS Quick Access Menu integration)..."
mkdir -p "${DECK_HOME}/.steam/steam" 2>/dev/null || true
$SUDO chown "${DECK_USER}:${DECK_USER}" "${DECK_HOME}/.steam" "${DECK_HOME}/.steam/steam" 2>/dev/null || true
$SUDO -u "${DECK_USER}" touch "${DECK_HOME}/.steam/steam/.cef-enable-remote-debugging" 2>/dev/null || true
if [ ! -x "${DECK_HOME}/homebrew/services/PluginLoader" ]; then
  echo "  -> Decky Loader not found; installing official release non-interactively..."
  TMP_DECKY="$(mktemp /tmp/install_decky_XXXXXX.sh)"
  curl -fsSL https://github.com/SteamDeckHomebrew/decky-installer/raw/main/cli/install_release.sh -o "${TMP_DECKY}"
  chmod +x "${TMP_DECKY}"
  # Run official Decky CLI installer as the deck user with cached sudo
  if [ "$(id -u)" -eq 0 ]; then
    su - "${DECK_USER}" -c "USER=${DECK_USER} HOME=${DECK_HOME} ${TMP_DECKY}"
  else
    USER="${DECK_USER}" HOME="${DECK_HOME}" "${TMP_DECKY}"
  fi
  rm -f "${TMP_DECKY}"
fi

echo "[4/5] Installing OPTML Tuning QAM Plugin into ${DECK_HOME}/homebrew/plugins/OPTML..."
PLUGIN_DEST="${DECK_HOME}/homebrew/plugins/OPTML"
$SUDO rm -rf "${PLUGIN_DEST}"
$SUDO mkdir -p "${PLUGIN_DEST}/dist"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/plugin.json" "${PLUGIN_DEST}/plugin.json"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/package.json" "${PLUGIN_DEST}/package.json"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/main.py" "${PLUGIN_DEST}/main.py"
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/dist/index.js" "${PLUGIN_DEST}/dist/index.js"
$SUDO chown -R root:root "${PLUGIN_DEST}"
$SUDO chmod 0755 "${PLUGIN_DEST}" "${PLUGIN_DEST}/dist"

$SUDO systemctl enable --now plugin_loader.service 2>/dev/null || true
$SUDO systemctl restart plugin_loader.service

if [ "${WITH_GE_PROTON}" -eq 1 ]; then
  echo "[5/5] Installing / verifying latest GE-Proton..."
  $SUDO /usr/bin/python3 /etc/optml/optml.py ge-proton install
else
  echo "[5/5] Skipping optional GE-Proton download (install anytime in QAM -> Proton -> Step 1, or pass --with-ge-proton)."
fi

echo ""
echo "==================================================================="
echo " OPTML installation complete!"
echo " - Open QAM: Guide/Xbox + A (or '...' / Ctrl+Shift+Tab) -> Plug Icon -> OPTML Tuning"
echo " - Note: If installing for the first time on a new Steam Machine, reboot once"
echo "   so GPU OverDrive & HDMI 2.1 FRL (>60Hz up to 360Hz) become active in the kernel."
echo "==================================================================="

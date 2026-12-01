#!/usr/bin/env bash
# OPTML Tuning — Minimal Installer & Uninstaller for Valve Steam Machine ("Fremont")
# Install:   curl -fsSL https://raw.githubusercontent.com/RuneMolzen/OPTML-Steam-Machine/main/scripts/install.sh | bash
# Uninstall: ./scripts/install.sh --uninstall
set -euo pipefail

UNINSTALL=0
WITH_GE=0
for arg in "$@"; do
  case "$arg" in
    --uninstall) UNINSTALL=1 ;;
    --with-ge-proton) WITH_GE=1 ;;
  esac
done

DECK_USER="${SUDO_USER:-deck}"
[ "${DECK_USER}" = "root" ] || ! id "${DECK_USER}" >/dev/null 2>&1 && DECK_USER="deck"
DECK_HOME="$(getent passwd "${DECK_USER}" | cut -d: -f6)"
PLUGIN_DIR="${DECK_HOME}/homebrew/plugins/OPTML"
ENGINE="${PLUGIN_DIR}/main.py"

if [ "$(id -u)" -eq 0 ]; then
  SUDO=""
elif sudo -n true 2>/dev/null; then
  SUDO="sudo -n"
else
  TTY_IN=""
  [ -r /dev/tty ] && [ -w /dev/tty ] && TTY_IN="/dev/tty"
  if passwd -S "${DECK_USER}" 2>/dev/null | awk '{print $2}' | grep -Eq '^(NP|L)$'; then
    echo "=== First-Time Setup: Set a Linux password for '${DECK_USER}' ==="
    if [ -n "${TTY_IN}" ]; then passwd "${DECK_USER}" <"${TTY_IN}"; else passwd "${DECK_USER}"; fi
  fi
  if [ -n "${TTY_IN}" ]; then sudo -v <"${TTY_IN}"; else sudo -v; fi
  SUDO="sudo"
fi

if [ "${UNINSTALL}" -eq 1 ]; then
  [ -f "${ENGINE}" ] && $SUDO /usr/bin/python3 "${ENGINE}" uninstall || true
  for svc in optml-apply.service optml-mark-stable.timer optml-mark-stable.service optml-resume.service optml-factory-reset-guard.service optml-autoupdate.timer optml-autoupdate.service; do
    $SUDO systemctl disable --now "${svc}" 2>/dev/null || true
    $SUDO rm -f "/etc/systemd/system/${svc}"
  done
  $SUDO systemctl daemon-reload
  $SUDO rm -rf "${PLUGIN_DIR}" /etc/optml /etc/sudoers.d/optml /etc/profile.d/optml.sh /usr/local/bin/optml "${DECK_HOME}/.local/bin/optml" "${DECK_HOME}/.config/optml" /etc/systemd/system/*.d/optml-zen4c.conf /etc/systemd/system/scx.service.d/optml.conf "${DECK_HOME}/.config/systemd/user"/*.d/optml-zen4c.conf
  $SUDO systemctl try-restart plugin_loader.service 2>/dev/null || true
  echo "OPTML Tuning uninstalled cleanly. Reboot once for stock kernel flags."
  exit 0
fi

CLEANUP_DIR=""
trap '[ -n "${CLEANUP_DIR}" ] && rm -rf "${CLEANUP_DIR}"' EXIT

SCRIPT_DIR=""
[ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ] && SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -n "${SCRIPT_DIR}" ] && [ -d "${SCRIPT_DIR}/../decky-optml/dist" ]; then
  SRC_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
else
  REPO="${OPTML_REPO:-RuneMolzen/OPTML-Steam-Machine}"
  REF="${OPTML_REF:-main}"
  echo "[1/4] Fetching OPTML bundle (${REPO}@${REF})..."
  CLEANUP_DIR="$(mktemp -d /tmp/optml-XXXXXX)"
  curl -fsSL "https://codeload.github.com/${REPO}/tar.gz/refs/heads/${REF}" | tar -xz -C "${CLEANUP_DIR}"
  SRC_ROOT="$(find "${CLEANUP_DIR}" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
fi

echo "[2/4] Ensuring Decky Loader (auto-matching SteamUI format)..."
mkdir -p "${DECK_HOME}/.steam/steam" 2>/dev/null || true
$SUDO chown "${DECK_USER}:${DECK_USER}" "${DECK_HOME}/.steam" "${DECK_HOME}/.steam/steam" 2>/dev/null || true
$SUDO -u "${DECK_USER}" touch "${DECK_HOME}/.steam/steam/.cef-enable-remote-debugging" 2>/dev/null || true

STEAMUI_INDEX=""
for cand in "${DECK_HOME}/.local/share/Steam/steamui/index.html" "${DECK_HOME}/.steam/steam/steamui/index.html"; do
  [ -f "${cand}" ] && STEAMUI_INDEX="${cand}" && break
done
NEED_DECKY_V4=0
if [ -n "${STEAMUI_INDEX}" ] && grep -q 'type="module"' "${STEAMUI_INDEX}" 2>/dev/null; then
  NEED_DECKY_V4=1
fi

DECKY_VER="$(cat "${DECK_HOME}/homebrew/services/.loader.version" 2>/dev/null || true)"
DECKY_MAJOR="$(printf '%s' "${DECKY_VER}" | sed -n 's/^v\([0-9][0-9]*\).*/\1/p')"
INSTALL_DECKY=0
if [ ! -x "${DECK_HOME}/homebrew/services/PluginLoader" ]; then
  INSTALL_DECKY=1
elif [ "${NEED_DECKY_V4}" -eq 1 ] && [ "${DECKY_MAJOR:-0}" -lt 4 ]; then
  echo "  -> Detected ESModule SteamUI with Decky ${DECKY_VER:-unknown}; upgrading to Decky v4+..."
  INSTALL_DECKY=1
elif [ "${NEED_DECKY_V4}" -eq 0 ] && [ "${DECKY_MAJOR:-0}" -ge 4 ]; then
  echo "  -> Detected legacy SteamUI with Decky ${DECKY_VER:-unknown}; switching to Decky stable..."
  INSTALL_DECKY=1
fi

if [ "${INSTALL_DECKY}" -eq 1 ]; then
  if [ "${NEED_DECKY_V4}" -eq 1 ]; then
    DECKY_URL="https://github.com/SteamDeckHomebrew/decky-installer/raw/main/cli/install_prerelease.sh"
    DECKY_ARG="prerelease"
  else
    DECKY_URL="https://github.com/SteamDeckHomebrew/decky-installer/raw/main/cli/install_release.sh"
    DECKY_ARG=""
  fi
  TMP_DECKY="$(mktemp /tmp/decky-XXXXXX.sh)"
  curl -fsSL "${DECKY_URL}" -o "${TMP_DECKY}"
  chmod +x "${TMP_DECKY}"
  if [ "$(id -u)" -eq 0 ]; then
    SUDO_USER="${DECK_USER}" USER="${DECK_USER}" HOME="${DECK_HOME}" "${TMP_DECKY}" ${DECKY_ARG}
  else
    USER="${DECK_USER}" HOME="${DECK_HOME}" "${TMP_DECKY}" ${DECKY_ARG}
  fi
  rm -f "${TMP_DECKY}"
fi

echo "[3/4] Installing OPTML Decky Plugin..."
# Clean legacy CLI symlinks from v1 installs if present
$SUDO rm -f /etc/optml/optml.py /etc/optml/bin/optml /etc/sudoers.d/optml /etc/profile.d/optml.sh /usr/local/bin/optml "${DECK_HOME}/.local/bin/optml"
$SUDO mkdir -p /etc/optml/state "${PLUGIN_DIR}/dist"
for f in plugin.json package.json main.py; do
  $SUDO install -m 0644 "${SRC_ROOT}/decky-optml/${f}" "${PLUGIN_DIR}/${f}"
done
$SUDO install -m 0644 "${SRC_ROOT}/decky-optml/dist/index.js" "${PLUGIN_DIR}/dist/index.js"
$SUDO chown -R root:root "${PLUGIN_DIR}"
$SUDO chmod 0755 "${PLUGIN_DIR}" "${PLUGIN_DIR}/dist" "${ENGINE}"

echo "[4/4] Configuring fail-safe persistence & EFI Factory-Reset Guard..."
$SUDO tee /etc/systemd/system/optml-apply.service >/dev/null <<EOF
[Unit]
Description=OPTML Boot Apply & Crash Guard
After=local-fs.target systemd-modules-load.service multi-user.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 ${ENGINE} boot
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

$SUDO tee /etc/systemd/system/optml-mark-stable.service >/dev/null <<EOF
[Unit]
Description=OPTML Clear Crash Counter After 45s

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 ${ENGINE} mark-stable
EOF

$SUDO tee /etc/systemd/system/optml-mark-stable.timer >/dev/null <<'EOF'
[Unit]
Description=OPTML 45s Boot Stability Timer

[Timer]
OnBootSec=45s
Unit=optml-mark-stable.service

[Install]
WantedBy=timers.target
EOF

$SUDO tee /etc/systemd/system/optml-resume.service >/dev/null <<EOF
[Unit]
Description=OPTML Re-Apply After Suspend
After=suspend.target hibernate.target hybrid-sleep.target suspend-then-hibernate.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 ${ENGINE} resume

[Install]
WantedBy=suspend.target hibernate.target hybrid-sleep.target suspend-then-hibernate.target
EOF

$SUDO tee /etc/systemd/system/optml-factory-reset-guard.service >/dev/null <<EOF
[Unit]
Description=OPTML Scrub A/B EFI GRUB Flags Before SteamOS Factory Reset
After=local-fs.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/true
ExecStop=-/usr/bin/python3 ${ENGINE} factory-reset-guard
TimeoutStopSec=20s

[Install]
WantedBy=multi-user.target
EOF

$SUDO tee /etc/systemd/system/optml-autoupdate.service >/dev/null <<EOF
[Unit]
Description=OPTML Auto-Update Check (GitHub main)
After=network-online.target

[Service]
Type=oneshot
Nice=19
IOSchedulingClass=idle
ExecStart=/usr/bin/python3 ${ENGINE} auto-update
EOF

$SUDO tee /etc/systemd/system/optml-autoupdate.timer >/dev/null <<'EOF'
[Unit]
Description=OPTML Auto-Update Timer (on boot + every 3h awake, never wakes sleep)

[Timer]
OnBootSec=60s
OnUnitActiveSec=3h
AccuracySec=5min
WakeSystem=false
Persistent=false
Unit=optml-autoupdate.service

[Install]
WantedBy=timers.target
EOF

# Record installed commit SHA so the first auto-update check is a no-op if already current
CUR_SHA="$(curl -fsSL --connect-timeout 4 --max-time 8 -H 'Accept: application/vnd.github.sha' -H 'User-Agent: OPTML-Steam-Machine' "https://api.github.com/repos/${OPTML_REPO:-RuneMolzen/OPTML-Steam-Machine}/commits/${OPTML_REF:-main}" 2>/dev/null || true)"
if printf '%s' "${CUR_SHA}" | grep -Eq '^[0-9a-f]{40}$'; then
  printf '%s\n' "${CUR_SHA}" | $SUDO tee /etc/optml/state/installed_sha >/dev/null
fi

$SUDO /usr/bin/python3 "${ENGINE}" init
[ "${WITH_GE}" -eq 1 ] && $SUDO /usr/bin/python3 -c "import sys; sys.path.insert(0, '${PLUGIN_DIR}'); import main; main.install_latest_ge_proton()"

$SUDO systemctl daemon-reload
$SUDO systemctl enable optml-apply.service optml-mark-stable.timer optml-resume.service optml-factory-reset-guard.service optml-autoupdate.timer
$SUDO systemctl start optml-mark-stable.timer optml-factory-reset-guard.service optml-autoupdate.timer
$SUDO systemctl enable --now plugin_loader.service 2>/dev/null || true
$SUDO systemctl restart plugin_loader.service

echo "Done! Open Quick Access Menu ('...' / Guide+A / Ctrl+Shift+Tab) -> Plug Icon -> OPTML Tuning."
echo "First-time install: reboot once so GPU OverDrive unlocks in the kernel."

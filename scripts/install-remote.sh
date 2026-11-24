#!/usr/bin/env bash
# Deploy OPTML CLI + Decky QAM Plugin to a remote Steam Machine over SSH
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

INSTALL_FLAGS=()
if [ $# -ge 1 ] && [[ "$1" != --* ]]; then
  TARGET="$1"
  shift
  INSTALL_FLAGS=("$@")
  SSH_PORT_ARGS=()
  SCP_PORT_ARGS=()
elif [ -f "${REPO_ROOT}/.env.local" ]; then
  INSTALL_FLAGS=("$@")
  # shellcheck disable=SC1091
  set -a && . "${REPO_ROOT}/.env.local" && set +a
  TARGET="${STEAM_MACHINE_USER:-deck}@${STEAM_MACHINE_HOST:-steam-machine}"
  SSH_PORT_ARGS=(-p "${STEAM_MACHINE_PORT:-22}")
  SCP_PORT_ARGS=(-P "${STEAM_MACHINE_PORT:-22}")
else
  INSTALL_FLAGS=("$@")
  TARGET="steam-machine"
  SSH_PORT_ARGS=()
  SCP_PORT_ARGS=()
fi

ssh "${SSH_PORT_ARGS[@]}" "${TARGET}" "rm -rf /tmp/optml-stage && mkdir -p /tmp/optml-stage/scripts /tmp/optml-stage/decky-optml/dist"
scp -q "${SCP_PORT_ARGS[@]}" "${REPO_ROOT}/scripts/optml.py" "${REPO_ROOT}/scripts/install.sh" "${TARGET}:/tmp/optml-stage/scripts/"
scp -q "${SCP_PORT_ARGS[@]}" "${REPO_ROOT}/decky-optml/plugin.json" "${REPO_ROOT}/decky-optml/package.json" "${REPO_ROOT}/decky-optml/main.py" "${TARGET}:/tmp/optml-stage/decky-optml/"
scp -q "${SCP_PORT_ARGS[@]}" "${REPO_ROOT}/decky-optml/dist/index.js" "${TARGET}:/tmp/optml-stage/decky-optml/dist/"
ssh "${SSH_PORT_ARGS[@]}" "${TARGET}" "sed -i 's/\r$//' /tmp/optml-stage/scripts/*.sh /tmp/optml-stage/scripts/*.py /tmp/optml-stage/decky-optml/*.py && chmod +x /tmp/optml-stage/scripts/install.sh && /tmp/optml-stage/scripts/install.sh ${INSTALL_FLAGS[*]:-} && rm -rf /tmp/optml-stage"


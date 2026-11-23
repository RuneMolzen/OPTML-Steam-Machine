#!/usr/bin/env bash
# Deploy OPTML CLI + Decky QAM Plugin to a remote Steam Machine over SSH
set -euo pipefail

TARGET="${1:-steam-machine}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

ssh -o BatchMode=yes "${TARGET}" "rm -rf /tmp/optml-stage && mkdir -p /tmp/optml-stage/scripts /tmp/optml-stage/decky-optml/dist"
scp -q "${REPO_ROOT}/scripts/optml.py" "${REPO_ROOT}/scripts/install.sh" "${TARGET}:/tmp/optml-stage/scripts/"
scp -q "${REPO_ROOT}/decky-optml/plugin.json" "${REPO_ROOT}/decky-optml/package.json" "${REPO_ROOT}/decky-optml/main.py" "${TARGET}:/tmp/optml-stage/decky-optml/"
scp -q "${REPO_ROOT}/decky-optml/dist/index.js" "${TARGET}:/tmp/optml-stage/decky-optml/dist/"
ssh -o BatchMode=yes "${TARGET}" "chmod +x /tmp/optml-stage/scripts/install.sh && /tmp/optml-stage/scripts/install.sh && rm -rf /tmp/optml-stage"


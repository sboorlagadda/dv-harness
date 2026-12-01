#!/usr/bin/env bash
# Guided local setup for open-source DV MCP servers (naja-scope + waveform-mcp).
set -euo pipefail

echo "=== dv-harness: Local Open-Source MCP Setup ==="
echo ""

# 1. Check uv / uvx for naja-scope
if command -v uvx >/dev/null 2>&1; then
  echo "[OK] uvx found — naja-scope can run zero-install via: uvx naja-scope"
else
  echo "[MISSING] uvx (from Astral uv) not found."
  echo "          Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
fi

# 2. Check cargo / waveform-mcp
if command -v waveform-mcp >/dev/null 2>&1; then
  echo "[OK] waveform-mcp binary already installed: $(command -v waveform-mcp)"
elif command -v cargo >/dev/null 2>&1; then
  echo "[INFO] cargo found. Install waveform-mcp with:"
  echo "       cargo install --git https://github.com/jiegec/waveform-mcp"
else
  echo "[MISSING] cargo (Rust toolchain) not found for jiegec/waveform-mcp."
  echo "          Install Rust: https://rustup.rs/ (or use SeanMcLoughlin/mcp-vcd via uvx)"
fi

# 3. Copy .mcp.json.example if .mcp.json does not exist
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [[ ! -f "${REPO_ROOT}/.mcp.json" ]]; then
  cp "${REPO_ROOT}/.mcp.json.example" "${REPO_ROOT}/.mcp.json"
  echo "[CREATED] ${REPO_ROOT}/.mcp.json from .mcp.json.example"
else
  echo "[OK] ${REPO_ROOT}/.mcp.json already exists (leaving untouched)."
fi

echo ""
echo "If using Claude Code CLI, you can also register them with:"
echo "  claude mcp add --scope project naja-scope -- uvx naja-scope"
echo "  claude mcp add --scope project waveform-mcp -- waveform-mcp"

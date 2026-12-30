#!/usr/bin/env bash
# =====================================================================================
#  AI-Assisted Agent Development — the coding agent and the browser IDE
# -------------------------------------------------------------------------------------
#  * Node.js 22 (Cline needs it), from the Oracle Linux 9 repositories
#  * Cline CLI, in your home folder (~/.npm-global), version pinned below
#  * code-server (VS Code in the browser) on port 3000, with the Cline extension
#
#  Usage:   bash setup-ide.sh            install everything (called by setup-course.sh)
#           bash setup-ide.sh --check    only report
#           bash setup-ide.sh --codex    also install the optional Codex CLI
#           bash setup-ide.sh --no-ide   skip code-server (you use VS Code on your laptop)
# =====================================================================================
set -uo pipefail
CLINE_VERSION="${CLINE_VERSION:-3.0.77}"
CODEX_VERSION="${CODEX_VERSION:-0.180.0}"
CODE_SERVER_VERSION="${CODE_SERVER_VERSION:-4.151.0}"
IDE_PORT="${IDE_PORT:-3000}"
CHECK=0; CODEX=0; IDE=1
for a in "$@"; do case "$a" in --check) CHECK=1;; --codex) CODEX=1;; --no-ide) IDE=0;; esac; done
[ "$(uname -s)" = "Linux" ] || IDE=0

say()  { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m  ✔\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m  !\033[0m %s\n' "$*"; }
export PATH="$HOME/.npm-global/bin:$HOME/.local/bin:$PATH"
node_ok() { command -v node >/dev/null 2>&1 && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ]; }

if [ "$CHECK" = 0 ]; then
  if ! node_ok; then
    say "Installing Node.js 22"
    if command -v dnf >/dev/null 2>&1; then
      sudo dnf module reset -y nodejs >/dev/null 2>&1
      sudo dnf module enable -y nodejs:22 >/dev/null 2>&1
      sudo dnf install -y nodejs npm || warn "dnf could not install Node.js"
    elif command -v brew >/dev/null 2>&1; then brew install node@22 && brew link --overwrite node@22
    else warn "Install Node.js 20 or newer from https://nodejs.org and run this script again."; fi
  fi
  if node_ok; then
    say "Installing the Cline CLI $CLINE_VERSION"
    mkdir -p "$HOME/.npm-global"          # --prefix below, not "npm config set prefix": that setting breaks nvm
    npm install -g --prefix "$HOME/.npm-global" --no-fund --no-audit --loglevel=error "cline@$CLINE_VERSION" || warn "npm could not install Cline"
    [ "$CODEX" = 1 ] && { npm install -g --prefix "$HOME/.npm-global" --no-fund --no-audit --loglevel=error "@openai/codex@$CODEX_VERSION" || warn "npm could not install Codex"; }
    LINE='export PATH="$HOME/.npm-global/bin:$PATH"'
    for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do [ -f "$rc" ] && ! grep -qF "$LINE" "$rc" && echo "$LINE" >> "$rc"; done
  fi
  if [ "$IDE" = 1 ] && ! command -v code-server >/dev/null 2>&1 && command -v dnf >/dev/null 2>&1; then
    say "Installing code-server $CODE_SERVER_VERSION"
    case "$(uname -m)" in aarch64|arm64) ARCH=arm64;; *) ARCH=amd64;; esac
    sudo dnf install -y "https://github.com/coder/code-server/releases/download/v${CODE_SERVER_VERSION}/code-server-${CODE_SERVER_VERSION}-${ARCH}.rpm" \
      || warn "code-server was not installed. Use VS Code on your laptop instead (Lab 1, step 1.2, option A)."
  fi
  if [ "$IDE" = 1 ] && command -v code-server >/dev/null 2>&1; then
    CONF="$HOME/.config/code-server/config.yaml"
    if [ ! -f "$CONF" ] || ! grep -q ":$IDE_PORT" "$CONF"; then
      mkdir -p "$(dirname "$CONF")"
      PASSWORD=$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')
      printf 'bind-addr: 0.0.0.0:%s\nauth: password\npassword: %s\ncert: false\n' "$IDE_PORT" "$PASSWORD" > "$CONF"
      chmod 600 "$CONF"
    fi
    code-server --install-extension saoudrizwan.claude-dev >/dev/null 2>&1 || warn "Install the Cline extension by hand: Extensions view, search for Cline."
    code-server --install-extension ms-python.python >/dev/null 2>&1 || true
    pgrep -f "code-server" >/dev/null 2>&1 || { nohup code-server "$HOME/labs" >"$HOME/code-server.log" 2>&1 & sleep 3; }
  fi
fi

say "The coding agent"
MISSING=0
if node_ok; then ok "Node.js $(node --version)"; else warn "Node.js 20 or newer is missing"; MISSING=1; fi
if command -v cline >/dev/null 2>&1; then ok "Cline CLI $(cline --version 2>/dev/null | tail -1)"; else warn "Cline CLI is missing"; MISSING=1; fi
command -v codex >/dev/null 2>&1 && ok "Codex CLI $(codex --version 2>/dev/null | tail -1) (optional)"
if command -v code-server >/dev/null 2>&1; then
  ok "code-server: http://<public-ip>:$IDE_PORT   password: see ~/.config/code-server/config.yaml"
elif [ "$(uname -s)" != "Linux" ]; then
  ok "Editor: use VS Code on this computer with the Cline extension (code-server is only for the Linux lab server)"
else warn "code-server is not installed: use VS Code on your laptop with Remote - SSH"; fi
[ "$MISSING" = 0 ] && ok "Setup complete, no errors. Next: open the Lab 1 notebook."
exit $MISSING

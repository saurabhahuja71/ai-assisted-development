#!/usr/bin/bash
# =====================================================================================
#  AI-Assisted Agent Development - cloud-init script for the lab instance (Oracle Linux 9)
# -------------------------------------------------------------------------------------
#  Upload this ONE file when the instance is created. It replaces the earlier init script,
#  setup-ide.sh and the installation part of setup-course.sh:
#    1. system packages, boot volume, SQLite, firewall
#    2. Python 3.12 (pyenv), JupyterLab and every library of the Day 1 and Day 2 labs
#    3. Node.js 22, the Cline CLI and code-server (VS Code in the browser)
#    4. JupyterLab (port 8888) and code-server (port 3000) as services that survive a reboot
#    5. a check of everything, with a summary at the end of the log
#
#  Log:       /var/log/cloud-init-output.log     Result: /home/opc/init-status.txt
#  Safe to run again (finished steps are skipped):  sudo bash init-ailabs.sh
# =====================================================================================
set -u

PYTHON_VERSION=3.12.12
CLINE_VERSION=3.0.77
CODE_SERVER_VERSION=4.151.0
JUPYTER_TOKEN='Sangwan^123'
USER_HOME=/home/opc
STATUS=$USER_HOME/init-status.txt
MARKER=$USER_HOME/.init_done

# When started by hand, write to the same log that cloud-init uses. (cloud-init itself already does.)
[ -t 1 ] && exec > >(tee -a /var/log/cloud-init-output.log) 2>&1

[ "$(id -u)" = 0 ] || { echo "Run this script as root: sudo bash $0"; exit 1; }
if [ -f "$MARKER" ]; then echo "Init script has already been run. Exiting."; exit 0; fi

FAILED=()
say()  { echo; echo "===== $(date +%T) $* ====="; }
fail() { echo "PROBLEM: $*"; FAILED+=("$*"); }
retry() {                                   # retry <what> <command...>: three tries, for downloads
  local what=$1 n; shift
  for n in 1 2 3; do "$@" </dev/null && return 0; echo "Try $n of 3 did not work: $what"; sleep $((n * 10)); done
  fail "$what"; return 1
}

say "Starting Cloud-Init Script"
rm -f "$STATUS"

# -------------------------------------------------------------------------------------
# 1. System
# -------------------------------------------------------------------------------------
if [ -x /usr/libexec/oci-growfs ]; then
  say "Expanding boot volume"
  /usr/libexec/oci-growfs -y || echo "Nothing to expand."
fi

setenforce 0 2>/dev/null || true
[ -f /etc/selinux/config ] && sed -i 's/^SELINUX=enforcing/SELINUX=disabled/' /etc/selinux/config

say "Installing system packages"
retry "dnf-plugins-core" dnf install -y dnf-plugins-core
dnf config-manager --set-enabled ol9_addons || echo "Repository ol9_addons is not available."
retry "Development Tools" dnf groupinstall -y "Development Tools"
retry "system packages" dnf install -y git wget curl tar gzip unzip which findutils sudo procps-ng make gcc \
  libffi-devel bzip2-devel ncurses-devel readline-devel zlib-devel openssl-devel xz-devel \
  mesa-libGL poppler-utils podman firewalld
for extra in tesseract python39-oci-cli; do dnf install -y "$extra" </dev/null || echo "Optional package not available: $extra"; done

if ! command -v node >/dev/null 2>&1 || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 20 ]; then
  say "Installing Node.js 22"
  dnf module reset -y nodejs >/dev/null 2>&1
  dnf module enable -y nodejs:22
  retry "Node.js" dnf install -y nodejs npm
fi

if ! /usr/local/bin/sqlite3 --version 2>/dev/null | grep -q '^3\.43'; then
  say "Installing SQLite 3.43 from source"
  cd /tmp || exit 1
  retry "SQLite download" wget -q -O sqlite.tar.gz https://www.sqlite.org/2023/sqlite-autoconf-3430000.tar.gz
  tar -xzf sqlite.tar.gz && cd sqlite-autoconf-3430000 \
    && ./configure --prefix=/usr/local >/dev/null && make -j "$(nproc)" >/dev/null 2>&1 && make install >/dev/null || fail "SQLite build"
  cd /; rm -rf /tmp/sqlite.tar.gz /tmp/sqlite-autoconf-3430000
fi
echo "SQLite: $(/usr/local/bin/sqlite3 --version 2>/dev/null | cut -d' ' -f1)"

if ! command -v code-server >/dev/null 2>&1; then
  say "Installing code-server $CODE_SERVER_VERSION"
  case "$(uname -m)" in aarch64|arm64) ARCH=arm64;; *) ARCH=amd64;; esac
  retry "code-server" dnf install -y \
    "https://github.com/coder/code-server/releases/download/v${CODE_SERVER_VERSION}/code-server-${CODE_SERVER_VERSION}-${ARCH}.rpm"
fi

say "Opening the firewall ports"
if systemctl enable --now firewalld; then
  for port in 8888 8000 8010 8501 1521 3000 5901; do firewall-cmd -q --zone=public --add-port=$port/tcp --permanent || fail "firewall port $port"; done
  firewall-cmd --reload
else fail "firewalld"; fi

# -------------------------------------------------------------------------------------
# 2. and 3. Everything that belongs to the user opc
# -------------------------------------------------------------------------------------
say "Setting up Python, JupyterLab, the course libraries and Cline for opc"
cat > /tmp/init-opc.sh <<'EOF_OPC'
set -u
PROBLEMS=/tmp/init-opc.problems; : > "$PROBLEMS"
fail() { echo "PROBLEM: $*"; echo "$*" >> "$PROBLEMS"; }
retry() { local what=$1 n; shift; for n in 1 2 3; do "$@" </dev/null && return 0; echo "Try $n of 3 did not work: $what"; sleep $((n * 10)); done; fail "$what"; return 1; }
cd "$HOME"

# --- shell settings, written once
if ! grep -q '>>> ai labs >>>' .bashrc 2>/dev/null; then
cat >> .bashrc <<'EOF'

# >>> ai labs >>>
export LD_LIBRARY_PATH="/usr/local/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CFLAGS="-I/usr/local/include"
export LDFLAGS="-L/usr/local/lib"
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$HOME/.npm-global/bin:$PYENV_ROOT/bin:/usr/local/bin:$PATH:$HOME/.local/bin"
if command -v pyenv >/dev/null 2>&1; then
  eval "$(pyenv init --path)"
  eval "$(pyenv init -)"
fi
# <<< ai labs <<<
EOF
fi
grep -q 'cd ~/labs' .bash_profile 2>/dev/null || cat >> .bash_profile <<'EOF'

[ -d ~/labs ] && cd ~/labs
EOF

# --- Python
export PYENV_ROOT="$HOME/.pyenv" LD_LIBRARY_PATH="/usr/local/lib"
export PATH="$HOME/.npm-global/bin:$PYENV_ROOT/bin:$PYENV_ROOT/shims:$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
[ -x "$PYENV_ROOT/bin/pyenv" ] || retry "pyenv" git clone -q --depth 1 https://github.com/pyenv/pyenv.git "$PYENV_ROOT"
echo "Installing Python $PYTHON_VERSION (compiled from source, about 4 minutes)"
CFLAGS="-I/usr/local/include" LDFLAGS="-L/usr/local/lib" MAKE_OPTS="-j $(nproc)" retry "Python $PYTHON_VERSION" pyenv install -s "$PYTHON_VERSION"
pyenv global "$PYTHON_VERSION"; pyenv rehash
PY="$PYENV_ROOT/versions/$PYTHON_VERSION/bin/python"
"$PY" --version || fail "Python does not start"

# --- libraries: the versions the labs were tested with
retry "pip" "$PY" -m pip install -q --no-cache-dir --disable-pip-version-check --upgrade pip setuptools wheel
echo "Installing JupyterLab and the course libraries"
cat > /tmp/ai-labs-requirements.txt <<'EOF'
ipykernel==7.4.0
openai==2.54.0
pydantic==2.13.5
nest_asyncio==1.6.0
markdown==3.11.5
pytest==9.2.0
pytest-cov==7.1.0
ruff==0.17.8
bandit==1.9.4
hypothesis==6.179.0
mcp==1.30.0
httpx==0.29.0
langgraph==1.3.6
wayflowcore==26.3.1
fastapi==0.170.3
uvicorn==0.58.0
pyyaml==6.0.5
matplotlib==3.11.2
EOF
retry "JupyterLab" "$PY" -m pip install -q --user --no-cache-dir --disable-pip-version-check jupyterlab==4.7.0
retry "course libraries" "$PY" -m pip install -q --no-cache-dir --disable-pip-version-check -r /tmp/ai-labs-requirements.txt
pyenv rehash

# --- the labs folder: files of the course repository, and importable from every notebook
mkdir -p "$HOME/labs"
if [ ! -f "$HOME/labs/LoadProperties.py" ]; then
  echo "Copying the files of the course repository"
  TMP=$(mktemp -d)
  if retry "course repository" git clone -q --depth 1 https://github.com/ou-developers/ou-generativeai-pro.git "$TMP/repo"; then
    cp -rn "$TMP/repo/labs/." "$HOME/labs/"
    rm -rf "$HOME/labs/code-reference" "$HOME/labs/Demo.docx" "$HOME/labs/Model-Guide-Himanshu-v1.docx"
  fi
  rm -rf "$TMP"
fi
SITE=$("$PY" -c 'import site; print(site.getusersitepackages())') && mkdir -p "$SITE" && echo "$HOME/labs" > "$SITE/agentic_ai_2026.pth"

# --- the coding agent
mkdir -p "$HOME/.npm-global"
if ! cline --version 2>/dev/null | grep -q "$CLINE_VERSION"; then
  retry "Cline CLI" npm install -g --prefix "$HOME/.npm-global" --no-fund --no-audit --loglevel=error "cline@$CLINE_VERSION"
fi

# --- code-server: password in ~/.config/code-server/config.yaml
CONF="$HOME/.config/code-server/config.yaml"
if ! grep -q ':3000' "$CONF" 2>/dev/null; then
  mkdir -p "$(dirname "$CONF")"
  printf 'bind-addr: 0.0.0.0:3000\nauth: password\npassword: %s\ncert: false\n' "$("$PY" -c 'import secrets; print(secrets.token_urlsafe(12))')" > "$CONF"
  chmod 600 "$CONF"
fi
for ext in saoudrizwan.claude-dev ms-python.python; do
  code-server --list-extensions 2>/dev/null | grep -qi "^$ext$" || retry "VS Code extension $ext" code-server --install-extension "$ext" >/dev/null
done

# --- JupyterLab settings
mkdir -p "$HOME/.jupyter"
cat > "$HOME/.jupyter/jupyter_server_config.py" <<EOF
c.IdentityProvider.token = '$JUPYTER_TOKEN'
c.ServerApp.ip = '0.0.0.0'
c.ServerApp.port = 8888
c.ServerApp.port_retries = 0
c.ServerApp.open_browser = False
c.ServerApp.root_dir = '$HOME/labs'
EOF
chmod 600 "$HOME/.jupyter/jupyter_server_config.py"
EOF_OPC
chmod 644 /tmp/init-opc.sh
sudo -u opc -H env HOME="$USER_HOME" PYTHON_VERSION="$PYTHON_VERSION" CLINE_VERSION="$CLINE_VERSION" JUPYTER_TOKEN="$JUPYTER_TOKEN" \
  bash /tmp/init-opc.sh </dev/null || fail "setup for the user opc"
while read -r line; do FAILED+=("$line"); done < /tmp/init-opc.problems
rm -f /tmp/init-opc.sh /tmp/init-opc.problems

# -------------------------------------------------------------------------------------
# 4. Services: exactly one JupyterLab and one code-server, also after a reboot
# -------------------------------------------------------------------------------------
say "Starting JupyterLab and code-server"
cat > /etc/systemd/system/jupyterlab.service <<EOF
[Unit]
Description=JupyterLab for the AI labs
After=network-online.target
Wants=network-online.target

[Service]
User=opc
WorkingDirectory=$USER_HOME/labs
ExecStart=/bin/bash -lc 'exec jupyter-lab --no-browser'
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now jupyterlab || fail "JupyterLab service"
systemctl enable --now code-server@opc || fail "code-server service"

# -------------------------------------------------------------------------------------
# 5. Check everything
# -------------------------------------------------------------------------------------
say "Checking the installation"
answers() { local n; for n in $(seq 30); do curl -s -o /dev/null -m 3 "http://127.0.0.1:$1/login" && return 0; sleep 2; done; return 1; }
sudo -u opc -H bash -lc '
  echo "Python      $(python --version 2>&1)"
  echo "Node.js     $(node --version)"
  echo "Cline       $(cline --version 2>/dev/null | tail -1)"
  echo "code-server $(code-server --version 2>/dev/null | cut -d" " -f1)"
  python - <<PYEOF
import importlib
for m in "openai pydantic nest_asyncio markdown pytest pytest_cov ruff bandit hypothesis mcp httpx langgraph.graph wayflowcore fastapi uvicorn yaml matplotlib jupyterlab sqlite3 ssl bz2 lzma".split():
    importlib.import_module(m)
print("Libraries   all course libraries import correctly")
PYEOF' </dev/null || fail "a library or tool is missing (see the lines above)"
sudo -u opc -H bash -lc 'command -v cline node jupyter-lab >/dev/null' </dev/null || fail "Cline, Node.js or JupyterLab is not on the PATH"
answers 8888 && echo "JupyterLab  answers on port 8888" || fail "JupyterLab does not answer on port 8888"
answers 3000 && echo "code-server answers on port 3000" || fail "code-server does not answer on port 3000"

echo
if [ ${#FAILED[@]} -eq 0 ]; then
  touch "$MARKER"
  echo "OK - the lab environment is ready ($(date '+%F %T'))" | tee "$STATUS"
  chown opc:opc "$MARKER" "$STATUS"
  echo "Jupyter Lab Server is started successfully"
  echo "===== Cloud-Init Script Completed Successfully ====="
  exit 0
fi
{ echo "${#FAILED[@]} problem(s):"; printf ' - %s\n' "${FAILED[@]}"; echo "Fix the cause and run again: sudo bash init-ailabs.sh"; } | tee "$STATUS"
chown opc:opc "$STATUS"
echo "===== Cloud-Init Script finished with problems ====="
exit 1

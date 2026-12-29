#!/usr/bin/env bash
# BlazeNodes one-command panel installer (Debian / Ubuntu)
#
#   curl -fsSL https://raw.githubusercontent.com/asf859183-wq/BlazeNodes-V24/main/install-panel.sh | sudo bash
#
# Installs the panel, runs it in the background on port 8000 (survives reboots), installs Cloudflare's
# `cloudflared` and runs a tunnel over HTTP/2 so the panel is reachable on your domain. Optional answers can be
# passed as variables to skip the questions:
#   TUNNEL_TOKEN=eyJ... PANEL_HOSTNAME=panel.example.com INSTALL_QEMU=0 PANEL_PORT=8000 sudo -E bash install-panel.sh
set -uo pipefail

REPO="${BLAZE_REPO:-https://github.com/asf859183-wq/BlazeNodes-V24.git}"
DIR="${BLAZE_DIR:-/opt/blazenodes}"
PORT="${PANEL_PORT:-8000}"
LOG=/var/log/blazenodes
G=$'\033[1;32m'; Y=$'\033[1;33m'; R=$'\033[1;31m'; B=$'\033[1m'; N=$'\033[0m'
say(){ printf '%s==>%s %s\n' "$G" "$N" "$*"; }
warn(){ printf '%s!!%s %s\n' "$Y" "$N" "$*"; }
die(){ printf '%sERROR:%s %s\n' "$R" "$N" "$*" >&2; exit 1; }
have(){ command -v "$1" >/dev/null 2>&1; }
SYSTEMD=0; [ -d /run/systemd/system ] && have systemctl && SYSTEMD=1

[ "$(id -u)" = 0 ] || die "Run as root:  curl -fsSL <url> | sudo bash"

ask(){ # ask VAR "prompt" default
  local v="$1" p="$2" d="${3:-}" a=""
  if [ -n "${!v:-}" ]; then return; fi
  if [ -z "${NONINTERACTIVE:-}" ] && [ -r /dev/tty ]; then read -r -p "$p" a </dev/tty || true; fi
  printf -v "$v" '%s' "${a:-$d}"
}

printf '\n%s  BlazeNodes  -  panel installer%s\n\n' "$B" "$N"

# ---------- questions ----------
DEF_Q=0; [ -e /dev/kvm ] && DEF_Q=1
if [ -z "${INSTALL_QEMU:-}" ]; then
  ask QANS "Host servers on THIS machine too? Installs QEMU and a ~600 MB base image. Nodes still work either way. [$([ $DEF_Q = 1 ] && echo Y/n || echo y/N)]: " ""
  case "${QANS:-}" in [Yy]*) INSTALL_QEMU=1;; [Nn]*) INSTALL_QEMU=0;; *) INSTALL_QEMU=$DEF_Q;; esac
fi
echo
echo "Cloudflare Tunnel (puts the panel on your domain with free HTTPS, no open ports needed)."
echo "  - Paste your tunnel TOKEN to use your own domain (Cloudflare Zero Trust > Networks > Tunnels > your tunnel)."
echo "  - Press Enter for a free temporary https://*.trycloudflare.com address."
echo "  - Type 'no' to skip the tunnel."
ask TUNNEL_TOKEN "Tunnel token: " ""
TUNNEL_TOKEN="${TUNNEL_TOKEN##* }"            # accepts a pasted "cloudflared service install <token>" line too
MODE=quick
case "${TUNNEL_TOKEN,,}" in no|none|skip|n) MODE=none; TUNNEL_TOKEN="";; "") MODE=quick;; *) MODE=token;; esac
if [ "$MODE" = token ]; then
  ask PANEL_HOSTNAME "Public hostname you mapped to this tunnel (e.g. panel.example.com, optional): " ""
  PANEL_HOSTNAME="${PANEL_HOSTNAME#http://}"; PANEL_HOSTNAME="${PANEL_HOSTNAME#https://}"; PANEL_HOSTNAME="${PANEL_HOSTNAME%%/*}"
fi

# ---------- packages ----------
if [ -z "${SKIP_APT:-}" ] && have apt-get; then
  say "Installing packages"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -y >/dev/null 2>&1 || warn "apt-get update had errors"
  apt-get install -y python3 curl git ca-certificates openssh-client >/dev/null || die "Could not install base packages"
else
  have python3 && have curl || die "python3 and curl are required."
fi

# ---------- code ----------
if [ -f ./server.py ] && [ -f ./ext.py ]; then DIR="$PWD"; say "Using the code in $DIR"
elif [ -d "$DIR/.git" ]; then say "Updating $DIR"; git -C "$DIR" pull --ff-only || warn "Could not update; continuing with the existing copy"
else say "Downloading the panel to $DIR"; git clone --depth 1 "$REPO" "$DIR" || die "git clone failed"; fi
cd "$DIR" || die "cannot enter $DIR"
chmod +x freenode 2>/dev/null; find . -name '*.sh' -exec chmod +x {} + 2>/dev/null
mkdir -p "$LOG"

PUBIP="$(curl -fsS4 --max-time 6 https://api.ipify.org 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}')"

if [ "$INSTALL_QEMU" = 1 ]; then
  say "Setting up QEMU for servers on this machine (this can take a few minutes)"
  ./freenode setup || warn "QEMU setup failed. The panel will still run; use nodes for servers."
fi
READY=0
if [ "$INSTALL_QEMU" = 1 ] && have qemu-system-x86_64 && [ -f data/images/base.qcow2 ]; then READY=1; fi
if [ "$READY" = 1 ]; then START_CMD="$DIR/freenode"; else START_CMD="$(command -v python3) $DIR/server.py"; fi

# ---------- panel in the background ----------
export HOST=0.0.0.0 PORT="$PORT" FN_PUBLIC_HOST="${PUBIP:-127.0.0.1}" FREENODE_DB="$DIR/freenode.db"
if [ "$SYSTEMD" = 1 ]; then
  say "Creating the blazenodes service (starts on boot)"
  cat > /etc/systemd/system/blazenodes.service <<EOF
[Unit]
Description=BlazeNodes panel
After=network-online.target
Wants=network-online.target
[Service]
WorkingDirectory=$DIR
Environment=HOST=0.0.0.0
Environment=PORT=$PORT
Environment=FN_PUBLIC_HOST=${PUBIP:-127.0.0.1}
Environment=FREENODE_DB=$DIR/freenode.db
ExecStart=$START_CMD
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload; systemctl enable --now blazenodes >/dev/null 2>&1 || die "Could not start the blazenodes service"
else
  warn "systemd not available: running in the background with nohup (add 'blazenodes start' to your boot script)"
  pkill -f "$DIR/server.py" 2>/dev/null; pkill -f "$DIR/freenode" 2>/dev/null; sleep 1
  ( cd "$DIR" && setsid nohup $START_CMD >"$LOG/panel.log" 2>&1 & echo $! >"$LOG/panel.pid" )
fi

say "Waiting for the panel on port $PORT"
UP=0; for _ in $(seq 1 40); do curl -fs -o /dev/null "http://127.0.0.1:$PORT/api/me" && { UP=1; break; }; sleep 1; done
[ "$UP" = 1 ] || { warn "The panel did not answer yet. Check:  blazenodes logs"; }

# ---------- cloudflared over HTTP/2 ----------
PANEL_URL=""
if [ "$MODE" != none ]; then
  if ! have cloudflared; then
    say "Installing cloudflared"
    case "$(uname -m)" in aarch64|arm64) CA=arm64;; armv7l|armhf) CA=arm;; *) CA=amd64;; esac
    curl -fL --retry 3 "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$CA" -o /usr/local/bin/cloudflared \
      && chmod +x /usr/local/bin/cloudflared || warn "Could not download cloudflared"
  fi
fi
if [ "$MODE" != none ] && have cloudflared; then
  CF="$(command -v cloudflared)"
  mkdir -p /etc/blazenodes; : > /etc/blazenodes/tunnel.env; chmod 600 /etc/blazenodes/tunnel.env
  if [ "$MODE" = token ]; then
    printf 'TUNNEL_TOKEN=%s\nTUNNEL_TRANSPORT_PROTOCOL=http2\n' "$TUNNEL_TOKEN" > /etc/blazenodes/tunnel.env
    TCMD="$CF tunnel --no-autoupdate --protocol http2 run"
  else
    printf 'TUNNEL_TRANSPORT_PROTOCOL=http2\n' > /etc/blazenodes/tunnel.env
    TCMD="$CF tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:$PORT"
  fi
  say "Starting the Cloudflare tunnel (HTTP/2) in the background"
  if [ "$SYSTEMD" = 1 ]; then
    cat > /etc/systemd/system/blazenodes-tunnel.service <<EOF
[Unit]
Description=BlazeNodes Cloudflare tunnel
After=network-online.target blazenodes.service
Wants=network-online.target
[Service]
EnvironmentFile=/etc/blazenodes/tunnel.env
ExecStart=$TCMD
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload; systemctl enable --now blazenodes-tunnel >/dev/null 2>&1 || warn "Could not start the tunnel service"
  else
    pkill -f "cloudflared tunnel" 2>/dev/null; sleep 1
    ( set -a; . /etc/blazenodes/tunnel.env; set +a; setsid nohup $TCMD >"$LOG/tunnel.log" 2>&1 & echo $! >"$LOG/tunnel.pid" )
  fi
  if [ "$MODE" = token ]; then
    [ -n "${PANEL_HOSTNAME:-}" ] && PANEL_URL="https://$PANEL_HOSTNAME"
  else
    say "Waiting for your temporary address"
    for _ in $(seq 1 45); do
      if [ "$SYSTEMD" = 1 ]; then T="$(journalctl -u blazenodes-tunnel --no-pager -n 80 2>/dev/null | grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' | tail -1)"
      else T="$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOG/tunnel.log" 2>/dev/null | tail -1)"; fi
      [ -n "${T:-}" ] && { PANEL_URL="$T"; break; }; sleep 1
    done
  fi
elif [ "$MODE" != none ]; then warn "cloudflared is missing, so no tunnel was started."; fi

# ---------- save the public URL into the panel ----------
if [ -n "$PANEL_URL" ] && [ "$UP" = 1 ]; then
  python3 - "$DIR/freenode.db" "$PANEL_URL" <<'PY' 2>/dev/null
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=10)
c.execute("INSERT INTO settings(key,value) VALUES('panel_url',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (sys.argv[2],))
c.commit()
PY
fi

# ---------- helper command ----------
cat > /usr/local/bin/blazenodes <<EOF
#!/usr/bin/env bash
SD=$SYSTEMD; DIR="$DIR"; LOG="$LOG"; PORT="$PORT"
case "\${1:-status}" in
  status)  if [ "\$SD" = 1 ]; then systemctl --no-pager status blazenodes blazenodes-tunnel 2>/dev/null | grep -E 'Loaded|Active|●'; else pgrep -af 'server.py|freenode|cloudflared'; fi ;;
  logs)    if [ "\$SD" = 1 ]; then journalctl -fu blazenodes -u blazenodes-tunnel; else tail -f "\$LOG"/*.log; fi ;;
  restart) if [ "\$SD" = 1 ]; then systemctl restart blazenodes blazenodes-tunnel; else echo "Re-run the installer to restart."; fi ;;
  stop)    if [ "\$SD" = 1 ]; then systemctl stop blazenodes blazenodes-tunnel; else pkill -f server.py; pkill -f 'cloudflared tunnel'; fi ;;
  url)     python3 -c "import sqlite3;print(sqlite3.connect('\$DIR/freenode.db').execute(\"select value from settings where key='panel_url'\").fetchone()[0] or 'not set')" ;;
  update)  git -C "\$DIR" pull --ff-only && "\$0" restart ;;
  *) echo "usage: blazenodes {status|logs|restart|stop|url|update}" ;;
esac
EOF
chmod +x /usr/local/bin/blazenodes

echo
printf '%s============================================================%s\n' "$G" "$N"
printf '%s BlazeNodes panel is installed and running in the background%s\n' "$B" "$N"
printf '%s============================================================%s\n' "$G" "$N"
echo " Local        : http://127.0.0.1:$PORT/admin.html"
[ -n "${PUBIP:-}" ] && echo " Direct (IP)  : http://$PUBIP:$PORT/admin.html   (open TCP $PORT in your firewall)"
[ -n "$PANEL_URL" ] && echo " Public (HTTPS): $PANEL_URL/admin.html"
if [ "$MODE" = token ]; then
  echo
  echo " In Cloudflare: Tunnels > your tunnel > Public hostname > add your domain with Service = HTTP, URL = localhost:$PORT"
elif [ "$MODE" = quick ]; then
  echo " (The temporary address changes if the tunnel restarts. Use a tunnel token for a permanent domain.)"
fi
echo
echo " 1. Open the admin link and create the administrator account."
echo " 2. Add servers: Admin > Nodes (more VPSes) or Admin > Panels (link another panel)."
echo " Manage with:  blazenodes status | logs | restart | stop | url | update"

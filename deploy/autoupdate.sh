#!/usr/bin/env bash
# Автообновление бота: раз в 2 минуты проверяет GitHub и, если есть новая версия, пересобирает бота.
# Ставится один раз: bash /opt/yildiz/deploy/autoupdate.sh install
set -euo pipefail
DIR=/opt/yildiz
BRANCH=claude/clever-meitner-z6d9fb
LOG=/var/log/yildiz-update.log

if [ "${1:-}" = install ]; then
  cat > /etc/systemd/system/yildiz-update.service <<UNIT
[Unit]
Description=Yildiz bot auto-update from GitHub
After=network-online.target docker.service

[Service]
Type=oneshot
ExecStart=/usr/bin/flock -n /run/yildiz-update.lock /bin/bash $DIR/deploy/autoupdate.sh
UNIT
  cat > /etc/systemd/system/yildiz-update.timer <<UNIT
[Unit]
Description=Check GitHub for Yildiz bot updates every 2 minutes

[Timer]
OnBootSec=2min
OnUnitActiveSec=2min

[Install]
WantedBy=timers.target
UNIT
  systemctl daemon-reload
  systemctl enable --now yildiz-update.timer
  echo "Автообновление включено. Журнал: $LOG"
  exit 0
fi

cd "$DIR"
git fetch -q origin "$BRANCH"
[ "$(git rev-parse HEAD)" = "$(git rev-parse FETCH_HEAD)" ] && exit 0
{
  echo "=== $(date '+%F %T') обновление $(git rev-parse --short HEAD) -> $(git rev-parse --short FETCH_HEAD)"
  git reset -q --hard FETCH_HEAD
  docker compose up -d --build app
  docker image prune -f >/dev/null
  echo "=== готово"
} >> "$LOG" 2>&1

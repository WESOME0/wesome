#!/usr/bin/env bash
# Установка бота Yildiz Chemicals на сервер Ubuntu одной командой:
#   curl -fsSL https://raw.githubusercontent.com/wesome0/wesome/claude/clever-meitner-z6d9fb/deploy/install.sh | sudo bash
# Повторный запуск безопасен: обновляет код и перезапускает бота, настройки и данные не трогает.
set -euo pipefail

REPO=https://github.com/wesome0/wesome.git
BRANCH=claude/clever-meitner-z6d9fb
DIR=/opt/yildiz
TUNNEL=yildiz-server

say() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
ask() { local v; read -r -p "$1: " v </dev/tty; printf '%s' "$v"; }

[ "$(id -u)" = 0 ] || { echo "Запустите от root (sudo)"; exit 1; }

# На маленьких серверах (меньше 2 ГБ памяти) сборка может не поместиться в память — добавляем подкачку 2 ГБ
MEM_MB=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$MEM_MB" -lt 1900 ] && ! swapon --show | grep -q .; then
  say "Памяти ${MEM_MB} МБ — включаю файл подкачки 2 ГБ"
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

say "1/6 Устанавливаю Docker и git"
if ! command -v docker >/dev/null; then
  apt-get update -qq && apt-get install -y -qq ca-certificates curl git >/dev/null
  curl -fsSL https://get.docker.com | sh >/dev/null
fi
command -v git >/dev/null || apt-get install -y -qq git >/dev/null

say "2/6 Устанавливаю Cloudflare Tunnel"
if ! command -v cloudflared >/dev/null; then
  mkdir -p --mode=0755 /usr/share/keyrings
  curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg -o /usr/share/keyrings/cloudflare-main.gpg
  echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" \
    > /etc/apt/sources.list.d/cloudflared.list
  apt-get update -qq && apt-get install -y -qq cloudflared >/dev/null
fi

say "3/6 Скачиваю бота с GitHub"
if [ -d "$DIR/.git" ]; then
  git -C "$DIR" fetch -q origin "$BRANCH" && git -C "$DIR" reset -q --hard FETCH_HEAD
else
  git clone -q -b "$BRANCH" "$REPO" "$DIR"
fi
mkdir -p "$DIR/data"

say "4/6 Настройки"
ENV="$DIR/.env"
if [ ! -f "$ENV" ]; then
  echo "Токен и ID вводятся здесь, на сервере. В чат их не присылайте."
  while true; do
    BOT_TOKEN=$(ask "Токен бота от @BotFather" | tr -d '[:space:]')
    if curl -fsS "https://api.telegram.org/bot${BOT_TOKEN}/getMe" >/dev/null 2>&1; then echo "Токен верный."; break; fi
    echo "Токен неверный или вставился не полностью. Скопируйте его в @BotFather ещё раз."
  done
  OWNER_ID=$(ask "Ваш Telegram ID (только цифры)")
  MANAGERS=$(ask "ID группы менеджеров (число с минусом)")
  HOST=$(ask "Адрес бота [bot.yildizchemicals.com]"); HOST=${HOST:-bot.yildizchemicals.com}
  umask 077
  cat > "$ENV" <<CONF
BOT_TOKEN=$BOT_TOKEN
OWNER_ID=$OWNER_ID
MANAGERS_CHAT_ID=$MANAGERS
PUBLIC_HOSTNAME=$HOST
WEBAPP_URL=https://$HOST
CONF
fi
HOST=$(grep -E '^PUBLIC_HOSTNAME=' "$ENV" | cut -d= -f2-)

say "5/6 Подключаю адрес https://$HOST через Cloudflare"
if [ ! -f /root/.cloudflared/cert.pem ]; then
  echo "Сейчас появится ссылка. Откройте её в браузере на компьютере,"
  echo "войдите в Cloudflare, выберите домен и нажмите Authorize."
  cloudflared tunnel login
fi
cloudflared tunnel list --name "$TUNNEL" 2>/dev/null | grep -q "$TUNNEL" || cloudflared tunnel create "$TUNNEL"
TID=$(cloudflared tunnel list --name "$TUNNEL" -o json | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['id'])")
cloudflared tunnel route dns -f "$TUNNEL" "$HOST"
mkdir -p /etc/cloudflared
cp "/root/.cloudflared/$TID.json" /etc/cloudflared/
cat > /etc/cloudflared/config.yml <<CONF
tunnel: $TID
credentials-file: /etc/cloudflared/$TID.json
ingress:
  - hostname: $HOST
    service: http://127.0.0.1:8000
  - service: http_status:404
CONF
if [ ! -f /etc/systemd/system/cloudflared.service ] && ! systemctl list-unit-files | grep -q '^cloudflared.service'; then cloudflared service install; fi
systemctl restart cloudflared

say "6/6 Собираю и запускаю бота (первый раз 2–4 минуты)"
cd "$DIR"
docker compose up -d --build app
bash "$DIR/deploy/autoupdate.sh" install  # дальше бот обновляется сам с GitHub

OK=0
for i in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then OK=1; break; fi
  sleep 2
done
if [ "$OK" = 1 ]; then
  say "Готово! Бот работает: https://$HOST"
  echo "Обновления ставятся сами (раз в 2 минуты). Журнал: tail /var/log/yildiz-update.log"
  echo "Логи бота:            docker compose -f $DIR/docker-compose.yml logs -f app"
else
  echo "Бот не ответил. Логи:"; docker compose logs --tail 50 app; exit 1
fi

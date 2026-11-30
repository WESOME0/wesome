@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Yildiz Chemicals bot
echo.
echo ===== Yildiz Chemicals: запуск бота и мини-приложения =====
echo.

rem ---- 1. Программы: Python, Node.js, Cloudflare Tunnel ----
set NEED_RESTART=0
python --version >nul 2>nul || (
  echo Устанавливаю Python...
  winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
  set NEED_RESTART=1
)
node --version >nul 2>nul || (
  echo Устанавливаю Node.js...
  winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
  set NEED_RESTART=1
)
where cloudflared >nul 2>nul || (
  echo Устанавливаю Cloudflare Tunnel...
  winget install -e --id Cloudflare.cloudflared --accept-source-agreements --accept-package-agreements
  set NEED_RESTART=1
)
if "%NEED_RESTART%"=="1" (
  echo.
  echo Программы установлены. Закройте это окно и запустите start.bat ещё раз.
  pause
  exit /b
)

rem ---- 2. Сборка мини-приложения (только первый раз) ----
if not exist webapp\dist\index.html (
  echo Собираю мини-приложение, это займёт 1-2 минуты...
  pushd webapp
  call npm install --no-audit --no-fund || goto :fail
  call npm run build || goto :fail
  popd
)

rem ---- 3. Python-окружение (только первый раз) ----
if not exist backend\.venv\installed.txt (
  echo Устанавливаю библиотеки Python...
  python -m venv backend\.venv || goto :fail
  backend\.venv\Scripts\python -m pip install -q -r backend\requirements.txt || goto :fail
  echo ok> backend\.venv\installed.txt
)

rem ---- 4. Настройки ----
if not exist backend\.env type nul > backend\.env
findstr /b "BOT_TOKEN=" backend\.env >nul || (
  echo.
  set /p TOKEN="Вставьте токен бота от @BotFather и нажмите Enter: "
  call echo BOT_TOKEN=%%TOKEN%%>> backend\.env
)
findstr /b "OWNER_ID=" backend\.env >nul || (
  echo.
  echo Ваш Telegram ID: после запуска напишите боту /id. Если пока не знаете, просто нажмите Enter.
  set /p OWNER="OWNER_ID: "
  call :addline OWNER_ID %%OWNER%%
)
findstr /b "MANAGERS_CHAT_ID=" backend\.env >nul || (
  echo.
  echo ID группы менеджеров: напишите /id в группе ^(число с минусом^). Если пока не знаете, нажмите Enter.
  set /p GROUP="MANAGERS_CHAT_ID: "
  call :addline MANAGERS_CHAT_ID %%GROUP%%
)

rem ---- 5. Временный HTTPS-адрес для мини-приложения ----
taskkill /im cloudflared.exe /f >nul 2>nul
del tunnel.log >nul 2>nul
echo.
echo Получаю HTTPS-адрес для мини-приложения...
start "tunnel" /min cloudflared tunnel --no-autoupdate --url http://localhost:8000 --logfile "%~dp0tunnel.log"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$u=$null; for($i=0; $i -lt 60 -and -not $u; $i++){ Start-Sleep 1; if(Test-Path 'tunnel.log'){ $m = Select-String -Path 'tunnel.log' -Pattern 'https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com' | Select-Object -First 1; if($m){ $u = $m.Matches[0].Value } } }; if(-not $u){ Write-Host 'Не удалось получить адрес. Каталог в боте не откроется, но бот будет работать.'; exit 0 }; $f='backend\.env'; $c=@(Get-Content $f | Where-Object { $_ -notmatch '^WEBAPP_URL=' }); $c += ('WEBAPP_URL=' + $u); Set-Content -Path $f -Value $c -Encoding ascii; Write-Host ('Адрес мини-приложения: ' + $u)"

rem ---- 6. Запуск ----
echo.
echo Бот запущен. Не закрывайте это окно: пока оно открыто, бот работает.
echo Остановить: Ctrl+C или закрыть окно.
echo.
cd backend
.venv\Scripts\python -m uvicorn app.main:app --port 8000
goto :eof

:addline
if not "%~2"=="" echo %1=%2>> backend\.env
goto :eof

:fail
echo.
echo Произошла ошибка. Сделайте скриншот этого окна и пришлите в чат.
pause

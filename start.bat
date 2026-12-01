@echo off
chcp 65001 >nul
rem Запускаемся из временной копии: так автообновление может заменить и сам start.bat
if /i not "%~1"=="__run" (
  copy /y "%~f0" "%TEMP%\yildiz-start.bat" >nul
  "%TEMP%\yildiz-start.bat" __run "%~dp0."
  exit /b
)
cd /d "%~2"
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
git --version >nul 2>nul || (
  echo Устанавливаю Git ^(нужен для автообновления^)...
  winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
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

rem ---- 1b. Автообновление с GitHub ----
if not exist .git (
  git init -q
  git remote add origin https://github.com/wesome0/wesome.git
)
echo Проверяю обновления...
git fetch -q origin claude/clever-meitner-z6d9fb && git reset -q --hard FETCH_HEAD && (
  echo Установлена последняя версия.
) || (
  echo Не удалось проверить обновления, запускаю текущую версию.
)

rem Если обновился сам start.bat — запускаем уже новую версию
fc /b "%~f0" start.bat >nul 2>nul || (
  echo Скрипт обновился, перезапускаю новую версию...
  "%CD%\start.bat"
)

rem ---- 2. Сборка мини-приложения (при каждом запуске, чтобы подхватить обновления) ----
echo Собираю мини-приложение...
pushd webapp
call npm install --no-audit --no-fund --loglevel=error || goto :fail
call npm run build || goto :fail
popd

rem ---- 3. Python-окружение (только первый раз) ----
if not exist backend\.venv\Scripts\python.exe (
  echo Устанавливаю библиотеки Python...
  python -m venv backend\.venv || goto :fail
)
backend\.venv\Scripts\python -m pip install -q --disable-pip-version-check -r backend\requirements.txt || goto :fail

rem ---- 4. Настройки ----
if not exist backend\.env type nul > backend\.env
findstr /b "BOT_TOKEN=" backend\.env >nul || (
  echo.
  set /p TOKEN="Вставьте токен бота от @BotFather и нажмите Enter: "
  call echo BOT_TOKEN=%%TOKEN%%>> backend\.env
)
powershell -NoProfile -Command "$c = @(Get-Content 'backend\.env' | Where-Object { -not ($_ -match '^(OWNER_ID|MANAGERS_CHAT_ID)=' -and $_ -notmatch '^(OWNER_ID|MANAGERS_CHAT_ID)=-?[0-9]+$') }); Set-Content -Path 'backend\.env' -Value $c -Encoding ascii"
findstr /b "OWNER_ID=" backend\.env >nul || (
  echo.
  echo Ваш Telegram ID ^(только цифры, не @имя^): после запуска напишите боту /id. Если пока не знаете, нажмите Enter.
  set /p OWNER="OWNER_ID: "
  call :addline OWNER_ID %%OWNER%%
)
findstr /b "MANAGERS_CHAT_ID=" backend\.env >nul || (
  echo.
  echo ID группы менеджеров ^(число с минусом, не ссылка^): напишите /id в группе. Если пока не знаете, нажмите Enter.
  set /p GROUP="MANAGERS_CHAT_ID: "
  call :addline MANAGERS_CHAT_ID %%GROUP%%
)

rem ---- 4b. Проверка токена ----
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t = (Get-Content 'backend\.env' | Where-Object { $_ -match '^BOT_TOKEN=' } | Select-Object -First 1) -replace '^BOT_TOKEN=',''; $t = $t.Trim(); try { $r = Invoke-RestMethod ('https://api.telegram.org/bot' + $t + '/getMe') -TimeoutSec 20; Write-Host ('Токен верный, бот: @' + $r.result.username); exit 0 } catch { if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 401 -or $t -notmatch '^[0-9]+:[A-Za-z0-9_-]+$') { exit 2 } else { Write-Host 'Не удалось проверить токен (нет связи с Telegram?), пробую запустить.'; exit 0 } }"
if errorlevel 2 (
  echo.
  echo ТОКЕН НЕВЕРНЫЙ. Скопируйте токен в @BotFather ещё раз ^(/mybots - бот - API Token^).
  powershell -NoProfile -Command "Set-Content -Path 'backend\.env' -Value @(Get-Content 'backend\.env' | Where-Object { $_ -notmatch '^BOT_TOKEN=' }) -Encoding ascii"
  echo Запустите start.bat снова и вставьте токен.
  pause
  exit /b
)

rem ---- 5. HTTPS-адрес для мини-приложения ----
taskkill /im cloudflared.exe /f >nul 2>nul
rem Закрыть предыдущий запуск бота, если он ещё держит порт 8000
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:":8000 .*LISTENING"') do taskkill /pid %%p /f >nul 2>nul
del tunnel.log >nul 2>nul
rem Если в backend\.env указан PUBLIC_HOSTNAME (ваш домен в Cloudflare) — постоянный адрес
set "PUBLIC_HOST="
for /f "tokens=1,* delims==" %%a in ('findstr /b "PUBLIC_HOSTNAME=" backend\.env') do set "PUBLIC_HOST=%%b"
if defined PUBLIC_HOST goto :named_tunnel

rem Иначе — временный адрес *.trycloudflare.com (меняется при каждом запуске)
echo.
echo Получаю HTTPS-адрес для мини-приложения...
start "tunnel" /min cloudflared tunnel --no-autoupdate --metrics 127.0.0.1:45678 --url http://localhost:8000 --logfile "%~dp0tunnel.log"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$u=$null; for($i=0; $i -lt 60 -and -not $u; $i++){ Start-Sleep 1; try { $q = Invoke-RestMethod 'http://127.0.0.1:45678/quicktunnel' -TimeoutSec 2; if($q.hostname){ $u = 'https://' + $q.hostname } } catch {}; if(-not $u -and (Test-Path 'tunnel.log')){ $txt = Get-Content 'tunnel.log' -Raw -ErrorAction SilentlyContinue; if($txt -match 'https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com'){ $u = $Matches[0] } } }; if(-not $u){ Write-Host 'Не удалось получить адрес. Каталог в боте не откроется, но бот будет работать.'; exit 0 }; $f='backend\.env'; $c=@(Get-Content $f | Where-Object { $_ -notmatch '^WEBAPP_URL=' }); $c += ('WEBAPP_URL=' + $u); Set-Content -Path $f -Value $c -Encoding ascii; Write-Host ('Адрес мини-приложения: ' + $u); Write-Host 'Жду, пока адрес начнёт открываться...'; $h = ([Uri]$u).Host; $ok = $false; for($j=0; $j -lt 45 -and -not $ok; $j++){ try { [void][System.Net.Dns]::GetHostAddresses($h); $ok = $true } catch { Start-Sleep 2 } }; if($ok){ Write-Host 'Адрес доступен.' } else { Write-Host 'Адрес пока не открывается. Если каталог не загрузится, подождите минуту или смените DNS на 1.1.1.1.' }"

goto :run_bot

:named_tunnel
echo.
echo Постоянный адрес: https://%PUBLIC_HOST%
if not exist "%USERPROFILE%\.cloudflared\cert.pem" (
  echo.
  echo ПЕРВЫЙ РАЗ: откроется браузер. Войдите в Cloudflare, выберите ваш домен и нажмите Authorize.
  cloudflared tunnel login || goto :fail
)
cloudflared tunnel list --name yildiz-bot 2>nul | findstr /c:"yildiz-bot" >nul || (
  cloudflared tunnel create yildiz-bot || goto :fail
)
cloudflared tunnel route dns -f yildiz-bot %PUBLIC_HOST% || goto :fail
powershell -NoProfile -Command "$f='backend\.env'; $c=@(Get-Content $f | Where-Object { $_ -notmatch '^WEBAPP_URL=' }); $c += 'WEBAPP_URL=https://%PUBLIC_HOST%'; Set-Content -Path $f -Value $c -Encoding ascii"
start "tunnel" /min cloudflared tunnel --no-autoupdate --url http://localhost:8000 run yildiz-bot

:run_bot
rem ---- 6. Запуск ----
echo.
echo Бот запущен. Не закрывайте это окно: пока оно открыто, бот работает.
echo Остановить: Ctrl+C или закрыть окно.
echo.
cd backend
.venv\Scripts\python -m uvicorn app.main:app --port 8000
echo.
echo Бот остановился. Если выше есть ошибка, сделайте скриншот этого окна и пришлите в чат.
pause
goto :eof

:addline
if "%~2"=="" goto :eof
echo %~2| findstr /r "^-*[0-9][0-9]*$" >nul || (
  echo Это не число, пропускаю. Узнайте ID командой /id.
  goto :eof
)
echo %1=%~2>> backend\.env
goto :eof

:fail
echo.
echo Произошла ошибка. Сделайте скриншот этого окна и пришлите в чат.
pause

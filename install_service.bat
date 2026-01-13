@echo off
setlocal enabledelayedexpansion

echo 🚀 Установка Polymarket Pump Tracker как службы Windows
echo ===============================================

REM Проверка прав администратора
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Требуются права администратора для установки службы
    echo Пожалуйста, запустите эту командную строку от имени администратора
    exit /b 1
)

REM Пути к файлам
set APP_PATH=%~dp0PolymarketPumpTracker.exe
set SERVICE_NAME=PolymarketPumpTracker
set DISPLAY_NAME=Polymarket Pump Tracker
set DESCRIPTION="Отслеживает пампы на Polymarket и отправляет уведомления в Telegram"

echo 🔍 Проверка существования исполняемого файла...
if not exist "%APP_PATH%" (
    echo ❌ Исполняемый файл не найден: %APP_PATH%
    exit /b 1
)

echo 📋 Установка службы...
sc create %SERVICE_NAME% binPath= "\"%APP_PATH%\" --service" DisplayName= "%DISPLAY_NAME%" start= auto
if %errorlevel% neq 0 (
    echo ❌ Ошибка создания службы
    exit /b 1
)

echo 🏷️  Настройка описания службы...
sc description %SERVICE_NAME% %DESCRIPTION%
if %errorlevel% neq 0 (
    echo ⚠️  Не удалось установить описание службы
)

echo ⚙️  Запуск службы...
sc start %SERVICE_NAME%
if %errorlevel% neq 0 (
    echo ⚠️  Не удалось запустить службу. Попытка перезапуска...
    sc stop %SERVICE_NAME%
    timeout /t 2 /nobreak >nul
    sc start %SERVICE_NAME%
)

echo 📊 Проверка состояния службы...
sc query %SERVICE_NAME%
if %errorlevel% neq 0 (
    echo ❌ Служба не запустилась. Проверьте журналы приложения.
    exit /b 1
)

echo ===============================================
echo ✅ Служба успешно установлена и запущена!
echo 📂 Имя службы: %SERVICE_NAME%
echo 📋 Отображаемое имя: %DISPLAY_NAME%
echo 🔄 Статус: Запущена
echo ===============================================

endlocal
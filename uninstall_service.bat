@echo off
setlocal enabledelayedexpansion

echo 🗑️  Удаление службы Polymarket Pump Tracker
echo ===============================================

REM Проверка прав администратора
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Требуются права администратора для удаления службы
    echo Пожалуйста, запустите эту командную строку от имени администратора
    exit /b 1
)

set SERVICE_NAME=PolymarketPumpTracker

echo 🔍 Проверка состояния службы...
sc query %SERVICE_NAME% >nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️  Служба %SERVICE_NAME% не установлена
    exit /b 0
)

echo 🛑 Остановка службы...
sc stop %SERVICE_NAME%
timeout /t 3 /nobreak >nul

echo 🗑️  Удаление службы...
sc delete %SERVICE_NAME%
if %errorlevel% neq 0 (
    echo ❌ Ошибка удаления службы
    exit /b 1
)

echo ===============================================
echo ✅ Служба успешно удалена!
echo 📂 Имя службы: %SERVICE_NAME%
echo ===============================================

endlocal
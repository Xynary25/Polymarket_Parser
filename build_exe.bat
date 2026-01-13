@echo off
setlocal enabledelayedexpansion

echo 🚀 Сборка Polymarket Pump Tracker в EXE файл
echo ===============================================

REM Установка зависимостей
echo 🔧 Установка зависимостей...
pip install -r requirements.txt --upgrade
if %errorlevel% neq 0 (
    echo ❌ Ошибка установки зависимостей
    exit /b 1
)

REM Создание спецификации для PyInstaller
echo 📝 Создание spec-файла...
pyi-makespec ^
    --name "PolymarketPumpTracker" ^
    --windowed ^
    --add-data "gui;gui" ^
    --add-data "core;core" ^
    --add-data "storage;storage" ^
    --add-data "utils;utils" ^
    --add-data "config.py;." ^
    --add-data ".env.example;." ^
    --icon=assets/icon.ico ^
    --distpath dist ^
    --workpath build ^
    main.py

if %errorlevel% neq 0 (
    echo ❌ Ошибка создания spec-файла
    exit /b 1
)

REM Добавление дополнительных данных в spec файл
echo 🛠️  Дополнение spec-файла...
(
    echo a.datas += [
    echo     ^( 'config/settings.json', 'config/settings.json', 'DATA'^),
    echo     ^( 'logs/app.log', 'logs/app.log', 'DATA'^),
    echo     ^( 'data/polymarket.db', 'data/polymarket.db', 'DATA'^),
    echo     ^( 'assets/icon.ico', 'assets/icon.ico', 'DATA'^),
    echo     ^( 'assets/splash.png', 'assets/splash.png', 'DATA'^)
    echo ]
) >> PolymarketPumpTracker.spec

REM Сборка приложения
echo ⚙️  Сборка приложения...
pyinstaller PolymarketPumpTracker.spec --clean
if %errorlevel% neq 0 (
    echo ❌ Ошибка сборки приложения
    exit /b 1
)

REM Копирование дополнительных файлов
echo 📁 Копирование дополнительных файлов...
xcopy /E /I /Y "gui" "dist\PolymarketPumpTracker\gui"
xcopy /E /I /Y "core" "dist\PolymarketPumpTracker\core"
xcopy /E /I /Y "storage" "dist\PolymarketPumpTracker\storage"
xcopy /E /I /Y "utils" "dist\PolymarketPumpTracker\utils"
xcopy /Y "config.py" "dist\PolymarketPumpTracker\"
xcopy /Y ".env.example" "dist\PolymarketPumpTracker\.env"
xcopy /Y "assets\*" "dist\PolymarketPumpTracker\assets\"

REM Создание установщика (опционально)
if exist "Inno Setup Compiler.exe" (
    echo 📦 Создание установщика...
    "Inno Setup Compiler.exe" installer.iss
)

echo ===============================================
echo ✅ Сборка успешно завершена!
echo 📂 Исполняемый файл находится в: dist\PolymarketPumpTracker\PolymarketPumpTracker.exe
echo ===============================================

endlocal@echo off
setlocal enabledelayedexpansion

echo 🚀 Сборка Polymarket Pump Tracker в EXE файл
echo ===============================================

REM Установка зависимостей
echo 🔧 Установка зависимостей...
pip install -r requirements.txt --upgrade
if %errorlevel% neq 0 (
    echo ❌ Ошибка установки зависимостей
    exit /b 1
)

REM Создание спецификации для PyInstaller
echo 📝 Создание spec-файла...
pyi-makespec ^
    --name "PolymarketPumpTracker" ^
    --windowed ^
    --add-data "gui;gui" ^
    --add-data "core;core" ^
    --add-data "storage;storage" ^
    --add-data "utils;utils" ^
    --add-data "config.py;." ^
    --add-data ".env.example;." ^
    --icon=assets/icon.ico ^
    --distpath dist ^
    --workpath build ^
    main.py

if %errorlevel% neq 0 (
    echo ❌ Ошибка создания spec-файла
    exit /b 1
)

REM Добавление дополнительных данных в spec файл
echo 🛠️  Дополнение spec-файла...
(
    echo a.datas += [
    echo     ^( 'config/settings.json', 'config/settings.json', 'DATA'^),
    echo     ^( 'logs/app.log', 'logs/app.log', 'DATA'^),
    echo     ^( 'data/polymarket.db', 'data/polymarket.db', 'DATA'^),
    echo     ^( 'assets/icon.ico', 'assets/icon.ico', 'DATA'^),
    echo     ^( 'assets/splash.png', 'assets/splash.png', 'DATA'^)
    echo ]
) >> PolymarketPumpTracker.spec

REM Сборка приложения
echo ⚙️  Сборка приложения...
pyinstaller PolymarketPumpTracker.spec --clean
if %errorlevel% neq 0 (
    echo ❌ Ошибка сборки приложения
    exit /b 1
)

REM Копирование дополнительных файлов
echo 📁 Копирование дополнительных файлов...
xcopy /E /I /Y "gui" "dist\PolymarketPumpTracker\gui"
xcopy /E /I /Y "core" "dist\PolymarketPumpTracker\core"
xcopy /E /I /Y "storage" "dist\PolymarketPumpTracker\storage"
xcopy /E /I /Y "utils" "dist\PolymarketPumpTracker\utils"
xcopy /Y "config.py" "dist\PolymarketPumpTracker\"
xcopy /Y ".env.example" "dist\PolymarketPumpTracker\.env"
xcopy /Y "assets\*" "dist\PolymarketPumpTracker\assets\"

REM Создание установщика (опционально)
if exist "Inno Setup Compiler.exe" (
    echo 📦 Создание установщика...
    "Inno Setup Compiler.exe" installer.iss
)

echo ===============================================
echo ✅ Сборка успешно завершена!
echo 📂 Исполняемый файл находится в: dist\PolymarketPumpTracker\PolymarketPumpTracker.exe
echo ===============================================

endlocal
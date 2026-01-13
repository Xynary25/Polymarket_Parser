import sys
import os
import time
import threading
import signal
import platform
from config import config
from gui.main_window import start_gui
from core.api_client import PolymarketAPIClient
from utils.logger import setup_logger
from utils.config_manager import ConfigManager
from utils.service_installer import ServiceInstaller

# Настройка путей
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

# Создание необходимых директорий
directories = ["data", "logs", "screenshots", "config", "assets"]
for directory in directories:
    os.makedirs(directory, exist_ok=True)

logger = setup_logger()


def check_environment():
    """Проверка окружения перед запуском"""
    logger.info("🔍 Проверка окружения...")

    # Проверка Python версии
    python_version = sys.version_info
    if python_version < (3, 8):
        logger.error("❌ Требуется Python 3.8 или выше")
        sys.exit(1)

    # Проверка операционной системы
    os_name = platform.system()
    logger.info(f"💻 Операционная система: {os_name} {platform.release()}")

    if os_name not in ["Windows", "Linux", "Darwin"]:
        logger.warning(f"⚠️  Неподдерживаемая ОС: {os_name}")

    # Проверка .env файла
    env_path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(env_path):
        logger.warning("⚠️  Файл .env не найден. Создание шаблона...")
        with open(env_path, "w", encoding="utf-8") as f:
            f.write("# Telegram настройки\n")
            f.write("TELEGRAM_BOT_TOKEN=\n")
            f.write("TELEGRAM_CHAT_ID=\n")

    # Загрузка конфигурации
    config_manager = ConfigManager()
    config_manager.load_config()

    logger.info("✅ Окружение проверено")


def test_api_connection():
    """Тест подключения к API"""
    logger.info("🌐 Тестирование подключения к Polymarket API...")
    try:
        api_client = PolymarketAPIClient()
        if api_client.test_connection():
            logger.info("✅ Polymarket API доступен")
            return True
        else:
            logger.warning("⚠️  Polymarket API недоступен, но продолжаем работу")
            return False
    except Exception as e:
        logger.error(f"❌ Ошибка подключения к API: {str(e)}")
        return False


def install_service():
    """Установка приложения как службы"""
    logger.info("🔧 Установка приложения как службы...")
    try:
        service_installer = ServiceInstaller()
        if service_installer.install():
            logger.info("✅ Служба успешно установлена")
            return True
        else:
            logger.error("❌ Ошибка установки службы")
            return False
    except Exception as e:
        logger.error(f"❌ Ошибка установки службы: {str(e)}")
        return False


def run_as_service():
    """Запуск приложения как службы"""
    logger.info("⚙️  Запуск приложения как службы...")

    from core.analyzer import PumpAnalyzer
    from core.notifier import Notifier

    api_client = PolymarketAPIClient()
    analyzer = PumpAnalyzer()
    notifier = Notifier()

    last_analysis_time = 0

    def signal_handler(signum, frame):
        logger.info("🛑 Получен сигнал завершения, останавливаем службу...")
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    logger.info("✅ Служба запущена и работает в фоновом режиме")

    while True:
        try:
            # Получение рынков
            markets = api_client.get_all_markets(max_pages=3)

            if markets:
                current_time = time.time()
                if current_time - last_analysis_time >= config.ANALYSIS_INTERVAL:
                    alerts = analyzer.run_analysis_cycle(markets)
                    if alerts:
                        notifier.send_telegram(alerts)
                    last_analysis_time = current_time

            # Отправка heartbeat в Telegram каждые 30 минут
            if int(time.time()) % 1800 == 0:
                notifier.send_heartbeat()

            time.sleep(config.PARSE_INTERVAL)

        except Exception as e:
            logger.error(f"❌ Ошибка в службе: {str(e)}")
            time.sleep(60)  # Пауза при ошибке


def main():
    """Основная функция запуска"""
    start_time = time.time()
    logger.info("=" * 60)
    logger.info("🚀 Polymarket Pump Tracker - ЗАПУСК ПРИЛОЖЕНИЯ")
    logger.info(f"🐍 Python версия: {sys.version.split()[0]}")
    logger.info(f"📁 Базовая директория: {BASE_DIR}")
    logger.info(f"⏰ Время запуска: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # Проверка окружения
    check_environment()

    # Тест API
    test_api_connection()

    # Режим запуска
    if "--service" in sys.argv:
        run_as_service()
    elif "--install-service" in sys.argv:
        install_service()
    else:
        logger.info("🎨 Запуск графического интерфейса...")
        start_gui()

    logger.info(f"⏱️  Время работы приложения: {time.time() - start_time:.2f} секунд")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
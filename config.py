import os
from datetime import timedelta
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv(override=True)


class Config:
    # API Endpoints
    GAMMA_API_BASE = "https://gamma-api.polymarket.com"
    CLOB_API_BASE = "https://clob.polymarket.com"

    # Настройки запросов
    API_TIMEOUT = 30
    MAX_RETRIES = 3
    RATE_LIMIT_DELAY = 1.5

    # Фильтры рынков
    CATEGORIES = ["Geopolitics", "Crypto"]
    GEO_POLITICAL_KEYWORDS = [
        "geopolitical", "geopolitics", "war", "conflict", "election",
        "president", "policy", "government", "military", "sanction",
        "china", "russia", "ukraine", "middle east", "iran", "israel",
        "nato", "diplomat", "embargo", "supreme leader", "khamenei"
    ]
    CRYPTO_KEYWORDS = [
        "crypto", "bitcoin", "btc", "ethereum", "eth",
        "cryptocurrency", "blockchain", "defi", "nft", "tether",
        "insolvent", "stablecoin"
    ]

    # Минимальные параметры рынка
    MINIMUM_VOLUME = 1000  # $1000
    MINIMUM_LIQUIDITY = 500  # $500

    # Параметры анализа
    TIMEFRAMES = {
        "1m": timedelta(minutes=1),
        "5m": timedelta(minutes=5),
        "1h": timedelta(hours=1),
        "24h": timedelta(hours=24)
    }
    PRICE_THRESHOLDS = {
        "20п": 0.20,  # 20 пунктов
        "30п": 0.30,  # 30 пунктов
        "50п": 0.50  # 50 пунктов
    }

    # Пути и интервалы
    DB_PATH = "data/polymarket.db"
    LOG_FILE = "logs/app.log"
    PARSE_INTERVAL = 30  # секунд
    ANALYSIS_INTERVAL = 300  # 5 минут

    # Ограничения
    MAX_MARKETS_PER_REQUEST = 50
    MAX_PUMPS_PER_NOTIFICATION = 10

    # Цвета для интерфейса
    COLORS = {
        "HEADER": "#2d2d2d",
        "BACKGROUND": "#1e1e1e",
        "FOREGROUND": "#ffffff",
        "ACCENT": "#4a86e8",
        "DANGER": "#e84a4a",
        "WARNING": "#ffcc00",
        "SUCCESS": "#33cc33",
        "20%": "#ffcc00",
        "30%": "#33cc33",
        "50%": "#ff3333",
        "GEO": "#00bfff",
        "CRYPTO": "#ffd700"
    }

    # Telegram настройки
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    # Сервисные настройки
    SERVICE_NAME = "PolymarketPumpTracker"
    SERVICE_DISPLAY_NAME = "Polymarket Pump Tracker"
    SERVICE_DESCRIPTION = "Отслеживает пампы на Polymarket и отправляет уведомления в Telegram"

    @classmethod
    def get_config(cls):
        # Очистка токенов от лишних символов
        cls.TELEGRAM_BOT_TOKEN = cls.TELEGRAM_BOT_TOKEN.strip('"').strip("'").strip()
        cls.TELEGRAM_CHAT_ID = cls.TELEGRAM_CHAT_ID.strip('"').strip("'").strip()
        return cls


# Экземпляр конфигурации
config = Config.get_config()
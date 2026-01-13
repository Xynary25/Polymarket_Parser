import sqlite3
import os
import time
from datetime import datetime, timedelta
from typing import List, Optional
from config import config
from storage.models import PriceHistory, Market
from utils.logger import setup_logger

logger = setup_logger()


class Database:
    def __init__(self):
        os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
        self.conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
        self._create_tables()

    def _create_tables(self):
        """Создание таблиц базы данных"""
        cursor = self.conn.cursor()

        # Таблица рынков
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS markets (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            end_date TEXT,
            volume REAL,
            liquidity REAL,
            url TEXT NOT NULL,
            image_url TEXT,
            last_price REAL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')

        # Таблица истории цен
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id TEXT NOT NULL,
            price REAL NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(market_id) REFERENCES markets(id)
        )
        ''')

        # Таблица алертов
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id TEXT NOT NULL,
            delta_percent REAL NOT NULL,
            timeframe TEXT NOT NULL,
            trigger_level TEXT NOT NULL,
            screenshot_path TEXT,
            analysis_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            start_price REAL,
            end_price REAL,
            graph_analysis TEXT,
            FOREIGN KEY(market_id) REFERENCES markets(id)
        )
        ''')

        # Индексы для ускорения запросов
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_market_time ON price_history(market_id, timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON price_history(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_alert_time ON alerts(analysis_time)')

        self.conn.commit()
        logger.info("✅ Таблицы базы данных созданы или существуют")

    def save_market(self, market: Market):
        """Сохранение или обновление данных рынка"""
        cursor = self.conn.cursor()
        cursor.execute('''
        INSERT OR REPLACE INTO markets (
            id, title, category, description, end_date, volume, liquidity, url, image_url, last_price, last_update
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            market.id,
            market.title,
            market.category,
            market.description,
            market.end_date,
            market.volume,
            market.liquidity,
            market.url,
            market.image_url,
            market.last_price,
            datetime.now().isoformat()
        ))
        self.conn.commit()

    def save_price_history(self, history_item: PriceHistory):
        """Сохранение истории цен"""
        cursor = self.conn.cursor()
        cursor.execute('''
        INSERT INTO price_history (market_id, price, timestamp)
        VALUES (?, ?, ?)
        ''', (history_item.market_id, history_item.price, datetime.fromtimestamp(history_item.timestamp).isoformat()))
        self.conn.commit()

    def get_price_history(self, market_id: str, timeframe: timedelta) -> List[PriceHistory]:
        """Получение истории цен из БД"""
        cursor = self.conn.cursor()
        since = datetime.now() - timeframe

        cursor.execute('''
        SELECT price, timestamp 
        FROM price_history 
        WHERE market_id = ? AND timestamp >= ?
        ORDER BY timestamp ASC
        ''', (market_id, since.isoformat()))

        results = []
        for row in cursor.fetchall():
            price, timestamp_str = row
            timestamp = datetime.fromisoformat(timestamp_str).timestamp()
            results.append(PriceHistory(
                market_id=market_id,
                price=price,
                timestamp=timestamp
            ))

        return results

    def cleanup_old_data(self):
        """Очистка старых данных (старше 24 часов)"""
        cursor = self.conn.cursor()
        cutoff = datetime.now() - timedelta(hours=24)

        cursor.execute('''
        DELETE FROM price_history WHERE timestamp < ?
        ''', (cutoff.isoformat(),))

        deleted_count = cursor.rowcount
        self.conn.commit()

        if deleted_count > 0:
            logger.info(f"🧹 Очищено {deleted_count} старых записей из базы данных")

    def close(self):
        """Закрытие соединения с БД"""
        self.conn.close()
        logger.info("✅ База данных закрыта")
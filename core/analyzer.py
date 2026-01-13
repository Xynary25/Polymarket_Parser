import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from config import config
from storage.database import Database
from storage.models import Market, PumpAlert, PriceHistory
from utils.logger import setup_logger
from utils.screenshot import download_image

logger = setup_logger()


class PumpAnalyzer:
    def __init__(self):
        self.db = Database()
        self.price_history = {}  # кэш цен в памяти

    def track_market(self, market: Market):
        """Сохранение текущей цены рынка"""
        current_price = market.last_price
        timestamp = time.time()

        # Добавление в кэш
        if market.id not in self.price_history:
            self.price_history[market.id] = []

        # Добавляем цену с таймером
        self.price_history[market.id].append(PriceHistory(
            market_id=market.id,
            price=current_price,
            timestamp=timestamp
        ))

        # Очистка старых данных из кэша (старше 24 часов)
        cutoff_time = time.time() - 86400  # 24 часа
        self.price_history[market.id] = [
            item for item in self.price_history[market.id]
            if item.timestamp >= cutoff_time
        ]

        # Сохранение в БД
        self.db.save_price_history(PriceHistory(
            market_id=market.id,
            price=current_price,
            timestamp=timestamp
        ))

    def get_price_history(self, market_id: str, timeframe: timedelta) -> List[PriceHistory]:
        """Получение истории цен за указанный период"""
        cutoff_time = time.time() - timeframe.total_seconds()

        # Сначала ищем в кэше
        if market_id in self.price_history:
            cached_data = [
                item for item in self.price_history[market_id]
                if item.timestamp >= cutoff_time
            ]
            if cached_data:
                return cached_data

        # Если нет в кэше, берем из БД
        return self.db.get_price_history(market_id, timeframe)

    def _analyze_price_graph(self, history: List[PriceHistory]) -> dict:
        """Анализ графика цены для определения характера пампа"""
        if len(history) < 3:
            return {"pattern": "stable", "description": "Недостаточно данных"}

        # Вычисляем изменения
        changes = []
        for i in range(1, len(history)):
            changes.append(history[i].price - history[i - 1].price)

        avg_change = sum(changes) / len(changes) if changes else 0
        std_dev = (sum((x - avg_change) ** 2 for x in changes) / len(changes)) ** 0.5 if changes else 0

        # Определяем тип пампа
        if std_dev > 0.05:
            if avg_change > 0:
                return {"pattern": "sharp_rise", "description": "Резкий взлет"}
            else:
                return {"pattern": "sharp_fall", "description": "Резкое падение"}
        elif avg_change > 0:
            return {"pattern": "gradual_rise", "description": "Постепенный рост"}
        else:
            return {"pattern": "stable", "description": "Стабильная цена"}

    def _check_pump_triggers(self, delta: float) -> List[str]:
        """Проверка триггеров пампа - теперь в пунктах ценового графика"""
        triggers = []
        
        # Преобразуем процентное изменение в пункты (1.0 = 100 пунктов)
        points_change = delta * 100  # 0.20 = 20 пунктов
        
        # Проверяем триггеры в пунктах
        if points_change >= 20:
            triggers.append("20п")
        if points_change >= 30:
            triggers.append("30п")
        if points_change >= 50:
            triggers.append("50п")
            
        return triggers

    def check_pump(self, market: Market) -> List[PumpAlert]:
        """Проверка на памп с несколькими триггерами"""
        alerts = []
        current_price = market.last_price

        # Проверяем каждый таймфрейм
        for timeframe_name, timeframe_delta in config.TIMEFRAMES.items():
            history = self.get_price_history(market.id, timeframe_delta)

            if len(history) < 2:
                continue

            # Сортируем историю по времени
            sorted_history = sorted(history, key=lambda x: x.timestamp)
            first_price = sorted_history[0].price
            last_price = sorted_history[-1].price

            if first_price <= 0:
                continue

            delta = (last_price - first_price) / first_price

            # Проверяем триггеры
            triggers = self._check_pump_triggers(delta)
            if not triggers:
                continue

            # Анализ графика
            graph_analysis = self._analyze_price_graph(sorted_history)

            # Создаем алерты для каждого сработавшего триггера
            for trigger_level in triggers:
                screenshot_path = None
                if market.image_url:
                    try:
                        screenshot_path = download_image(market.image_url, market.id)
                    except Exception as e:
                        logger.warning(f"⚠️ Не удалось скачать скриншот для рынка {market.id}: {str(e)}")

                # Конвертируем проценты в пункты для уведомлений
                delta_points = int(delta * 100)  # 0.20 = 20 пунктов
                
                alert = PumpAlert(
                    market=market,
                    delta_percent=delta * 100,
                    delta_points=delta_points,
                    timeframe=timeframe_name,
                    trigger_level=trigger_level,
                    screenshot_path=screenshot_path,
                    analysis_time=time.time(),
                    start_price=first_price,
                    end_price=last_price,
                    price_history=sorted_history,
                    graph_analysis=graph_analysis
                )
                alerts.append(alert)

        return alerts

    def run_analysis_cycle(self, markets: List[Market]) -> List[PumpAlert]:
        """Полный цикл анализа всех рынков"""
        all_alerts = []
        total_markets = len(markets)

        logger.info(f"🔍 Запуск анализа {total_markets} рынков")

        for i, market in enumerate(markets, 1):
            try:
                # Индикация прогресса
                progress = i / total_markets * 100
                if i % 10 == 0 or i == total_markets:
                    logger.debug(f"📊 Анализ рынка {i}/{total_markets} ({progress:.1f}%): {market.title}")

                # Сохраняем текущую цену
                self.track_market(market)

                # Проверяем на памп
                alerts = self.check_pump(market)
                if alerts:
                    for alert in alerts:
                        logger.warning(
                            f"🚨 ПАМП ОБНАРУЖЕН: {market.title} "
                            f"({alert.trigger_level}) +{alert.delta_points}п ({alert.delta_percent:.1f}%) за {alert.timeframe}"
                        )
                        all_alerts.append(alert)

                # Небольшая задержка между рынками
                time.sleep(0.05)

            except Exception as e:
                logger.error(f"❌ Ошибка анализа рынка {market.id}: {str(e)}")
                continue

        logger.info(f"✅ Анализ завершен. Обнаружено пампов: {len(all_alerts)}")

        # Очистка старых данных из БД
        try:
            self.db.cleanup_old_data()
        except Exception as e:
            logger.error(f"❌ Ошибка очистки данных БД: {str(e)}")

        return all_alerts[:config.MAX_PUMPS_PER_NOTIFICATION]
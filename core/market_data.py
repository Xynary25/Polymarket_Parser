import time
import json
import hashlib
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from config import config
from storage.models import Market, Token, PumpAlert, PriceHistory
from utils.logger import setup_logger

logger = setup_logger()


class MarketDataManager:
    """Менеджер данных рынков с кэшированием и предзагрузкой"""

    def __init__(self):
        self.cache = {}
        self.cache_times = {}
        self.cache_duration = 300  # 5 минут кэширования
        self.market_patterns = {}
        self.volatility_data = {}

    def _generate_cache_key(self, *args):
        """Генерация ключа кэша"""
        key_str = ":".join(str(arg) for arg in args)
        return hashlib.md5(key_str.encode()).hexdigest()

    def _is_cache_valid(self, cache_key):
        """Проверка валидности кэша"""
        if cache_key not in self.cache_times:
            return False

        return time.time() - self.cache_times[cache_key] < self.cache_duration

    def cache_market_data(self, market_id, data):
        """Кэширование данных рынка"""
        cache_key = self._generate_cache_key("market", market_id)
        self.cache[cache_key] = data
        self.cache_times[cache_key] = time.time()

    def get_cached_market_data(self, market_id):
        """Получение кэшированных данных рынка"""
        cache_key = self._generate_cache_key("market", market_id)
        if self._is_cache_valid(cache_key):
            return self.cache.get(cache_key)
        return None

    def analyze_market_volatility(self, market: Market, price_history: List[PriceHistory]) -> Dict:
        """Анализ волатильности рынка"""
        if len(price_history) < 10:
            return {"volatility": 0.0, "risk_level": "low", "description": "Недостаточно данных"}

        # Извлечение цен
        prices = [ph.price for ph in price_history]

        # Расчет волатильности (стандартное отклонение)
        volatility = np.std(prices) / np.mean(prices) if np.mean(prices) > 0 else 0

        # Определение уровня риска
        if volatility < 0.05:
            risk_level = "low"
            description = "Низкая волатильность"
        elif volatility < 0.15:
            risk_level = "medium"
            description = "Умеренная волатильность"
        else:
            risk_level = "high"
            description = "Высокая волатильность"

        return {
            "volatility": volatility,
            "risk_level": risk_level,
            "description": description,
            "price_range": (min(prices), max(prices)),
            "price_count": len(prices)
        }

    def detect_market_patterns(self, market: Market, price_history: List[PriceHistory]) -> Dict:
        """Обнаружение паттернов на рынке"""
        if len(price_history) < 20:
            return {"patterns": [], "confidence": 0.0, "description": "Недостаточно данных"}

        # Сортировка по времени
        price_history = sorted(price_history, key=lambda x: x.timestamp)

        # Извлечение данных
        timestamps = [ph.timestamp for ph in price_history]
        prices = [ph.price for ph in price_history]

        # 1. Проверка тренда (линейная регрессия)
        x = np.arange(len(prices))
        y = np.array(prices)

        if len(x) > 1:
            slope, intercept = np.polyfit(x, y, 1)
            trend_strength = abs(slope) / np.mean(y) if np.mean(y) > 0 else 0

            if trend_strength > 0.01:
                trend_direction = "upward" if slope > 0 else "downward"
                trend_description = f"{trend_direction.capitalize()} тренд ({trend_strength:.2%})"
            else:
                trend_direction = "sideways"
                trend_description = "Боковое движение"
        else:
            trend_direction = "unknown"
            trend_description = "Недостаточно данных для анализа тренда"

        # 2. Проверка на наличие пампов
        pumps = []
        for i in range(1, len(prices)):
            prev_price = prices[i - 1]
            curr_price = prices[i]

            if prev_price > 0:
                change = (curr_price - prev_price) / prev_price

                if change > 0.10:  # 10% изменение
                    time_str = datetime.fromtimestamp(timestamps[i]).strftime('%H:%M')
                    pumps.append({
                        "time": time_str,
                        "change": change,
                        "description": f"Резкий рост +{change:.1%} в {time_str}"
                    })

        # 3. Обнаружение поддержки и сопротивления
        support_levels = []
        resistance_levels = []

        if len(prices) > 30:
            # Простой анализ локальных минимумов и максимумов
            for i in range(5, len(prices) - 5):
                window = prices[i - 5:i + 5]
                current_price = prices[i]

                if current_price == min(window):
                    support_levels.append(current_price)
                elif current_price == max(window):
                    resistance_levels.append(current_price)

            # Фильтрация уникальных уровней
            support_levels = sorted(list(set(support_levels)))[:3]  # Топ-3 уровня поддержки
            resistance_levels = sorted(list(set(resistance_levels)), reverse=True)[:3]  # Топ-3 уровня сопротивления

        # 4. Торговые объемы (имитация, так как у нас нет реальных данных по объемам)
        volume_trend = "increasing" if len(prices) > 10 and prices[-1] > prices[-10] else "decreasing"

        patterns = []
        confidence = 0.0

        if trend_direction == "upward" and volume_trend == "increasing":
            patterns.append("bullish_trend")
            confidence += 0.3

        if pumps:
            patterns.append("pump_detected")
            confidence += 0.4 * min(1.0, len(pumps) / 3)

        if support_levels and resistance_levels:
            patterns.append("range_bound")
            confidence += 0.2

        return {
            "patterns": patterns,
            "confidence": min(1.0, confidence),
            "description": trend_description,
            "trend_direction": trend_direction,
            "pumps": pumps,
            "support_levels": support_levels,
            "resistance_levels": resistance_levels,
            "volume_trend": volume_trend,
            "last_update": time.time()
        }

    def predict_price_movement(self, market: Market, price_history: List[PriceHistory], timeframe: str) -> Dict:
        """Прогнозирование движения цены"""
        patterns = self.detect_market_patterns(market, price_history)
        volatility = self.analyze_market_volatility(market, price_history)

        # Простая логика прогнозирования на основе паттернов
        prediction = "neutral"
        confidence = 0.5
        expected_change = 0.0

        if "bullish_trend" in patterns["patterns"] and patterns["confidence"] > 0.6:
            prediction = "up"
            confidence = 0.7 + (patterns["confidence"] - 0.6) * 0.3
            expected_change = 0.05 + volatility["volatility"] * 2  # 5% + 2x волатильности

        elif "pump_detected" in patterns["patterns"] and patterns["confidence"] > 0.7:
            # После пампа часто следует коррекция
            prediction = "down"
            confidence = 0.6 + (patterns["confidence"] - 0.7) * 0.4
            expected_change = -0.03 - volatility["volatility"] * 1.5  # -3% - 1.5x волатильности

        elif patterns["trend_direction"] == "sideways" and volatility["risk_level"] == "low":
            prediction = "neutral"
            confidence = 0.8
            expected_change = 0.0

        # Ограничение максимального прогноза
        expected_change = max(-0.20, min(0.20, expected_change))  # Ограничение в ±20%

        # Определение временного горизонта
        if timeframe == "1m":
            time_horizon = "1 минута"
        elif timeframe == "5m":
            time_horizon = "5 минут"
        elif timeframe == "1h":
            time_horizon = "1 час"
        else:
            time_horizon = f"{timeframe}"

        return {
            "prediction": prediction,
            "confidence": confidence,
            "expected_change": expected_change,
            "time_horizon": time_horizon,
            "description": self._get_prediction_description(prediction, confidence, expected_change, time_horizon),
            "patterns_used": patterns["patterns"],
            "volatility_used": volatility["volatility"]
        }

    def _get_prediction_description(self, prediction, confidence, expected_change, time_horizon):
        """Генерация описания прогноза"""
        if prediction == "up":
            direction = "рост"
            emoji = "📈"
        elif prediction == "down":
            direction = "падение"
            emoji = "📉"
        else:
            direction = "стабильность"
            emoji = "↔️"

        confidence_str = "высокая" if confidence > 0.7 else "средняя" if confidence > 0.5 else "низкая"

        if expected_change != 0:
            change_str = f"{abs(expected_change):.1%}"
            return f"{emoji} Прогнозируем {direction} на {change_str} за {time_horizon} (уверенность: {confidence_str})"
        else:
            return f"{emoji} Прогнозируем {direction} за {time_horizon} (уверенность: {confidence_str})"

    def calculate_correlation(self, market1: Market, market2: Market, price_history1: List[PriceHistory],
                              price_history2: List[PriceHistory]) -> float:
        """Расчет корреляции между двумя рынками"""
        # Синхронизация данных по времени
        timestamps1 = [ph.timestamp for ph in price_history1]
        timestamps2 = [ph.timestamp for ph in price_history2]

        common_timestamps = sorted(set(timestamps1) & set(timestamps2))

        if len(common_timestamps) < 10:
            return 0.0

        # Извлечение цен для общих временных точек
        prices1 = []
        prices2 = []

        for timestamp in common_timestamps:
            price1 = next((ph.price for ph in price_history1 if ph.timestamp == timestamp), None)
            price2 = next((ph.price for ph in price_history2 if ph.timestamp == timestamp), None)

            if price1 is not None and price2 is not None:
                prices1.append(price1)
                prices2.append(price2)

        # Расчет корреляции Пирсона
        if len(prices1) > 1 and len(prices2) > 1:
            correlation = np.corrcoef(prices1, prices2)[0, 1]
            return max(-1.0, min(1.0, correlation))  # Ограничение диапазона

        return 0.0

    def get_market_sentiment(self, market: Market) -> Dict:
        """Анализ рыночного настроения"""
        # В реальном приложении здесь был бы анализ новостей, соцсетей и т.д.
        # Для демонстрации используем простую логику

        sentiment = "neutral"
        confidence = 0.5
        factors = []

        # Анализ названия рынка
        title_lower = market.title.lower()
        if any(word in title_lower for word in ["yes", "will", "expected", "likely"]):
            sentiment = "bullish"
            confidence += 0.2
            factors.append("Позитивные ключевые слова в названии")

        if any(word in title_lower for word in ["no", "not", "unlikely", "failure"]):
            sentiment = "bearish"
            confidence += 0.2
            factors.append("Негативные ключевые слова в названии")

        # Анализ объема
        if market.volume > 100000:  # $100K
            sentiment = "bullish" if sentiment == "neutral" else sentiment
            confidence += 0.3
            factors.append("Высокий объем торгов")

        return {
            "sentiment": sentiment,
            "confidence": min(1.0, confidence),
            "factors": factors,
            "description": self._get_sentiment_description(sentiment, confidence),
            "last_update": time.time()
        }

    def _get_sentiment_description(self, sentiment, confidence):
        """Генерация описания настроения"""
        if sentiment == "bullish":
            base = "Бычье настроение"
        elif sentiment == "bearish":
            base = "Медвежье настроение"
        else:
            base = "Нейтральное настроение"

        if confidence > 0.7:
            strength = "сильное"
        elif confidence > 0.4:
            strength = "умеренное"
        else:
            strength = "слабое"

        return f"{base} ({strength})"

    def analyze_risk_reward(self, market: Market, alert: PumpAlert) -> Dict:
        """Анализ соотношения риск/вознаграждение"""
        # Основные метрики
        potential_reward = alert.delta_percent / 100  # Конвертация в десятичную дробь
        risk_level = 0.3  # Базовый уровень риска

        # Корректировка на основе волатильности (если данные доступны)
        if market.id in self.volatility_data:
            volatility = self.volatility_data[market.id].get("volatility", 0.2)
            risk_level = max(0.1, min(0.9, volatility * 1.5))

        # Корректировка на основе времени до окончания рынка
        try:
            end_date = datetime.fromisoformat(market.end_date)
            days_to_end = (end_date - datetime.now()).days

            if days_to_end < 1:
                risk_level += 0.4  # Высокий риск при скором окончании
            elif days_to_end < 7:
                risk_level += 0.2  # Умеренный риск при недельном окончании
        except (ValueError, TypeError):
            pass  # Дата не распарсилась

        # Расчет соотношения риск/вознаграждение
        risk_reward_ratio = potential_reward / risk_level if risk_level > 0 else 0

        # Оценка качества соотношения
        if risk_reward_ratio > 2.0:
            rating = "excellent"
            description = "Отличное соотношение риск/вознаграждение"
        elif risk_reward_ratio > 1.0:
            rating = "good"
            description = "Хорошее соотношение риск/вознаграждение"
        elif risk_reward_ratio > 0.5:
            rating = "fair"
            description = "Удовлетворительное соотношение риск/вознаграждение"
        else:
            rating = "poor"
            description = "Плохое соотношение риск/вознаграждение"

        return {
            "risk_level": risk_level,
            "potential_reward": potential_reward,
            "risk_reward_ratio": risk_reward_ratio,
            "rating": rating,
            "description": description,
            "factors": [
                f"Потенциальная прибыль: +{potential_reward:.1%}",
                f"Уровень риска: {risk_level:.1%}",
                f"Дней до окончания: {days_to_end if 'days_to_end' in locals() else 'N/A'}"
            ]
        }
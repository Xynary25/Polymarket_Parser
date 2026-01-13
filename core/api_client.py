import httpx
import time
import random
import json
import traceback
from datetime import datetime, timezone
from tenacity import retry, stop_after_attempt, wait_exponential
from fake_useragent import UserAgent
from config import config
from storage.models import Market, Token
from utils.logger import setup_logger

logger = setup_logger()


class PolymarketAPIClient:
    def __init__(self):
        self.ua = UserAgent()
        self.session = httpx.Client(
            timeout=config.API_TIMEOUT,
            headers=self._get_headers(),
            follow_redirects=True
        )
        self.last_request_time = 0

    def _get_headers(self):
        return {
            "User-Agent": self.ua.random,
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://polymarket.com/",
            "Origin": "https://polymarket.com",
            "Connection": "keep-alive",
        }

    def _respect_rate_limit(self):
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        if elapsed < config.RATE_LIMIT_DELAY:
            sleep_time = config.RATE_LIMIT_DELAY - elapsed
            time.sleep(sleep_time)
        self.last_request_time = time.time()

    @retry(stop=stop_after_attempt(config.MAX_RETRIES), wait=wait_exponential(multiplier=1, min=4, max=10))
    def _make_request(self, endpoint, params=None):
        self._respect_rate_limit()

        url = f"{config.GAMMA_API_BASE}{endpoint}"
        logger.debug(f"📡 Запрос к API: {url}")

        try:
            response = self.session.get(url, params=params)
            logger.debug(f"✅ Статус ответа: {response.status_code}")

            if response.status_code != 200:
                logger.error(f"❌ API вернул статус {response.status_code}: {response.text[:200]}")
                response.raise_for_status()

            return response.json()

        except httpx.HTTPStatusError as e:
            logger.error(f"❌ Ошибка API ({e.response.status_code}): {e.response.text}")
            if e.response.status_code == 429:
                logger.warning("⚠️ Достигнут лимит запросов, увеличиваем задержку")
                time.sleep(15)
            raise
        except Exception as e:
            logger.error(f"❌ Неожиданная ошибка при запросе: {str(e)}")
            logger.error(f"📋 Трассировка: {traceback.format_exc()}")
            raise

    def _is_market_active(self, item):
        """Проверка, является ли рынок активным для торговли"""
        # Убрать проверку флага closed - чтобы включать новые рынки
        # if item.get("closed", True):
        #     return False

        # Проверка флага active
        if not item.get("active", False):
            return False

        # Проверка даты окончания
        end_date_str = item.get("endDate", item.get("end_date", ""))
        if end_date_str:
            try:
                # Попытка парсинга даты
                for fmt in ["%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%d"]:
                    try:
                        end_date = datetime.strptime(end_date_str, fmt)
                        end_date = end_date.replace(tzinfo=timezone.utc)
                        now = datetime.now(timezone.utc)
                        if end_date <= now:
                            return False
                        break
                    except (ValueError, TypeError):
                        continue
            except Exception as e:
                logger.debug(f"⚠️ Не удалось распарсить дату окончания: {str(e)}")

        # Временно убрать проверку объема и ликвидности чтобы получать больше рынков
        # volume = 0
        # liquidity = 0
        # 
        # try:
        #     volume = float(item.get("volume24hr", item.get("volume", 0)) or 0)
        #     liquidity = float(item.get("liquidity", 0) or 0)
        # except (ValueError, TypeError):
        #     pass
        # 
        # if volume < config.MINIMUM_VOLUME or liquidity < config.MINIMUM_LIQUIDITY:
        #     return False

        return True

    def _parse_outcomes(self, item):
        """Парсинг исходов рынка"""
        outcomes = []
        outcome_prices = []

        # Получение исходов
        outcomes_data = item.get("outcomes", item.get("tokens", []))
        if isinstance(outcomes_data, str):
            try:
                outcomes = json.loads(outcomes_data)
            except json.JSONDecodeError:
                outcomes = []
        elif isinstance(outcomes_data, list):
            outcomes = outcomes_data

        # Получение цен исходов
        prices_data = item.get("outcomePrices", item.get("prices", []))
        if isinstance(prices_data, str):
            try:
                outcome_prices = json.loads(prices_data)
            except json.JSONDecodeError:
                outcome_prices = []
        elif isinstance(prices_data, list):
            outcome_prices = prices_data

        # Создание токенов
        tokens = []
        for i in range(min(2, len(outcomes))):
            try:
                outcome_name = outcomes[i] if i < len(outcomes) else f"Outcome {i + 1}"
                price = float(outcome_prices[i]) if i < len(outcome_prices) else 0.0

                # Конвертация из центов в доллары
                if price > 1.0:
                    price = price / 100.0

                token = Token(
                    id=f"token_{i}_{item.get('id', 'unknown')}",
                    symbol=outcome_name[:3].upper(),
                    name=outcome_name,
                    price=price,
                    yes_price=price if "yes" in str(outcome_name).lower() else 0,
                    no_price=price if "no" in str(outcome_name).lower() else 0
                )
                tokens.append(token)
            except (IndexError, ValueError, TypeError) as e:
                logger.warning(f"⚠️ Ошибка создания токена: {str(e)}")
                continue

        return tokens

    def _determine_category(self, item, question):
        """Определение категории рынка"""
        category = item.get("category", "Unknown").strip().lower()
        question_lower = question.lower()

        # Проверка по ключевым словам
        for keyword in config.GEO_POLITICAL_KEYWORDS:
            if keyword in question_lower or keyword in category:
                return "Geopolitics"

        for keyword in config.CRYPTO_KEYWORDS:
            if keyword in question_lower or keyword in category:
                return "Crypto"

        # Проверка по названию категории
        if "geopolitical" in category or "politics" in category or "election" in category:
            return "Geopolitics"

        if "crypto" in category or "bitcoin" in category or "ethereum" in category:
            return "Crypto"

        return "Other"

    def _parse_markets(self, raw_data):
        """Парсинг данных рынков"""
        if not isinstance(raw_data, list):
            logger.error(f"❌ Неверный формат данных API: ожидается список, получен {type(raw_data)}")
            return []

        markets = []
        logger.info(f"📊 Анализ {len(raw_data)} записей...")

        for item in raw_data:
            try:
                market_id = item.get("id", item.get("conditionId", "unknown"))
                question = item.get("question", "Unknown Market")

                # Проверка активности рынка
                if not self._is_market_active(item):
                    continue

                # Определение категории
                category = self._determine_category(item, question)
                if category not in config.CATEGORIES:
                    continue

                # Получение объема
                volume = 0
                try:
                    volume_sources = [
                        item.get("volume24hr", 0),
                        item.get("volume", 0),
                        item.get("volumeNum", 0)
                    ]
                    for source in volume_sources:
                        try:
                            vol_val = float(source)
                            if vol_val > volume:
                                volume = vol_val
                        except (ValueError, TypeError):
                            continue
                except (ValueError, TypeError):
                    volume = 0

                # Получение ликвидности
                liquidity = 0
                try:
                    liquidity_sources = [
                        item.get("liquidityNum", 0),
                        item.get("liquidity", 0)
                    ]
                    for source in liquidity_sources:
                        try:
                            liq_val = float(source)
                            if liq_val > liquidity:
                                liquidity = liq_val
                        except (ValueError, TypeError):
                            continue
                except (ValueError, TypeError):
                    liquidity = 0

                # Парсинг исходов
                tokens = self._parse_outcomes(item)
                if len(tokens) < 2:
                    continue

                # Текущая цена
                current_price = max(token.price for token in tokens)

                # URL и изображение
                slug = item.get("slug", item.get("id", "unknown"))
                image_url = item.get("image", item.get("icon", item.get("twitterCardImage", "")))
                if image_url:
                    image_url = image_url.strip()

                market = Market(
                    id=str(market_id),
                    title=question,
                    category=category,
                    description=item.get("description", ""),
                    end_date=item.get("endDate", item.get("end_date", "")),
                    volume=volume,
                    liquidity=liquidity,
                    url=f"https://polymarket.com/event/{slug}",
                    image_url=image_url,
                    tokens=tokens,
                    last_price=current_price,
                    last_update=time.time()
                )
                markets.append(market)

            except Exception as e:
                logger.warning(f"⚠️ Ошибка парсинга рынка: {str(e)}")
                continue

        logger.info(f"✅ Отфильтровано {len(markets)} рынков из {len(raw_data)} исходных")
        return markets

    def get_markets(self, limit=50, page=0):
        """Получение списка рынков"""
        params = {
            "limit": limit,
            "offset": page * limit,
            "sortBy": "volume24hr",
            "sortOrder": "desc",
            "active": "true"
            # Убран фильтр closed=false чтобы получать новые рынки
        }

        try:
            logger.info(f"🌐 Запрос рынков (страница {page + 1}, лимит {limit})")
            data = self._make_request("/markets", params=params)
            return self._parse_markets(data)
        except Exception as e:
            logger.error(f"❌ Ошибка получения рынков: {str(e)}")
            return []

    def get_all_markets(self, max_pages=3):
        """Получение всех рынков с пагинацией"""
        all_markets = []
        page = 0

        while page < max_pages:
            markets = self.get_markets(limit=config.MAX_MARKETS_PER_REQUEST, page=page)
            if not markets:
                if page == 0:
                    logger.warning("⚠️ Первая страница не вернула рынков")
                break

            all_markets.extend(markets)
            page += 1

            if page < max_pages:
                delay = random.uniform(1.0, 2.0)
                logger.debug(f"⏱️ Задержка {delay:.1f} сек перед следующей страницей")
                time.sleep(delay)

        logger.info(f"✅ Всего получено рынков: {len(all_markets)}")
        return all_markets

    def test_connection(self):
        """Тестовое подключение к API"""
        logger.debug("🔍 Тестирование подключения к Polymarket API...")
        try:
            response = self.session.get(
                f"{config.GAMMA_API_BASE}/markets",
                params={"limit": 1},
                timeout=15
            )
            return response.status_code == 200
        except Exception as e:
            logger.debug(f"❌ Ошибка тестового подключения: {str(e)}")
            return False

    def close(self):
        """Закрытие сессии"""
        try:
            self.session.close()
            logger.info("🔌 API клиент закрыт")
        except Exception as e:
            logger.error(f"❌ Ошибка закрытия сессии: {str(e)}")
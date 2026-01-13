import random
import time
import json
import os
from config import config
from utils.logger import setup_logger

logger = setup_logger()


class ProxyManager:
    """Менеджер прокси для обхода блокировок"""

    def __init__(self):
        self.proxies = self._load_proxies()
        self.proxy_stats = {proxy: {"success": 0, "failures": 0, "last_used": 0} for proxy in self.proxies}
        self.current_proxy_index = 0
        self.rotation_interval = 300  # 5 минут
        self.last_rotation = time.time()

    def _load_proxies(self):
        """Загрузка прокси из конфигурации или файла"""
        proxies = []

        # 1. Прокси из переменных окружения
        http_proxy = os.getenv("HTTP_PROXY", "")
        https_proxy = os.getenv("HTTPS_PROXY", "")

        if http_proxy:
            proxies.append({"http": http_proxy, "https": http_proxy})
        if https_proxy:
            proxies.append({"http": https_proxy, "https": https_proxy})

        # 2. Прокси из файла
        proxy_file = "config/proxies.json"
        if os.path.exists(proxy_file):
            try:
                with open(proxy_file, 'r', encoding='utf-8') as f:
                    proxy_data = json.load(f)
                    for proxy in proxy_data.get("proxies", []):
                        if isinstance(proxy, str):
                            proxies.append({"http": proxy, "https": proxy})
                        elif isinstance(proxy, dict):
                            proxies.append(proxy)
            except Exception as e:
                logger.error(f"❌ Ошибка загрузки прокси из файла: {str(e)}")

        # 3. Резервные публичные прокси (для демонстрации)
        if not proxies:
            logger.warning("⚠️ Не найдено прокси, используются резервные публичные прокси")
            proxies = [
                {"http": "http://public-proxy1.com:8080", "https": "http://public-proxy1.com:8080"},
                {"http": "http://public-proxy2.com:8080", "https": "http://public-proxy2.com:8080"}
            ]

        logger.info(f"✅ Загружено {len(proxies)} прокси")
        return proxies

    def get_next_proxy(self):
        """Получение следующего рабочего прокси"""
        if not self.proxies:
            return None

        # Ротация прокси каждые 5 минут
        current_time = time.time()
        if current_time - self.last_rotation > self.rotation_interval:
            self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxies)
            self.last_rotation = current_time
            logger.info(f"🔄 Ротация прокси: индекс {self.current_proxy_index}")

        # Попытка найти рабочий прокси
        for _ in range(len(self.proxies)):
            proxy = self.proxies[self.current_proxy_index]
            stats = self.proxy_stats.get(str(proxy), {"success": 0, "failures": 0})

            # Пропускаем прокси с высоким процентом ошибок
            total_attempts = stats["success"] + stats["failures"]
            if total_attempts > 10 and stats["failures"] / total_attempts > 0.7:
                self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxies)
                continue

            self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxies)
            self.proxy_stats[str(proxy)]["last_used"] = time.time()
            return proxy

        return None

    def update_proxy_status(self, proxy, success=True):
        """Обновление статистики прокси"""
        proxy_key = str(proxy)
        if proxy_key not in self.proxy_stats:
            self.proxy_stats[proxy_key] = {"success": 0, "failures": 0, "last_used": time.time()}

        if success:
            self.proxy_stats[proxy_key]["success"] += 1
        else:
            self.proxy_stats[proxy_key]["failures"] += 1

    def get_proxy_stats(self):
        """Получение статистики по прокси"""
        stats = []
        for proxy, data in self.proxy_stats.items():
            total = data["success"] + data["failures"]
            success_rate = data["success"] / total if total > 0 else 0
            stats.append({
                "proxy": proxy,
                "success_rate": success_rate,
                "total_attempts": total,
                "last_used": data["last_used"]
            })
        return sorted(stats, key=lambda x: x["success_rate"], reverse=True)

    def test_proxy_connection(self, proxy):
        """Тестирование подключения через прокси"""
        try:
            import requests
            test_url = "https://api64.ipify.org?format=json"
            response = requests.get(test_url, proxies=proxy, timeout=10)
            response.raise_for_status()
            ip_data = response.json()
            logger.info(f"✅ Прокси работает, IP: {ip_data.get('ip', 'unknown')}")
            return True
        except Exception as e:
            logger.warning(f"❌ Прокси не работает: {str(e)}")
            return False

    def get_working_proxy(self, max_attempts=5):
        """Получение рабочего прокси с попытками"""
        for attempt in range(max_attempts):
            proxy = self.get_next_proxy()
            if not proxy:
                return None

            if self.test_proxy_connection(proxy):
                self.update_proxy_status(proxy, success=True)
                return proxy

            self.update_proxy_status(proxy, success=False)
            time.sleep(1)  # Задержка между попытками

        logger.error(f"❌ Не удалось найти рабочий прокси после {max_attempts} попыток")
        return None


# Глобальный экземпляр менеджера прокси
proxy_manager = ProxyManager()


def get_proxy_client():
    """Получение настроенного клиента с прокси"""
    from httpx import Client

    proxy = proxy_manager.get_working_proxy()
    if proxy:
        return Client(proxies=proxy, timeout=config.API_TIMEOUT)
    return Client(timeout=config.API_TIMEOUT)
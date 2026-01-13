import threading
import time
import requests
import json
from config import config
from utils.logger import setup_logger

logger = setup_logger()


class HeartbeatMonitor:
    """Мониторинг состояния приложения с отправкой уведомлений"""

    def __init__(self, app_instance):
        self.app = app_instance
        self.is_monitoring = True
        self.last_heartbeat = time.time()
        self.heartbeat_interval = 60  # 1 минута
        self.monitor_thread = None
        self.status_history = []
        self.max_history = 10

    def start_monitoring(self):
        """Запуск мониторинга в отдельном потоке"""
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("✅ Heartbeat мониторинг запущен")

    def stop_monitoring(self):
        """Остановка мониторинга"""
        self.is_monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        logger.info("✅ Heartbeat мониторинг остановлен")

    def _monitoring_loop(self):
        """Основной цикл мониторинга"""
        while self.is_monitoring:
            try:
                self._check_heartbeat()
                self._check_internet_connection()
                self._check_api_connection()
                self._send_status_report()

                time.sleep(self.heartbeat_interval)

            except Exception as e:
                logger.error(f"❌ Ошибка в heartbeat мониторинге: {str(e)}")
                time.sleep(30)  # Пауза при ошибке

    def _check_heartbeat(self):
        """Проверка жизнеспособности приложения"""
        current_time = time.time()
        time_since_last = current_time - self.last_heartbeat

        status = {
            "time": current_time,
            "status": "healthy" if time_since_last < self.heartbeat_interval * 2 else "unhealthy",
            "time_since_last": time_since_last,
            "markets_count": len(self.app.markets) if hasattr(self.app, 'markets') else 0,
            "alerts_count": len(self.app.active_alerts) if hasattr(self.app, 'active_alerts') else 0
        }

        self.status_history.append(status)
        if len(self.status_history) > self.max_history:
            self.status_history.pop(0)

        # Если приложение не отвечает более 5 минут, пытаемся перезапустить
        if time_since_last > 300 and hasattr(self.app, 'restart'):
            logger.warning("⚠️ Приложение не отвечает более 5 минут, attempting restart...")
            try:
                self.app.restart()
                self.last_heartbeat = time.time()
                self._send_telegram_alert("🔄 Автоматический перезапуск приложения",
                                          "Приложение не отвечало более 5 минут")
            except Exception as e:
                logger.error(f"❌ Ошибка перезапуска: {str(e)}")
                self._send_telegram_alert("❌ КРИТИЧЕСКАЯ ОШИБКА", f"Не удалось перезапустить приложение: {str(e)}")

    def _check_internet_connection(self):
        """Проверка интернет-соединения"""
        try:
            response = requests.get("https://api.telegram.org", timeout=10)
            if response.status_code != 200:
                self._send_telegram_alert("🌐 Проблема с интернетом", "API Telegram недоступен, проверьте соединение")
        except Exception as e:
            self._send_telegram_alert("🌐 Потеряно интернет-соединение", f"Ошибка: {str(e)}")

    def _check_api_connection(self):
        """Проверка подключения к Polymarket API"""
        try:
            from core.api_client import PolymarketAPIClient
            api_client = PolymarketAPIClient()
            if not api_client.test_connection():
                self._send_telegram_alert("📡 Polymarket API недоступен", "Проверьте подключение к Polymarket API")
        except Exception as e:
            self._send_telegram_alert("📡 Ошибка подключения к Polymarket", f"API недоступен: {str(e)}")

    def _send_status_report(self):
        """Отправка регулярного отчета о состоянии"""
        if int(time.time()) % 3600 < self.heartbeat_interval:  # Каждый час
            status_summary = self._generate_status_summary()
            self._send_telegram_alert("📊 Ежечасный отчет", status_summary)

    def _generate_status_summary(self):
        """Генерация сводки о состоянии"""
        total_time = time.time() - self.app.start_time if hasattr(self.app, 'start_time') else 0
        hours = int(total_time / 3600)
        minutes = int((total_time % 3600) / 60)

        active_markets = len([m for m in self.app.markets if hasattr(m, 'last_price') and m.last_price > 0])

        summary = (
            f"✅ Приложение работает {hours}ч {minutes}м\n"
            f"📈 Активных рынков: {active_markets}\n"
            f"🚨 Обнаружено пампов за последний час: {len(self.app.active_alerts)}\n"
            f"💾 Использование памяти: ~{self._get_memory_usage()} MB\n"
            f"⏰ Последнее обновление: {datetime.now().strftime('%H:%M:%S')}"
        )
        return summary

    def _get_memory_usage(self):
        """Получение использования памяти (упрощенная версия)"""
        try:
            import psutil
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024
        except:
            return "N/A"

    def _send_telegram_alert(self, title, message):
        """Отправка уведомления в Telegram"""
        if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
            return

        try:
            url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
            data = {
                "chat_id": config.TELEGRAM_CHAT_ID,
                "text": f"<b>{title}</b>\n\n{message}",
                "parse_mode": "HTML"
            }
            requests.post(url, data=data, timeout=10)
            logger.info(f"✅ Telegram уведомление отправлено: {title}")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки Telegram уведомления: {str(e)}")

    def update_heartbeat(self):
        """Обновление времени последнего heartbeat"""
        self.last_heartbeat = time.time()

    def get_current_status(self):
        """Получение текущего статуса"""
        current_time = time.time()
        last_status = self.status_history[-1] if self.status_history else None

        return {
            "is_healthy": current_time - self.last_heartbeat < self.heartbeat_interval * 2,
            "last_heartbeat": self.last_heartbeat,
            "time_since_last": current_time - self.last_heartbeat,
            "active_markets": len(self.app.markets) if hasattr(self.app, 'markets') else 0,
            "active_alerts": len(self.app.active_alerts) if hasattr(self.app, 'active_alerts') else 0,
            "last_status": last_status
        }
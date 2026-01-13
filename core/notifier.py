import asyncio
import os
import time
import json
from datetime import datetime
from telegram import Bot, InputFile
from telegram.error import TelegramError
from typing import List
from config import config
from storage.models import PumpAlert
from utils.logger import setup_logger

logger = setup_logger()


class Notifier:
    def __init__(self):
        self.bot = None
        self._init_telegram()
        self.last_heartbeat = 0

    def _init_telegram(self):
        """Инициализация Telegram-бота"""
        if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
            logger.warning("⚠️ Telegram настройки не указаны, уведомления отключены")
            return

        try:
            self.bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
            logger.info("✅ Telegram-бот успешно инициализирован")
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации Telegram-бота: {str(e)}")
            self.bot = None

    def _format_alert_message(self, alert: PumpAlert) -> str:
        """Форматирование сообщения для Telegram"""
        delta_str = f"+{alert.delta_percent:.1f}%"
        time_str = datetime.fromtimestamp(alert.analysis_time).strftime('%H:%M:%S')

        pattern_desc = alert.graph_analysis.get("description", "Неизвестный паттерн")

        message = f"""
🚨 *ПАМП {alert.trigger_level} ОБНАРУЖЕН* 🚨
*Категория:* {alert.market.category}
*Событие:* [{alert.market.title}]({alert.market.url})
*Рост:* {delta_str} за {alert.timeframe}
*Начальная цена:* {alert.start_price:.4f}
*Конечная цена:* {alert.end_price:.4f}
*Характер:* {pattern_desc}
*Время анализа:* {time_str}
*Объем:* ${alert.market.volume:,.0f}
*Ликвидность:* ${alert.market.liquidity:,.0f}
"""
        return message

    async def _send_single_alert(self, alert: PumpAlert):
        """Отправка одного алерта в Telegram"""
        if not self.bot:
            return

        try:
            message = self._format_alert_message(alert)

            if alert.screenshot_path and os.path.exists(alert.screenshot_path):
                with open(alert.screenshot_path, 'rb') as photo:
                    await self.bot.send_photo(
                        chat_id=config.TELEGRAM_CHAT_ID,
                        photo=InputFile(photo),
                        caption=message,
                        parse_mode='Markdown'
                    )
            else:
                await self.bot.send_message(
                    chat_id=config.TELEGRAM_CHAT_ID,
                    text=message,
                    parse_mode='Markdown'
                )

            logger.info(f"✅ Алерт отправлен в Telegram: {alert.market.title}")

        except TelegramError as e:
            logger.error(f"❌ Ошибка отправки в Telegram: {str(e)}")
        except Exception as e:
            logger.error(f"❌ Неожиданная ошибка при отправке алерта: {str(e)}")

    def send_telegram(self, alerts: List[PumpAlert]):
        """Отправка всех алертов в Telegram"""
        if not alerts or not self.bot:
            return

        async def send_all_alerts():
            tasks = []
            for alert in alerts:
                tasks.append(self._send_single_alert(alert))
                await asyncio.sleep(1)  # Задержка между сообщениями

            await asyncio.gather(*tasks)

        try:
            asyncio.run(send_all_alerts())
        except Exception as e:
            logger.error(f"❌ Ошибка при отправке Telegram уведомлений: {str(e)}")

    def send_heartbeat(self):
        """Отправка heartbeat сообщения каждые 30 минут"""
        current_time = time.time()
        if current_time - self.last_heartbeat < 1800:  # 30 минут
            return

        self.last_heartbeat = current_time

        if not self.bot:
            return

        try:
            message = f"""
💓 *HEARTBEAT* 💓
*Приложение:* Polymarket Pump Tracker
*Статус:* ✅ Работает нормально
*Время:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
*Версия:* 1.0.0
"""
            asyncio.run(self.bot.send_message(
                chat_id=config.TELEGRAM_CHAT_ID,
                text=message,
                parse_mode='Markdown'
            ))
            logger.info("✅ Heartbeat сообщение отправлено в Telegram")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки heartbeat: {str(e)}")
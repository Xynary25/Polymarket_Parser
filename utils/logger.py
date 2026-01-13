import logging
from logging.handlers import RotatingFileHandler
import os
import sys
from config import config


def setup_logger():
    """Настройка логгера с поддержкой Unicode и цветным выводом"""
    os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)

    logger = logging.getLogger("PolymarketPumpTracker")
    logger.setLevel(logging.DEBUG)

    # Удаление существующих обработчиков
    if logger.handlers:
        logger.handlers = []

    # Форматтер
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Файловый обработчик с ротацией (UTF-8)
    file_handler = RotatingFileHandler(
        config.LOG_FILE,
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=3,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    # Консольный обработчик с цветами
    if sys.platform.startswith('win'):
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except:
            pass

    class ColoredFormatter(logging.Formatter):
        COLORS = {
            'WARNING': '\033[93m',
            'INFO': '\033[94m',
            'DEBUG': '\033[96m',
            'CRITICAL': '\033[91m\033[1m',
            'ERROR': '\033[91m'
        }
        RESET = '\033[0m'

        def format(self, record):
            levelname = record.levelname
            if levelname in self.COLORS:
                record.levelname = f"{self.COLORS[levelname]}{levelname}{self.RESET}"
            return super().format(record)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(ColoredFormatter('%(asctime)s - %(levelname)s - %(message)s'))
    console_handler.setLevel(logging.INFO)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
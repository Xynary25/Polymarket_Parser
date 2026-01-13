import os
import time
import httpx
from PIL import Image
from io import BytesIO
from typing import Optional
from config import config
from utils.logger import setup_logger

logger = setup_logger()


def download_image(url: str, market_id: str) -> Optional[str]:
    """Скачивает изображение рынка и сохраняет локально"""
    if not url or 'placeholder' in url.lower() or 'default' in url.lower():
        return None

    try:
        os.makedirs("screenshots", exist_ok=True)

        # Очистка URL от лишних пробелов
        url = url.strip()

        # Формируем имя файла
        filename = f"screenshots/{market_id}_{int(time.time())}.jpg"
        filepath = os.path.abspath(filename)

        # Проверяем, не существует ли уже файл
        if os.path.exists(filepath):
            return filepath

        # Скачиваем изображение
        with httpx.Client(timeout=config.API_TIMEOUT) as client:
            response = client.get(url)
            response.raise_for_status()

        # Обработка изображения
        img = Image.open(BytesIO(response.content))

        # Конвертация в RGB если нужно
        if img.mode in ('RGBA', 'LA'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background

        # Оптимизация размера
        if img.width > 800:
            ratio = 800 / img.width
            new_size = (800, int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)

        # Сохранение
        img.save(filepath, "JPEG", quality=85, optimize=True)

        logger.debug(f"✅ Скриншот сохранен: {filepath}")
        return filepath

    except Exception as e:
        logger.warning(f"❌ Ошибка загрузки изображения {url}: {str(e)}")
        return None
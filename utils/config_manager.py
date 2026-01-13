import json
import os
import time
from datetime import timedelta
from config import config
from utils.logger import setup_logger
logger = setup_logger()
from utils.logger import setup_logger

class ConfigManager:
    def __init__(self):
        self.config_file = "config/settings.json"
        self.profiles_file = "config/profiles.json"
        self.ensure_config_dir()

    def ensure_config_dir(self):
        """Создание директории для конфигурации"""
        os.makedirs(os.path.dirname(self.config_file), exist_ok=True)

    def _serialize_value(self, value):
        """Преобразование значений для JSON сериализации"""
        if isinstance(value, timedelta):
            return str(value.total_seconds())
        return value

    def _deserialize_value(self, key, value):
        """Преобразование значений при загрузке из JSON"""
        if key == "TIMEFRAMES" and isinstance(value, dict):
            return {k: timedelta(seconds=float(v)) for k, v in value.items()}
        elif key in ["ANALYSIS_INTERVAL", "PARSE_INTERVAL"] and isinstance(value, (int, float)):
            return timedelta(seconds=float(value))
        return value

    def load_config(self):
        """Загрузка конфигурации из файла"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    try:
                        saved_config = json.load(f)
                    except json.JSONDecodeError as e:
                        setup_logger().error(f"❌ Ошибка парсинга JSON: {e}")
                        setup_logger().info("🔄 Восстановление настроек по умолчанию")
                        self.save_config()
                        return

                # Обновление текущей конфигурации
                for key, value in saved_config.items():
                    if hasattr(config, key):
                        deserialized_value = self._deserialize_value(key, value)
                        setattr(config, key, deserialized_value)

                setup_logger().info("✅ Конфигурация загружена из файла")
            else:
                self.save_config()
                setup_logger().info("✅ Создан файл конфигурации по умолчанию")
        except Exception as e:
            setup_logger().error(f"❌ Ошибка загрузки конфигурации: {str(e)}")

    def save_config(self):
        """Сохранение конфигурации в файл"""
        try:
            # Создание словаря с настройками
            config_dict = {}
            for key in dir(config):
                if not key.startswith('_') and not callable(getattr(config, key)):
                    value = getattr(config, key)
                    config_dict[key] = self._serialize_value(value)

            # Сохранение в файл
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)

            logger.info("✅ Конфигурация сохранена в файл")
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения конфигурации: {str(e)}")

    def get_profiles(self):
        """Получение списка доступных профилей"""
        try:
            if os.path.exists(self.profiles_file):
                with open(self.profiles_file, 'r', encoding='utf-8') as f:
                    profiles_data = json.load(f)
                    return list(profiles_data.keys())
            return []
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки профилей: {e}")
            return []

    def load_profile(self, profile_name):
        """Загрузка настроек из профиля"""
        try:
            if not os.path.exists(self.profiles_file):
                return False

            with open(self.profiles_file, 'r', encoding='utf-8') as f:
                profiles_data = json.load(f)

            if profile_name not in profiles_data:
                return False

            profile_data = profiles_data[profile_name]

            # Применение настроек профиля
            for key, value in profile_data.items():
                if hasattr(config, key):
                    deserialized_value = self._deserialize_value(key, value)
                    setattr(config, key, deserialized_value)

            logger.info(f"✅ Профиль '{profile_name}' загружен")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки профиля {profile_name}: {e}")
            return False

    def save_profile(self, profile_name, description=""):
        """Сохранение текущих настроек как профиля"""
        try:
            # Загрузка существующих профилей
            profiles_data = {}
            if os.path.exists(self.profiles_file):
                with open(self.profiles_file, 'r', encoding='utf-8') as f:
                    profiles_data = json.load(f)

            # Создание нового профиля
            profile_data = {}
            for key in dir(config):
                if not key.startswith('_') and not callable(getattr(config, key)):
                    value = getattr(config, key)
                    profile_data[key] = self._serialize_value(value)

            profiles_data[profile_name] = {
                "data": profile_data,
                "description": description,
                "created_at": time.time()
            }

            # Сохранение всех профилей
            with open(self.profiles_file, 'w', encoding='utf-8') as f:
                json.dump(profiles_data, f, indent=2, ensure_ascii=False)

            logger.info(f"✅ Профиль '{profile_name}' сохранен")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения профиля {profile_name}: {e}")
            return False

    def delete_profile(self, profile_name):
        """Удаление профиля"""
        try:
            if not os.path.exists(self.profiles_file):
                return False

            with open(self.profiles_file, 'r', encoding='utf-8') as f:
                profiles_data = json.load(f)

            if profile_name not in profiles_data:
                return False

            del profiles_data[profile_name]

            # Сохранение обновленного списка профилей
            with open(self.profiles_file, 'w', encoding='utf-8') as f:
                json.dump(profiles_data, f, indent=2, ensure_ascii=False)

            logger.info(f"✅ Профиль '{profile_name}' удален")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка удаления профиля {profile_name}: {e}")
            return False
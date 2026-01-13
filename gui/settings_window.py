import datetime
import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from config import config
from utils.logger import setup_logger

logger = setup_logger()


class SettingsWindow:
    def __init__(self, parent, config_manager):
        self.parent = parent
        self.config_manager = config_manager
        self.profiles = []

        self.create_widgets()
        self.load_profiles()

    def create_widgets(self):
        """Создание виджетов окна настроек"""
        # Основной фрейм
        main_frame = ttk.Frame(self.parent, style="TFrame", padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Вкладки настроек
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=5)

        # Вкладка Telegram
        telegram_frame = ttk.Frame(notebook, style="TFrame", padding=10)
        notebook.add(telegram_frame, text=" Telegram ")
        self.create_telegram_settings(telegram_frame)

        # Вкладка Анализа
        analysis_frame = ttk.Frame(notebook, style="TFrame", padding=10)
        notebook.add(analysis_frame, text=" Анализ ")
        self.create_analysis_settings(analysis_frame)

        # Вкладка Профили
        profiles_frame = ttk.Frame(notebook, style="TFrame", padding=10)
        notebook.add(profiles_frame, text=" Профили ")
        self.create_profiles_settings(profiles_frame)

        # Кнопки управления
        btn_frame = ttk.Frame(main_frame, style="TFrame")
        btn_frame.pack(fill=tk.X, pady=10)

        save_btn = ttk.Button(btn_frame, text="💾 Сохранить", command=self.save_settings, style="Accent.TButton")
        save_btn.pack(side=tk.LEFT, padx=5)

        reset_btn = ttk.Button(btn_frame, text="🔄 Сбросить", command=self.reset_settings)
        reset_btn.pack(side=tk.LEFT, padx=5)

        apply_btn = ttk.Button(btn_frame, text="✅ Применить", command=self.apply_settings)
        apply_btn.pack(side=tk.RIGHT, padx=5)

    def create_telegram_settings(self, parent):
        """Создание настроек Telegram"""
        # Заголовок
        ttk.Label(parent, text="Telegram уведомления", font=("Segoe UI", 12, "bold")).pack(anchor=tk.W, pady=(0, 10))

        # Токен бота
        token_frame = ttk.Frame(parent, style="TFrame")
        token_frame.pack(fill=tk.X, pady=5)

        ttk.Label(token_frame, text="Токен бота:", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.token_var = tk.StringVar(value=config.TELEGRAM_BOT_TOKEN)
        token_entry = ttk.Entry(token_frame, textvariable=self.token_var, width=50)
        token_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        test_btn = ttk.Button(token_frame, text="🧪 Тест", command=self.test_telegram)
        test_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # Chat ID
        chat_frame = ttk.Frame(parent, style="TFrame")
        chat_frame.pack(fill=tk.X, pady=5)

        ttk.Label(chat_frame, text="Chat ID:", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.chat_var = tk.StringVar(value=config.TELEGRAM_CHAT_ID)
        chat_entry = ttk.Entry(chat_frame, textvariable=self.chat_var, width=50)
        chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Инструкции
        instructions = """
Инструкции по настройке Telegram:
1. Создайте бота через @BotFather в Telegram
2. Скопируйте токен бота и вставьте выше
3. Напишите своему боту /start
4. Получите Chat ID через @userinfobot
5. Вставьте Chat ID выше
        """
        ttk.Label(parent, text=instructions, foreground="#999999", justify=tk.LEFT).pack(anchor=tk.W, pady=(10, 0))

    def create_analysis_settings(self, parent):
        """Создание настроек анализа"""
        # Заголовок
        ttk.Label(parent, text="Параметры анализа", font=("Segoe UI", 12, "bold")).pack(anchor=tk.W, pady=(0, 10))

        # Пороги пампов
        thresholds_frame = ttk.LabelFrame(parent, text="Триггеры пампов", padding=10)
        thresholds_frame.pack(fill=tk.X, pady=5)

        ttk.Label(thresholds_frame, text="Минимальный рост 20%:", width=25, anchor=tk.W).pack(anchor=tk.W, pady=2)
        self.threshold_20_var = tk.DoubleVar(value=config.PRICE_THRESHOLDS["20%"])
        ttk.Scale(thresholds_frame, variable=self.threshold_20_var, from_=0.1, to=0.3, orient=tk.HORIZONTAL).pack(
            fill=tk.X, pady=2)
        ttk.Label(thresholds_frame, textvariable=self.threshold_20_var, foreground="#666666").pack(anchor=tk.W)

        ttk.Label(thresholds_frame, text="Средний рост 30%:", width=25, anchor=tk.W).pack(anchor=tk.W, pady=2)
        self.threshold_30_var = tk.DoubleVar(value=config.PRICE_THRESHOLDS["30%"])
        ttk.Scale(thresholds_frame, variable=self.threshold_30_var, from_=0.25, to=0.45, orient=tk.HORIZONTAL).pack(
            fill=tk.X, pady=2)
        ttk.Label(thresholds_frame, textvariable=self.threshold_30_var, foreground="#666666").pack(anchor=tk.W)

        ttk.Label(thresholds_frame, text="Максимальный рост 50%:", width=25, anchor=tk.W).pack(anchor=tk.W, pady=2)
        self.threshold_50_var = tk.DoubleVar(value=config.PRICE_THRESHOLDS["50%"])
        ttk.Scale(thresholds_frame, variable=self.threshold_50_var, from_=0.4, to=0.7, orient=tk.HORIZONTAL).pack(
            fill=tk.X, pady=2)
        ttk.Label(thresholds_frame, textvariable=self.threshold_50_var, foreground="#666666").pack(anchor=tk.W)

        # Таймфреймы
        timeframes_frame = ttk.LabelFrame(parent, text="Таймфреймы анализа", padding=10)
        timeframes_frame.pack(fill=tk.X, pady=5)

        ttk.Label(timeframes_frame, text="1 минута:", width=15, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, padx=5,
                                                                                  pady=2)
        self.tf_1m_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(timeframes_frame, variable=self.tf_1m_var).grid(row=0, column=1, sticky=tk.W, padx=5)

        ttk.Label(timeframes_frame, text="5 минут:", width=15, anchor=tk.W).grid(row=1, column=0, sticky=tk.W, padx=5,
                                                                                 pady=2)
        self.tf_5m_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(timeframes_frame, variable=self.tf_5m_var).grid(row=1, column=1, sticky=tk.W, padx=5)

        ttk.Label(timeframes_frame, text="1 час:", width=15, anchor=tk.W).grid(row=2, column=0, sticky=tk.W, padx=5,
                                                                               pady=2)
        self.tf_1h_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(timeframes_frame, variable=self.tf_1h_var).grid(row=2, column=1, sticky=tk.W, padx=5)

        # Фильтры рынков
        filters_frame = ttk.LabelFrame(parent, text="Фильтры рынков", padding=10)
        filters_frame.pack(fill=tk.X, pady=5)

        ttk.Label(filters_frame, text="Минимальный объем ($):", width=25, anchor=tk.W).pack(anchor=tk.W, pady=2)
        self.min_volume_var = tk.IntVar(value=config.MINIMUM_VOLUME)
        volume_spin = ttk.Spinbox(filters_frame, from_=100, to=1000000, increment=100, textvariable=self.min_volume_var,
                                  width=10)
        volume_spin.pack(pady=2)

        ttk.Label(filters_frame, text="Минимальная ликвидность ($):", width=25, anchor=tk.W).pack(anchor=tk.W, pady=2)
        self.min_liquidity_var = tk.IntVar(value=config.MINIMUM_LIQUIDITY)
        liquidity_spin = ttk.Spinbox(filters_frame, from_=50, to=500000, increment=50,
                                     textvariable=self.min_liquidity_var, width=10)
        liquidity_spin.pack(pady=2)

    def create_profiles_settings(self, parent):
        """Создание настроек профилей"""
        # Заголовок
        ttk.Label(parent, text="Управление профилями", font=("Segoe UI", 12, "bold")).pack(anchor=tk.W, pady=(0, 10))

        # Список профилей
        list_frame = ttk.Frame(parent, style="TFrame")
        list_frame.pack(fill=tk.X, pady=5)

        ttk.Label(list_frame, text="Доступные профили:", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.profiles_var = tk.StringVar()
        self.profiles_combo = ttk.Combobox(list_frame, textvariable=self.profiles_var, state="readonly", width=30)
        self.profiles_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Кнопки управления профилями
        btn_frame = ttk.Frame(parent, style="TFrame")
        btn_frame.pack(fill=tk.X, pady=5)

        load_btn = ttk.Button(btn_frame, text="📥 Загрузить", command=self.load_profile)
        load_btn.pack(side=tk.LEFT, padx=5)

        save_btn = ttk.Button(btn_frame, text="💾 Сохранить как", command=self.save_profile_as)
        save_btn.pack(side=tk.LEFT, padx=5)

        delete_btn = ttk.Button(btn_frame, text="🗑️ Удалить", command=self.delete_profile)
        delete_btn.pack(side=tk.LEFT, padx=5)

        # Описание профиля
        desc_frame = ttk.Frame(parent, style="TFrame")
        desc_frame.pack(fill=tk.X, pady=5)

        ttk.Label(desc_frame, text="Описание:", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.profile_desc_var = tk.StringVar()
        desc_entry = ttk.Entry(desc_frame, textvariable=self.profile_desc_var, width=50)
        desc_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

    def load_profiles(self):
        """Загрузка списка профилей"""
        self.profiles = self.config_manager.get_profiles()
        self.profiles_combo['values'] = self.profiles
        if self.profiles:
            self.profiles_combo.set(self.profiles[0])

    def load_profile(self):
        """Загрузка выбранного профиля"""
        profile_name = self.profiles_var.get()
        if profile_name:
            if self.config_manager.load_profile(profile_name):
                self.update_settings_from_config()
                messagebox.showinfo("Профиль загружен", f"Профиль '{profile_name}' успешно загружен")
                logger.info(f"✅ Профиль '{profile_name}' загружен")

    def save_profile_as(self):
        """Сохранение профиля под новым именем"""
        profile_name = self.profiles_var.get()
        description = self.profile_desc_var.get()

        if not profile_name:
            messagebox.showerror("Ошибка", "Введите название профиля")
            return

        if self.config_manager.save_profile(profile_name, description):
            self.load_profiles()
            messagebox.showinfo("Профиль сохранен", f"Профиль '{profile_name}' успешно сохранен")
            logger.info(f"✅ Профиль '{profile_name}' сохранен")

    def delete_profile(self):
        """Удаление профиля"""
        profile_name = self.profiles_var.get()
        if profile_name:
            if messagebox.askyesno("Подтверждение", f"Удалить профиль '{profile_name}'?"):
                if self.config_manager.delete_profile(profile_name):
                    self.load_profiles()
                    messagebox.showinfo("Профиль удален", f"Профиль '{profile_name}' успешно удален")
                    logger.info(f"✅ Профиль '{profile_name}' удален")

    def update_settings_from_config(self):
        """Обновление настроек из конфигурации"""
        # Telegram
        self.token_var.set(config.TELEGRAM_BOT_TOKEN)
        self.chat_var.set(config.TELEGRAM_CHAT_ID)

        # Анализ
        self.threshold_20_var.set(config.PRICE_THRESHOLDS["20%"])
        self.threshold_30_var.set(config.PRICE_THRESHOLDS["30%"])
        self.threshold_50_var.set(config.PRICE_THRESHOLDS["50%"])

        # Таймфреймы
        self.tf_1m_var.set("1m" in config.TIMEFRAMES)
        self.tf_5m_var.set("5m" in config.TIMEFRAMES)
        self.tf_1h_var.set("1h" in config.TIMEFRAMES)

        # Фильтры
        self.min_volume_var.set(config.MINIMUM_VOLUME)
        self.min_liquidity_var.set(config.MINIMUM_LIQUIDITY)

    def save_settings(self):
        """Сохранение настроек в файл"""
        self.apply_settings()
        self.config_manager.save_config()
        messagebox.showinfo("Настройки сохранены", "Настройки успешно сохранены в файл")
        logger.info("✅ Настройки сохранены в файл")

    def apply_settings(self):
        """Применение настроек"""
        # Telegram
        config.TELEGRAM_BOT_TOKEN = self.token_var.get().strip()
        config.TELEGRAM_CHAT_ID = self.chat_var.get().strip()

        # Анализ
        config.PRICE_THRESHOLDS = {
            "20%": self.threshold_20_var.get(),
            "30%": self.threshold_30_var.get(),
            "50%": self.threshold_50_var.get()
        }

        # Таймфреймы
        timeframes = {}
        if self.tf_1m_var.get():
            timeframes["1m"] = datetime.timedelta(minutes=1)
        if self.tf_5m_var.get():
            timeframes["5m"] = datetime.timedelta(minutes=5)
        if self.tf_1h_var.get():
            timeframes["1h"] = datetime.timedelta(hours=1)

        config.TIMEFRAMES = timeframes

        # Фильтры
        config.MINIMUM_VOLUME = self.min_volume_var.get()
        config.MINIMUM_LIQUIDITY = self.min_liquidity_var.get()

        logger.info("✅ Настройки применены")

    def reset_settings(self):
        """Сброс настроек к значениям по умолчанию"""
        if messagebox.askyesno("Подтверждение", "Сбросить все настройки к значениям по умолчанию?"):
            # Восстановление настроек по умолчанию
            config.TELEGRAM_BOT_TOKEN = ""
            config.TELEGRAM_CHAT_ID = ""

            config.PRICE_THRESHOLDS = {
                "20%": 0.20,
                "30%": 0.30,
                "50%": 0.50
            }

            config.TIMEFRAMES = {
                "1m": datetime.timedelta(minutes=1),
                "5m": datetime.timedelta(minutes=5),
                "1h": datetime.timedelta(hours=1)
            }

            config.MINIMUM_VOLUME = 1000
            config.MINIMUM_LIQUIDITY = 500

            # Обновление интерфейса
            self.update_settings_from_config()

            messagebox.showinfo("Сброс завершен", "Настройки сброшены к значениям по умолчанию")
            logger.info("✅ Настройки сброшены к значениям по умолчанию")

    def test_telegram(self):
        """Тестирование подключения к Telegram"""
        token = self.token_var.get().strip()
        chat_id = self.chat_var.get().strip()

        if not token or not chat_id:
            messagebox.showerror("Ошибка", "Введите токен бота и Chat ID")
            return

        try:
            from core.notifier import Notifier
            test_notifier = Notifier()
            test_notifier.bot = "TELEGRAM_BOT_TOKEN"

            message = "✅ *Тестовое сообщение*\n\n" \
                      "Polymarket Pump Tracker работает корректно!\n" \
                      f"Время теста: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

            test_notifier.bot.send_message(
                chat_id=chat_id,
                text=message,
                parse_mode='Markdown'
            )

            messagebox.showinfo("Успех", "Тестовое сообщение отправлено в Telegram!")
            logger.info("✅ Тестовое сообщение отправлено в Telegram")
        except Exception as e:
            error_msg = str(e)
            if "401" in error_msg:
                error_msg = "Неверный токен бота"
            elif "400" in error_msg:
                error_msg = "Неверный Chat ID"

            messagebox.showerror("Ошибка Telegram", f"Не удалось отправить тестовое сообщение:\n{error_msg}")
            logger.error(f"❌ Ошибка тестирования Telegram: {error_msg}")

    def show(self):
        """Показ окна настроек"""
        # Обновление настроек перед показом
        self.update_settings_from_config()
        logger.info("✅ Окно настроек открыто")
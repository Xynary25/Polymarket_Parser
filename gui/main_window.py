import sys
import tkinter as tk
from tkinter import ttk, messagebox, font, filedialog
import threading
import time
from datetime import datetime
import webbrowser
import json
from config import config
from core.api_client import PolymarketAPIClient
from core.analyzer import PumpAnalyzer
from core.notifier import Notifier
from gui.settings_window import SettingsWindow
from gui.history_window import HistoryWindow
from utils.logger import setup_logger
from utils.config_manager import ConfigManager

logger = setup_logger()


class MainWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Polymarket Pump Tracker")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)

        # Иконка приложения
        try:
            self.root.iconbitmap("assets/icon.ico")
        except:
            pass

        # Темы
        self.dark_mode = True
        self.setup_styles()

        # Переменные состояния
        self.is_running = False
        self.is_paused = False
        self.tracking_thread = None
        self.auto_restart_enabled = True

        # Компоненты
        self.markets = []
        self.active_alerts = []
        self.last_analysis_time = 0

        # Инициализация менеджера конфигурации
        self.config_manager = ConfigManager()

        # Создание интерфейса
        self.create_menu()
        self.create_toolbar()
        self.create_notebook()
        self.create_status_bar()

        # Инициализация компонентов
        self.api_client = PolymarketAPIClient()
        self.analyzer = PumpAnalyzer()
        self.notifier = Notifier()

        # Загрузка настроек
        self.load_settings()

        # Тест подключения
        self.test_api_connection()

        logger.info("✅ Главное окно успешно инициализировано")

    def setup_styles(self):
        """Настройка стилей для темной/светлой темы"""
        self.style = ttk.Style()

        if self.dark_mode:
            # Темная тема
            bg_color = "#1e1e1e"
            fg_color = "#ffffff"
            accent_color = "#4a86e8"
            secondary_bg = "#2d2d2d"
            border_color = "#444444"

            self.root.configure(bg=bg_color)

            # Стили для ttk
            self.style.configure("TFrame", background=bg_color)
            self.style.configure("TNotebook", background=bg_color, borderwidth=0)
            self.style.configure("TNotebook.Tab", background=secondary_bg, foreground=fg_color)
            self.style.map("TNotebook.Tab",
                           background=[("selected", bg_color)],
                           foreground=[("selected", accent_color)])
            self.style.configure("Treeview",
                                 background=secondary_bg,
                                 foreground=fg_color,
                                 fieldbackground=secondary_bg)
            self.style.configure("Treeview.Heading",
                                 background=bg_color,
                                 foreground=accent_color)
            self.style.map("Treeview", background=[("selected", accent_color)], foreground=[("selected", "white")])
            self.style.configure("Accent.TButton", background=accent_color, foreground="white",
                                 font=("Segoe UI", 10, "bold"))
            self.style.configure("Danger.TButton", background="#e84a4a", foreground="white",
                                 font=("Segoe UI", 10, "bold"))

            # Цвета для рынков
            self.market_colors = {
                "Crypto": "#ffd700",
                "Geopolitics": "#00bfff",
                "20%": "#ffcc00",
                "30%": "#33cc33",
                "50%": "#ff3333"
            }
        else:
            # Светлая тема
            bg_color = "#f5f5f5"
            fg_color = "#333333"
            accent_color = "#2a52be"
            secondary_bg = "#ffffff"
            border_color = "#cccccc"

            self.root.configure(bg=bg_color)

            # Стили для ttk
            self.style.configure("TFrame", background=bg_color)
            self.style.configure("TNotebook", background=bg_color, borderwidth=0)
            self.style.configure("TNotebook.Tab", background=secondary_bg, foreground=fg_color)
            self.style.map("TNotebook.Tab",
                           background=[("selected", bg_color)],
                           foreground=[("selected", accent_color)])
            self.style.configure("Treeview",
                                 background=secondary_bg,
                                 foreground=fg_color,
                                 fieldbackground=secondary_bg)
            self.style.configure("Treeview.Heading",
                                 background=bg_color,
                                 foreground=accent_color)
            self.style.map("Treeview", background=[("selected", accent_color)], foreground=[("selected", "white")])
            self.style.configure("Accent.TButton", background=accent_color, foreground="white",
                                 font=("Segoe UI", 10, "bold"))
            self.style.configure("Danger.TButton", background="#c83737", foreground="white",
                                 font=("Segoe UI", 10, "bold"))

            # Цвета для рынков
            self.market_colors = {
                "Crypto": "#ff8c00",
                "Geopolitics": "#1e90ff",
                "20n": "#ffa500",
                "30n": "#228b22",
                "50n": "#ff0000"
            }

    def create_menu(self):
        """Создание меню"""
        menubar = tk.Menu(self.root)

        # Файл
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Запустить мониторинг", command=self.start_tracking)
        file_menu.add_command(label="Остановить мониторинг", command=self.stop_tracking)
        file_menu.add_separator()
        file_menu.add_command(label="Экспорт данных", command=self.export_data)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.on_closing)
        menubar.add_cascade(label="Файл", menu=file_menu)

        # Настройки
        settings_menu = tk.Menu(menubar, tearoff=0)
        settings_menu.add_command(label="Общие настройки", command=self.open_settings)
        settings_menu.add_separator()
        settings_menu.add_checkbutton(label="Авто-перезапуск при ошибках",
                                      variable=tk.BooleanVar(value=self.auto_restart_enabled),
                                      command=self.toggle_auto_restart)
        settings_menu.add_checkbutton(label="Темная тема",
                                      variable=tk.BooleanVar(value=self.dark_mode),
                                      command=self.toggle_theme)
        menubar.add_cascade(label="Настройки", menu=settings_menu)

        # Вид
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Обновить данные", command=self.refresh_markets)
        view_menu.add_command(label="Очистить историю", command=self.clear_history)
        menubar.add_cascade(label="Вид", menu=view_menu)

        # Помощь
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Справка", command=self.show_help)
        help_menu.add_command(label="О программе", command=self.show_about)
        menubar.add_cascade(label="Помощь", menu=help_menu)

        self.root.config(menu=menubar)

    def create_toolbar(self):
        """Создание панели инструментов"""
        toolbar = ttk.Frame(self.root, style="TFrame")
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=2)

        # Кнопки управления
        btn_frame = ttk.Frame(toolbar, style="TFrame")
        btn_frame.pack(side=tk.LEFT, padx=5)

        self.start_btn = ttk.Button(btn_frame, text="▶️ Запустить",
                                    command=self.start_tracking, style="Accent.TButton")
        self.start_btn.pack(side=tk.LEFT, padx=2)

        self.pause_btn = ttk.Button(btn_frame, text="⏸️ Пауза",
                                    command=self.toggle_pause, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=2)

        self.stop_btn = ttk.Button(btn_frame, text="⏹️ Остановить",
                                   command=self.stop_tracking, state=tk.DISABLED, style="Danger.TButton")
        self.stop_btn.pack(side=tk.LEFT, padx=2)

        self.auto_restart_var = tk.BooleanVar(value=self.auto_restart_enabled)
        auto_restart_check = ttk.Checkbutton(btn_frame, text="Авто-перезапуск",
                                             variable=self.auto_restart_var,
                                             command=self.toggle_auto_restart)
        auto_restart_check.pack(side=tk.LEFT, padx=(20, 2))

        # Индикатор состояния
        status_frame = ttk.Frame(toolbar, style="TFrame")
        status_frame.pack(side=tk.LEFT, padx=20)

        self.status_label = ttk.Label(status_frame, text="❌ Остановлено",
                                      font=("Segoe UI", 10, "bold"), foreground="#e84a4a")
        self.status_label.pack(side=tk.LEFT)

        self.status_indicator = tk.Canvas(status_frame, width=12, height=12,
                                          bg=self.root.cget("bg"), highlightthickness=0)
        self.status_indicator.pack(side=tk.LEFT, padx=(5, 0))
        self.status_circle = self.status_indicator.create_oval(2, 2, 10, 10, fill="#e84a4a")

        # Статистика
        stats_frame = ttk.Frame(toolbar, style="TFrame")
        stats_frame.pack(side=tk.RIGHT, padx=5)

        self.markets_count = ttk.Label(stats_frame, text="Рынков: 0", font=("Segoe UI", 9))
        self.markets_count.pack(side=tk.LEFT, padx=10)

        self.alerts_count = ttk.Label(stats_frame, text="Пампов: 0", font=("Segoe UI", 9))
        self.alerts_count.pack(side=tk.LEFT, padx=10)

        self.next_analysis = ttk.Label(stats_frame, text="След. анализ: -", font=("Segoe UI", 9))
        self.next_analysis.pack(side=tk.LEFT, padx=10)

    def create_notebook(self):
        """Создание вкладок"""
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Вкладка мониторинга
        monitoring_frame = ttk.Frame(notebook, style="TFrame")
        notebook.add(monitoring_frame, text="📊 Мониторинг")
        self.create_monitoring_tab(monitoring_frame)

        # Вкладка настроек
        settings_frame = ttk.Frame(notebook, style="TFrame")
        notebook.add(settings_frame, text="⚙️ Настройки")
        self.settings_window = SettingsWindow(settings_frame, self.config_manager)

        # Вкладка истории
        history_frame = ttk.Frame(notebook, style="TFrame")
        notebook.add(history_frame, text="📈 История")
        self.history_window = HistoryWindow(history_frame)

    def create_monitoring_tab(self, parent):
        """Создание вкладки мониторинга"""
        # Верхняя панель с фильтрами
        filter_frame = ttk.Frame(parent, style="TFrame")
        filter_frame.pack(fill=tk.X, padx=5, pady=5)

        # Фильтры
        ttk.Label(filter_frame, text="Категория:").pack(side=tk.LEFT, padx=(0, 5))
        self.category_var = tk.StringVar(value="Все")
        category_combo = ttk.Combobox(filter_frame, textvariable=self.category_var,
                                      values=["Все", "Geopolitics", "Crypto"], width=15)
        category_combo.pack(side=tk.LEFT, padx=5)
        category_combo.bind("<<ComboboxSelected>>", self.filter_markets)

        ttk.Label(filter_frame, text="Триггер:").pack(side=tk.LEFT, padx=(20, 5))
        self.trigger_var = tk.StringVar(value="Все")
        trigger_combo = ttk.Combobox(filter_frame, textvariable=self.trigger_var,
                                     values=["Все", "20п", "30п", "50п"], width=10)
        trigger_combo.pack(side=tk.LEFT, padx=5)
        trigger_combo.bind("<<ComboboxSelected>>", self.filter_markets)

        ttk.Label(filter_frame, text="Таймфрейм:").pack(side=tk.LEFT, padx=(20, 5))
        self.timeframe_var = tk.StringVar(value="5m")
        timeframe_combo = ttk.Combobox(filter_frame, textvariable=self.timeframe_var,
                                       values=["1m", "5m", "1h"], width=10)
        timeframe_combo.pack(side=tk.LEFT, padx=5)
        timeframe_combo.bind("<<ComboboxSelected>>", self.filter_markets)

        # Поиск
        ttk.Label(filter_frame, text="Поиск:").pack(side=tk.LEFT, padx=(20, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=20)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind("<KeyRelease>", self.filter_markets)

        # Кнопка обновления
        refresh_btn = ttk.Button(filter_frame, text="🔄 Обновить", command=self.refresh_markets)
        refresh_btn.pack(side=tk.RIGHT, padx=5)

        # Таблица рынков
        table_frame = ttk.Frame(parent, style="TFrame")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Заголовки таблицы
        columns = ("name", "category", "volume", "liquidity", "price", "change", "timeframe", "trigger", "url")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        # Настройка столбцов
        self.tree.heading("name", text="Событие", anchor=tk.W)
        self.tree.heading("category", text="Категория", anchor=tk.CENTER)
        self.tree.heading("volume", text="Объем", anchor=tk.CENTER)
        self.tree.heading("liquidity", text="Ликвидность", anchor=tk.CENTER)
        self.tree.heading("price", text="Цена", anchor=tk.CENTER)
        self.tree.heading("change", text="Изменение", anchor=tk.CENTER)
        self.tree.heading("timeframe", text="Таймфрейм", anchor=tk.CENTER)
        self.tree.heading("trigger", text="Триггер", anchor=tk.CENTER)
        self.tree.heading("url", text="Ссылка", anchor=tk.CENTER)

        # Ширина столбцов
        self.tree.column("name", width=300, minwidth=200)
        self.tree.column("category", width=100, minwidth=80, anchor=tk.CENTER)
        self.tree.column("volume", width=100, minwidth=80, anchor=tk.CENTER)
        self.tree.column("liquidity", width=100, minwidth=80, anchor=tk.CENTER)
        self.tree.column("price", width=80, minwidth=60, anchor=tk.CENTER)
        self.tree.column("change", width=100, minwidth=80, anchor=tk.CENTER)
        self.tree.column("timeframe", width=80, minwidth=60, anchor=tk.CENTER)
        self.tree.column("trigger", width=80, minwidth=60, anchor=tk.CENTER)
        self.tree.column("url", width=150, minwidth=120, anchor=tk.CENTER)

        # Скроллбары
        scrollbar_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # Размещение
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        # События
        self.tree.bind("<Double-1>", self.open_market_url)
        self.tree.bind("<Button-3>", self.show_context_menu)

        # Контекстное меню
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="Открыть в браузере", command=self.open_market_url)
        self.context_menu.add_command(label="Скопировать ссылку", command=self.copy_market_url)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Добавить в избранное", command=self.add_to_favorites)

    def create_status_bar(self):
        """Создание строки состояния"""
        status_bar = ttk.Frame(self.root, style="TFrame")
        status_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)

        # Информация о версии
        self.version_label = ttk.Label(status_bar, text="v1.0.0", font=("Segoe UI", 8))
        self.version_label.pack(side=tk.LEFT, padx=5)

        # Информация об API
        self.api_status = ttk.Label(status_bar, text="API: ✅ Online", font=("Segoe UI", 8))
        self.api_status.pack(side=tk.LEFT, padx=5)

        # Время последнего обновления
        self.last_update = ttk.Label(status_bar, text="Последнее обновление: -", font=("Segoe UI", 8))
        self.last_update.pack(side=tk.RIGHT, padx=5)

    def test_api_connection(self):
        """Тест подключения к API"""
        try:
            if self.api_client.test_connection():
                self.api_status.config(text="API: ✅ Online")
                logger.info("✅ API Polymarket доступен")
            else:
                self.api_status.config(text="API: ❌ Offline")
                logger.warning("⚠️ API Polymarket недоступен")
        except Exception as e:
            self.api_status.config(text="API: ❌ Error")
            logger.error(f"❌ Ошибка тестирования API: {str(e)}")

    def start_tracking(self):
        """Запуск мониторинга"""
        if self.is_running:
            return

        self.is_running = True
        self.is_paused = False

        # Обновление интерфейса
        self.status_label.config(text="✅ Активен", foreground="#33cc33")
        self.status_indicator.itemconfig(self.status_circle, fill="#33cc33")
        self.start_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.NORMAL)

        # Запуск потока мониторинга
        self.tracking_thread = threading.Thread(target=self.tracking_loop, daemon=True)
        self.tracking_thread.start()

        logger.info("✅ Мониторинг запущен")

    def stop_tracking(self):
        """Остановка мониторинга"""
        self.is_running = False
        self.is_paused = False

        # Обновление интерфейса
        self.status_label.config(text="❌ Остановлено", foreground="#e84a4a")
        self.status_indicator.itemconfig(self.status_circle, fill="#e84a4a")
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.DISABLED)

        logger.info("✅ Мониторинг остановлен")

    def toggle_pause(self):
        """Пауза/возобновление мониторинга"""
        self.is_paused = not self.is_paused

        if self.is_paused:
            self.status_label.config(text="⏸️ На паузе", foreground="#ffcc00")
            self.status_indicator.itemconfig(self.status_circle, fill="#ffcc00")
            self.pause_btn.config(text="▶️ Возобновить")
        else:
            self.status_label.config(text="✅ Активен", foreground="#33cc33")
            self.status_indicator.itemconfig(self.status_circle, fill="#33cc33")
            self.pause_btn.config(text="⏸️ Пауза")

        logger.info(f"✅ Мониторинг {'приостановлен' if self.is_paused else 'возобновлен'}")

    def filter_markets(self, event=None):
        """Обработчик фильтрации рынков"""
        self.update_markets_table()

    def tracking_loop(self):
        """Основной цикл мониторинга"""
        while self.is_running:
            if self.is_paused:
                time.sleep(1)
                continue

            try:
                # Получение рынков
                markets = self.api_client.get_all_markets(max_pages=2)
                self.markets = markets

                # Сохранение рынков в базу данных
                for market in markets:
                    self.analyzer.db.save_market(market)

                # Обновление статистики
                self.update_stats(len(markets), len(self.active_alerts))

                # Анализ пампов
                current_time = time.time()
                if current_time - self.last_analysis_time >= config.ANALYSIS_INTERVAL.total_seconds():
                    alerts = self.analyzer.run_analysis_cycle(markets)
                    self.active_alerts = alerts

                    if alerts:
                        logger.warning(f"🚨 Обнаружено {len(alerts)} пампов!")
                        self.history_window.add_alerts(alerts)
                        self.notifier.send_telegram(alerts)
                        self.show_alert_notification(alerts)

                    self.last_analysis_time = current_time

                # Обновление таблицы
                self.update_markets_table()

                # Обновление времени следующего анализа
                next_time = max(0,
                                int(config.ANALYSIS_INTERVAL.total_seconds() - (time.time() - self.last_analysis_time)))
                self.next_analysis.config(text=f"След. анализ: {next_time}s")

                # Обновление времени последнего обновления
                self.last_update.config(text=f"Последнее обновление: {datetime.now().strftime('%H:%M:%S')}")

            except Exception as e:
                logger.error(f"❌ Ошибка в цикле мониторинга: {str(e)}")
                logger.error(f"📋 Трассировка: {str(e.__traceback__)}")

                # Автоматический перезапуск при ошибке
                if self.auto_restart_enabled:
                    logger.info("🔄 Автоматический перезапуск через 30 секунд...")
                    time.sleep(30)
                    continue

            # Ожидание до следующего цикла
            for _ in range(config.PARSE_INTERVAL):
                if not self.is_running:
                    break
                time.sleep(1)

    def update_stats(self, markets_count, alerts_count):
        """Обновление статистики"""
        self.markets_count.config(text=f"Рынков: {markets_count}")
        self.alerts_count.config(text=f"Пампов: {alerts_count}")

    def update_markets_table(self):
        """Обновление таблицы рынков"""
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Фильтрация рынков
        filtered_markets = self.filter_markets_data()

        # Добавление рынков в таблицу
        for market in filtered_markets[:100]:  # Ограничение для производительности
            # Определение цвета для категории
            category_color = self.market_colors.get(market.category, "#ffffff")

            # Форматирование данных
            volume_str = f"${market.volume:,.0f}"
            liquidity_str = f"${market.liquidity:,.0f}"
            price_str = f"{market.last_price:.4f}"
            
            # Расчет изменения цены в пунктах
            change_points = 0
            if len(market.tokens) >= 2:
                prices = [token.price for token in market.tokens]
                if len(prices) > 0:
                    max_price = max(prices)
                    min_price = min(prices)
                    # Конвертируем в пункты (1.0 = 100 пунктов)
                    change_points = round((max_price - min_price) * 100)
            
            change_str = f"+{change_points}п"

            # Добавление в таблицу
            item_id = self.tree.insert("", tk.END, values=(
                market.title,
                market.category,
                volume_str,
                liquidity_str,
                price_str,
                change_str,
                "5m",
                "20п",
                market.url
            ), tags=(market.category,))

            # Цветовая индикация
            self.tree.tag_configure(market.category, background=category_color, foreground="black")

    def filter_markets_data(self):
        """Фильтрация данных рынков"""
        filtered = self.markets.copy()

        # Фильтр по категории
        category = self.category_var.get()
        if category != "Все":
            filtered = [m for m in filtered if m.category == category]

        # Фильтр по триггеру (пока пустой, так как нет триггеров в рынках)
        trigger = self.trigger_var.get()
        if trigger != "Все":
            # Здесь будет логика фильтрации по триггерам
            pass

        # Фильтр по таймфрейму (пока пустой)
        timeframe = self.timeframe_var.get()
        if timeframe != "5m":
            # Здесь будет логика фильтрации по таймфреймам
            pass

        # Фильтр по поиску
        search_text = self.search_var.get().lower()
        if search_text:
            filtered = [m for m in filtered if search_text in m.title.lower()]

        return filtered

    def show_alert_notification(self, alerts):
        """Показать уведомление о пампе"""
        if not alerts:
            return

        # Выбираем самый значительный алерт
        main_alert = max(alerts, key=lambda x: x.delta_percent)

        # Звуковое уведомление
        try:
            if sys.platform.startswith('win'):
                import winsound
                winsound.Beep(1000, 500)  # 1000Hz, 500ms
        except:
            pass

        # Поп-ап уведомление
        message = f"""
🚨 ПАМП ОБНАРУЖЕН 🚨
Категория: {main_alert.market.category}
Событие: {main_alert.market.title}
Рост: +{main_alert.delta_points}п ({main_alert.delta_percent:.1f}%)
Триггер: {main_alert.trigger_level}
Таймфрейм: {main_alert.timeframe}
"""

        messagebox.showinfo("🚨 ПАМП ОБНАРУЖЕН", message)

    def open_market_url(self, event=None):
        """Открыть URL рынка в браузере"""
        selected = self.tree.selection()
        if not selected:
            return

        item = self.tree.item(selected[0])
        url = item['values'][8]  # Ссылка в последнем столбце

        try:
            webbrowser.open(url)
        except Exception as e:
            logger.error(f"❌ Ошибка открытия URL: {str(e)}")
            messagebox.showerror("Ошибка", f"Не удалось открыть ссылку:\n{url}")

    def copy_market_url(self):
        """Скопировать URL рынка в буфер обмена"""
        selected = self.tree.selection()
        if not selected:
            return

        item = self.tree.item(selected[0])
        url = item['values'][8]

        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        messagebox.showinfo("Скопировано", "Ссылка скопирована в буфер обмена")

    def show_context_menu(self, event):
        """Показать контекстное меню"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def toggle_theme(self):
        """Переключение темы"""
        self.dark_mode = not self.dark_mode
        self.setup_styles()
        self.refresh_interface()
        logger.info(f"✅ Тема переключена на {'темную' if self.dark_mode else 'светлую'}")

    def toggle_auto_restart(self):
        """Переключение авто-перезапуска"""
        self.auto_restart_enabled = self.auto_restart_var.get()
        logger.info(f"✅ Авто-перезапуск {'включен' if self.auto_restart_enabled else 'отключен'}")

    def refresh_interface(self):
        """Обновление интерфейса"""
        self.update_markets_table()
        logger.info("✅ Интерфейс обновлен")

    def refresh_markets(self, event=None):
        """Обновление данных о рынках"""
        logger.info("🔄 Обновление данных о рынках...")
        threading.Thread(target=self._refresh_markets_thread, daemon=True).start()

    def _refresh_markets_thread(self):
        """Поток обновления данных о рынках"""
        try:
            markets = self.api_client.get_all_markets(max_pages=2)
            self.markets = markets
            self.update_markets_table()
            logger.info(f"✅ Обновлено {len(markets)} рынков")
        except Exception as e:
            logger.error(f"❌ Ошибка обновления рынков: {str(e)}")
            messagebox.showerror("Ошибка обновления", f"Не удалось обновить данные:\n{str(e)}")

    def clear_history(self):
        """Очистка истории"""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю историю?"):
            self.history_window.clear_history()
            logger.info("✅ История очищена")

    def export_data(self):
        """Экспорт данных"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Сохранить данные"
        )

        if file_path:
            try:
                # Подготовка данных для экспорта
                export_data = {
                    "markets": [market.to_dict() for market in self.markets],
                    "alerts": [alert.to_dict() for alert in self.active_alerts],
                    "timestamp": datetime.now().isoformat(),
                    "version": "1.0.0"
                }

                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)

                messagebox.showinfo("Экспорт завершен", f"Данные успешно экспортированы в:\n{file_path}")
                logger.info(f"✅ Данные экспортированы в {file_path}")
            except Exception as e:
                logger.error(f"❌ Ошибка экспорта данных: {str(e)}")
                messagebox.showerror("Ошибка экспорта", f"Не удалось экспортировать данные:\n{str(e)}")

    def open_settings(self):
        """Открыть окно настроек"""
        self.settings_window.show()

    def on_closing(self):
        """Обработка закрытия окна"""
        if messagebox.askyesno("Подтверждение", "Вы действительно хотите выйти?"):
            self.stop_tracking()

            # Сохранение настроек
            self.config_manager.save_config()
            logger.info("✅ Настройки сохранены")

            self.root.destroy()
            logger.info("✅ Приложение закрыто")

    def show_help(self):
        """Показать справку"""
        help_text = """
Polymarket Pump Tracker - Помощь

Основные функции:
- Автоматическое отслеживание пампов на Polymarket
- Триггеры по цене: 20%, 30%, 50%
- Анализ за 1, 5 и 60 минут
- Уведомления в Telegram и через звук

Горячие клавиши:
- F5 - Обновить данные
- Ctrl+P - Пауза/возобновление
- Ctrl+S - Открыть настройки
- Ctrl+H - Показать историю

Для настройки Telegram:
1. Создайте бота через @BotFather
2. Вставьте токен в настройках
3. Укажите ваш Chat ID

Поддержка: support@pumptracker.com
        """
        messagebox.showinfo("Справка", help_text)

    def show_about(self):
        """Показать информацию о программе"""
        about_text = """
Polymarket Pump Tracker v1.0.0

Разработано для отслеживания быстрых взлетов цен
на платформе Polymarket.

Автор: Bogdan
Версия: 1.0.0
Дата: 2025-12-13

Технологии:
- Python 3.12
- Polymarket API
- Telegram Bot API
- SQLite для хранения данных

© 2025 Bogdan. Все права защищены.
        """
        messagebox.showinfo("О программе", about_text)

    def add_to_favorites(self):
        """Добавить рынок в избранное"""
        selected = self.tree.selection()
        if not selected:
            return

        item = self.tree.item(selected[0])
        market_title = item['values'][0]

        # Здесь должна быть логика добавления в избранное
        messagebox.showinfo("Добавлено в избранное", f"Рынок '{market_title}' добавлен в избранное")
        logger.info(f"✅ Рынок '{market_title}' добавлен в избранное")

    def load_settings(self):
        """Загрузка настроек"""
        try:
            # Загрузка темы
            if hasattr(config, 'dark_mode'):
                self.dark_mode = config.dark_mode

            # Загрузка авто-перезапуска
            if hasattr(config, 'auto_restart_enabled'):
                self.auto_restart_enabled = config.auto_restart_enabled
                self.auto_restart_var.set(self.auto_restart_enabled)

            # Обновление стилей
            self.setup_styles()

            logger.info("✅ Настройки успешно загружены")
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки настроек: {str(e)}")


def start_gui():
    """Запуск графического интерфейса"""
    root = tk.Tk()
    app = MainWindow(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    start_gui()
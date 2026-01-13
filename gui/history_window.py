import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
from datetime import datetime
import time
import os
from config import config
from utils.logger import setup_logger
from storage.models import PumpAlert

logger = setup_logger()


class HistoryWindow:
    def __init__(self, parent):
        self.parent = parent
        self.alerts = []
        self.create_widgets()

    def create_widgets(self):
        """Создание виджетов окна истории"""
        # Основной фрейм
        main_frame = ttk.Frame(self.parent, style="TFrame", padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Панель инструментов
        toolbar_frame = ttk.Frame(main_frame, style="TFrame")
        toolbar_frame.pack(fill=tk.X, pady=5)

        ttk.Label(toolbar_frame, text="Фильтр по дате:").pack(side=tk.LEFT, padx=(0, 5))
        self.date_var = tk.StringVar(value="Все время")
        date_combo = ttk.Combobox(toolbar_frame, textvariable=self.date_var,
                                  values=["Все время", "Сегодня", "Последние 7 дней", "Последние 30 дней"], width=15)
        date_combo.pack(side=tk.LEFT, padx=5)
        date_combo.bind("<<ComboboxSelected>>", self.filter_history)

        ttk.Label(toolbar_frame, text="Категория:").pack(side=tk.LEFT, padx=(20, 5))
        self.category_var = tk.StringVar(value="Все")
        category_combo = ttk.Combobox(toolbar_frame, textvariable=self.category_var,
                                      values=["Все", "Geopolitics", "Crypto"], width=15)
        category_combo.pack(side=tk.LEFT, padx=5)
        category_combo.bind("<<ComboboxSelected>>", self.filter_history)

        ttk.Label(toolbar_frame, text="Триггер:").pack(side=tk.LEFT, padx=(20, 5))
        self.trigger_var = tk.StringVar(value="Все")
        trigger_combo = ttk.Combobox(toolbar_frame, textvariable=self.trigger_var,
                                     values=["Все", "20%", "30%", "50%"], width=10)
        trigger_combo.pack(side=tk.LEFT, padx=5)
        trigger_combo.bind("<<ComboboxSelected>>", self.filter_history)

        ttk.Label(toolbar_frame, text="Поиск:").pack(side=tk.LEFT, padx=(20, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(toolbar_frame, textvariable=self.search_var, width=20)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind("<KeyRelease>", self.filter_history)

        refresh_btn = ttk.Button(toolbar_frame, text="🔄 Обновить", command=self.refresh_history)
        refresh_btn.pack(side=tk.RIGHT, padx=5)

        # Таблица истории
        table_frame = ttk.Frame(main_frame, style="TFrame")
        table_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        # Заголовки таблицы
        columns = ("time", "market", "category", "trigger", "delta", "timeframe", "volume")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        # Настройка столбцов
        self.tree.heading("time", text="Время", anchor=tk.CENTER)
        self.tree.heading("market", text="Событие", anchor=tk.W)
        self.tree.heading("category", text="Категория", anchor=tk.CENTER)
        self.tree.heading("trigger", text="Триггер", anchor=tk.CENTER)
        self.tree.heading("delta", text="Рост", anchor=tk.CENTER)
        self.tree.heading("timeframe", text="Таймфрейм", anchor=tk.CENTER)
        self.tree.heading("volume", text="Объем", anchor=tk.CENTER)

        # Ширина столбцов
        self.tree.column("time", width=150, minwidth=120, anchor=tk.CENTER)
        self.tree.column("market", width=300, minwidth=200)
        self.tree.column("category", width=100, minwidth=80, anchor=tk.CENTER)
        self.tree.column("trigger", width=80, minwidth=60, anchor=tk.CENTER)
        self.tree.column("delta", width=80, minwidth=60, anchor=tk.CENTER)
        self.tree.column("timeframe", width=80, minwidth=60, anchor=tk.CENTER)
        self.tree.column("volume", width=100, minwidth=80, anchor=tk.CENTER)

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

        # Кнопки управления
        btn_frame = ttk.Frame(main_frame, style="TFrame")
        btn_frame.pack(fill=tk.X, pady=10)

        export_btn = ttk.Button(btn_frame, text="📤 Экспорт в CSV", command=self.export_history)
        export_btn.pack(side=tk.LEFT, padx=5)

        clear_btn = ttk.Button(btn_frame, text="🧹 Очистить историю", command=self.clear_history_confirmation)
        clear_btn.pack(side=tk.LEFT, padx=5)

        # Загрузка истории после создания виджетов
        self.load_history()

    def add_alerts(self, alerts):
        """Добавление алертов в историю"""
        self.alerts.extend(alerts)
        self.update_history_table()
        self.save_history()

    def update_history_table(self):
        """Обновление таблицы истории"""
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Фильтрация алертов
        filtered_alerts = self.filter_alerts()

        # Добавление алертов в таблицу
        for alert in filtered_alerts:
            time_str = datetime.fromtimestamp(alert.analysis_time).strftime('%Y-%m-%d %H:%M:%S')
            delta_str = f"+{alert.delta_percent:.1f}%"
            volume_str = f"${alert.market.volume:,.0f}"

            # Определение цвета для триггера
            tag = ""
            if alert.trigger_level == "20%":
                tag = "warning"
            elif alert.trigger_level == "30%":
                tag = "info"
            elif alert.trigger_level == "50%":
                tag = "success"

            self.tree.insert("", tk.END, values=(
                time_str,
                alert.market.title,
                alert.market.category,
                alert.trigger_level,
                delta_str,
                alert.timeframe,
                volume_str
            ), tags=(tag,))

        # Настройка тегов для цветов
        self.tree.tag_configure("warning", background="#fffacd")
        self.tree.tag_configure("info", background="#d1ecf1")
        self.tree.tag_configure("success", background="#d4edda")

    def filter_alerts(self):
        """Фильтрация алертов по критериям"""
        filtered = self.alerts.copy()

        # Фильтр по дате
        date_filter = self.date_var.get()
        current_time = time.time()

        if date_filter == "Сегодня":
            cutoff = current_time - 86400  # 24 часа
            filtered = [a for a in filtered if a.analysis_time >= cutoff]
        elif date_filter == "Последние 7 дней":
            cutoff = current_time - 604800  # 7 дней
            filtered = [a for a in filtered if a.analysis_time >= cutoff]
        elif date_filter == "Последние 30 дней":
            cutoff = current_time - 2592000  # 30 дней
            filtered = [a for a in filtered if a.analysis_time >= cutoff]

        # Фильтр по категории
        category = self.category_var.get()
        if category != "Все":
            filtered = [a for a in filtered if a.market.category == category]

        # Фильтр по триггеру
        trigger = self.trigger_var.get()
        if trigger != "Все":
            filtered = [a for a in filtered if a.trigger_level == trigger]

        # Фильтр по поиску
        search_text = self.search_var.get().lower()
        if search_text:
            filtered = [a for a in filtered if search_text in a.market.title.lower()]

        return filtered

    def filter_history(self, event=None):
        """Фильтрация истории"""
        self.update_history_table()

    def refresh_history(self):
        """Обновление истории"""
        logger.info("🔄 Обновление истории...")
        self.load_history()
        self.update_history_table()
        logger.info("✅ История обновлена")

    def load_history(self):
        """Загрузка истории из файла"""
        try:
            history_file = "data/alerts_history.json"
            if os.path.exists(history_file):
                with open(history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # Преобразование данных в объекты PumpAlert
                self.alerts = []
                for item in data:
                    # Создание временного объекта Market
                    market = type('Market', (), {
                        'id': item.get('market_id', ''),
                        'title': item.get('market_title', 'Unknown Market'),
                        'category': item.get('market_category', 'Unknown'),
                        'volume': item.get('market_volume', 0),
                        'url': item.get('market_url', ''),
                        'liquidity': item.get('market_liquidity', 0),
                        'last_price': item.get('last_price', 0.5)
                    })

                    # Создание объекта PumpAlert
                    alert = PumpAlert(
                        market=market,
                        delta_percent=item.get('delta_percent', 0),
                        timeframe=item.get('timeframe', '5m'),
                        trigger_level=item.get('trigger_level', '20%'),
                        analysis_time=item.get('analysis_time', time.time()),
                        start_price=item.get('start_price', 0),
                        end_price=item.get('end_price', 0),
                        screenshot_path=item.get('screenshot_path'),
                        price_history=[],
                        graph_analysis={}
                    )
                    self.alerts.append(alert)

                logger.info(f"✅ Загружено {len(self.alerts)} записей из истории")
            else:
                self.alerts = []
                logger.info("ℹ️ Файл истории не найден, создана пустая история")
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки истории: {str(e)}")
            self.alerts = []

    def save_history(self):
        """Сохранение истории в файл"""
        try:
            history_file = "data/alerts_history.json"
            os.makedirs(os.path.dirname(history_file), exist_ok=True)

            # Преобразование алертов в JSON-совместимый формат
            data = []
            for alert in self.alerts[-1000:]:  # Ограничиваем размер истории
                data.append({
                    "market_id": alert.market.id,
                    "market_title": alert.market.title,
                    "market_category": alert.market.category,
                    "market_volume": alert.market.volume,
                    "market_url": getattr(alert.market, 'url', ''),
                    "delta_percent": alert.delta_percent,
                    "timeframe": alert.timeframe,
                    "trigger_level": alert.trigger_level,
                    "analysis_time": alert.analysis_time,
                    "start_price": alert.start_price,
                    "end_price": alert.end_price,
                    "screenshot_path": alert.screenshot_path
                })

            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            logger.info(f"✅ Сохранено {len(data)} записей в историю")
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения истории: {str(e)}")

    def clear_history_confirmation(self):
        """Подтверждение очистки истории"""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю историю?"):
            self.clear_history()

    def clear_history(self):
        """Очистка истории"""
        self.alerts = []
        self.update_history_table()
        self.save_history()
        logger.info("✅ История очищена")

    def export_history(self):
        """Экспорт истории в CSV"""
        if not self.alerts:
            messagebox.showinfo("Экспорт", "История пуста, нечего экспортировать")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Сохранить историю как CSV"
        )

        if file_path:
            try:
                import csv

                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)

                    # Заголовки
                    writer.writerow([
                        "Время", "Событие", "Категория", "Триггер",
                        "Рост (%)", "Таймфрейм", "Объем ($)",
                        "Начальная цена", "Конечная цена"
                    ])

                    # Данные
                    for alert in self.alerts:
                        writer.writerow([
                            datetime.fromtimestamp(alert.analysis_time).strftime('%Y-%m-%d %H:%M:%S'),
                            alert.market.title,
                            alert.market.category,
                            alert.trigger_level,
                            f"{alert.delta_percent:.2f}",
                            alert.timeframe,
                            f"{alert.market.volume:,.2f}",
                            f"{alert.start_price:.4f}",
                            f"{alert.end_price:.4f}"
                        ])

                messagebox.showinfo("Экспорт завершен", f"История успешно экспортирована в:\n{file_path}")
                logger.info(f"✅ История экспортирована в {file_path}")
            except Exception as e:
                logger.error(f"❌ Ошибка экспорта истории: {str(e)}")
                messagebox.showerror("Ошибка экспорта", f"Не удалось экспортировать историю:\n{str(e)}")


# Функция для создания окна истории (для использования из других модулей)
def create_history_window(parent):
    return HistoryWindow(parent)
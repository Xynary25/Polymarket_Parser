import tkinter as tk
from tkinter import ttk, font
import time
from datetime import datetime
import threading
from config import config


class ColorProgressBar(ttk.Frame):
    """Цветной прогресс-бар с анимацией"""

    def __init__(self, parent, width=200, height=20, **kwargs):
        super().__init__(parent, **kwargs)
        self.width = width
        self.height = height
        self.progress = 0

        # Конфигурация стилей
        style = ttk.Style()
        style.configure("Color.Horizontal.TProgressbar",
                        troughcolor=config.COLORS['BACKGROUND'],
                        background=config.COLORS['ACCENT'],
                        borderwidth=0)

        # Создание прогресс-бара
        self.bar = ttk.Progressbar(self,
                                   style="Color.Horizontal.TProgressbar",
                                   length=width,
                                   mode='determinate')
        self.bar.pack(fill=tk.X, padx=2, pady=2)

        # Текстовый лейбл
        self.label = ttk.Label(self, text="0%", font=("Segoe UI", 8))
        self.label.pack(anchor=tk.CENTER)

        self.set_progress(0)

    def set_progress(self, value):
        """Установка прогресса"""
        self.progress = max(0, min(100, value))
        self.bar['value'] = self.progress
        self.label.config(text=f"{self.progress}%")

        # Изменение цвета в зависимости от прогресса
        if self.progress < 30:
            color = config.COLORS['WARNING']
        elif self.progress < 70:
            color = config.COLORS['ACCENT']
        else:
            color = config.COLORS['SUCCESS']

        style = ttk.Style()
        style.configure("Color.Horizontal.TProgressbar", background=color)

    def animate_progress(self, target_value, duration=1.0):
        """Анимация прогресса"""

        def animation_thread():
            start_value = self.progress
            steps = 20
            step_value = (target_value - start_value) / steps
            delay = duration / steps

            for _ in range(steps):
                new_value = self.progress + step_value
                self.set_progress(new_value)
                time.sleep(delay)

            self.set_progress(target_value)

        threading.Thread(target=animation_thread, daemon=True).start()


class MarketCard(ttk.Frame):
    """Карточка рынка с подробной информацией"""

    def __init__(self, parent, market_data=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.market_data = market_data
        self.create_widgets()
        if market_data:
            self.update_data(market_data)

    def create_widgets(self):
        """Создание виджетов карточки"""
        # Заголовок
        header_frame = ttk.Frame(self)
        header_frame.pack(fill=tk.X, padx=5, pady=(5, 2))

        self.title_label = ttk.Label(header_frame, text="", font=("Segoe UI", 10, "bold"))
        self.title_label.pack(side=tk.LEFT)

        self.category_label = ttk.Label(header_frame, text="", font=("Segoe UI", 8, "bold"))
        self.category_label.pack(side=tk.RIGHT)

        # Цены
        price_frame = ttk.Frame(self)
        price_frame.pack(fill=tk.X, padx=5, pady=2)

        ttk.Label(price_frame, text="Текущая цена:", font=("Segoe UI", 8)).pack(side=tk.LEFT)
        self.price_label = ttk.Label(price_frame, text="0.0000", font=("Segoe UI", 10, "bold"))
        self.price_label.pack(side=tk.LEFT, padx=(10, 0))

        # Объем и ликвидность
        stats_frame = ttk.Frame(self)
        stats_frame.pack(fill=tk.X, padx=5, pady=2)

        self.volume_label = ttk.Label(stats_frame, text="Объем: $0", font=("Segoe UI", 8))
        self.volume_label.pack(side=tk.LEFT, padx=(0, 10))

        self.liquidity_label = ttk.Label(stats_frame, text="Ликвидность: $0", font=("Segoe UI", 8))
        self.liquidity_label.pack(side=tk.LEFT)

        # Прогресс-бары
        progress_frame = ttk.Frame(self)
        progress_frame.pack(fill=tk.X, padx=5, pady=(5, 2))

        ttk.Label(progress_frame, text="24ч Изменение:", font=("Segoe UI", 8)).grid(row=0, column=0, sticky=tk.W)
        self.change_bar = ColorProgressBar(progress_frame, width=150)
        self.change_bar.grid(row=0, column=1, padx=(5, 0), sticky=tk.EW)
        progress_frame.columnconfigure(1, weight=1)

        # Ссылка
        link_frame = ttk.Frame(self)
        link_frame.pack(fill=tk.X, padx=5, pady=2)

        self.url_label = ttk.Label(link_frame, text="Ссылка", foreground=config.COLORS['ACCENT'], cursor="hand2")
        self.url_label.pack(side=tk.LEFT)
        self.url_label.bind("<Button-1>", self.open_url)

        # Разделитель
        separator = ttk.Separator(self, orient=tk.HORIZONTAL)
        separator.pack(fill=tk.X, padx=5, pady=5)

    def update_data(self, market_data):
        """Обновление данных карточки"""
        self.market_data = market_data

        # Обновление заголовка
        title = market_data.title[:50] + "..." if len(market_data.title) > 50 else market_data.title
        self.title_label.config(text=title)

        # Обновление категории
        category_color = config.COLORS.get(market_data.category.upper(), config.COLORS['ACCENT'])
        self.category_label.config(text=market_data.category, foreground=category_color)

        # Обновление цены
        self.price_label.config(text=f"{market_data.last_price:.4f}")

        # Обновление статистики
        self.volume_label.config(text=f"Объем: ${market_data.volume:,.0f}")
        self.liquidity_label.config(text=f"Ликвидность: ${market_data.liquidity:,.0f}")

        # Обновление прогресс-бара (имитация 24ч изменения)
        change_percent = (market_data.last_price - 0.5) * 200  # Примерный расчет
        self.change_bar.set_progress(abs(min(100, change_percent)))

        if change_percent > 0:
            self.change_bar.label.config(foreground=config.COLORS['SUCCESS'])
        else:
            self.change_bar.label.config(foreground=config.COLORS['DANGER'])

        # Обновление ссылки
        self.url_label.config(text=market_data.url[:40] + "..." if len(market_data.url) > 40 else market_data.url)

    def open_url(self, event=None):
        """Открытие URL в браузере"""
        if self.market_data and hasattr(self.market_data, 'url'):
            import webbrowser
            webbrowser.open(self.market_data.url)


class AlertCard(ttk.Frame):
    """Карточка алерта с детальной информацией"""

    def __init__(self, parent, alert_data=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.alert_data = alert_data
        self.create_widgets()
        if alert_data:
            self.update_data(alert_data)

    def create_widgets(self):
        """Создание виджетов карточки"""
        # Заголовок с иконкой
        header_frame = ttk.Frame(self)
        header_frame.pack(fill=tk.X, padx=5, pady=(5, 2))

        self.icon_label = ttk.Label(header_frame, text="🚨", font=("Segoe UI", 14))
        self.icon_label.pack(side=tk.LEFT, padx=(0, 5))

        self.title_label = ttk.Label(header_frame, text="", font=("Segoe UI", 11, "bold"))
        self.title_label.pack(side=tk.LEFT)

        # Время и триггер
        time_frame = ttk.Frame(self)
        time_frame.pack(fill=tk.X, padx=5, pady=2)

        self.time_label = ttk.Label(time_frame, text="", font=("Segoe UI", 8))
        self.time_label.pack(side=tk.LEFT)

        self.trigger_label = ttk.Label(time_frame, text="", font=("Segoe UI", 8, "bold"))
        self.trigger_label.pack(side=tk.RIGHT)

        # Категория и таймфрейм
        category_frame = ttk.Frame(self)
        category_frame.pack(fill=tk.X, padx=5, pady=2)

        self.category_label = ttk.Label(category_frame, text="Категория: ", font=("Segoe UI", 8, "bold"))
        self.category_label.pack(side=tk.LEFT)

        self.timeframe_label = ttk.Label(category_frame, text="Таймфрейм: ", font=("Segoe UI", 8, "bold"))
        self.timeframe_label.pack(side=tk.RIGHT)

        # Изменение цены
        price_frame = ttk.Frame(self)
        price_frame.pack(fill=tk.X, padx=5, pady=2)

        ttk.Label(price_frame, text="Начальная цена:", font=("Segoe UI", 8)).grid(row=0, column=0, sticky=tk.W)
        self.start_price_label = ttk.Label(price_frame, text="0.0000", font=("Segoe UI", 8))
        self.start_price_label.grid(row=0, column=1, sticky=tk.E)

        ttk.Label(price_frame, text="Конечная цена:", font=("Segoe UI", 8)).grid(row=1, column=0, sticky=tk.W)
        self.end_price_label = ttk.Label(price_frame, text="0.0000", font=("Segoe UI", 8, "bold"))
        self.end_price_label.grid(row=1, column=1, sticky=tk.E)

        ttk.Label(price_frame, text="Изменение:", font=("Segoe UI", 8, "bold")).grid(row=2, column=0, sticky=tk.W)
        self.change_label = ttk.Label(price_frame, text="+0.00%", font=("Segoe UI", 10, "bold"))
        self.change_label.grid(row=2, column=1, sticky=tk.E)

        # Кнопки действий
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=(5, 2))

        self.open_btn = ttk.Button(btn_frame, text="Открыть в браузере", width=20)
        self.open_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.screenshot_btn = ttk.Button(btn_frame, text="Показать скриншот", width=20)
        self.screenshot_btn.pack(side=tk.RIGHT)

        # Разделитель
        separator = ttk.Separator(self, orient=tk.HORIZONTAL)
        separator.pack(fill=tk.X, padx=5, pady=5)

    def update_data(self, alert_data):
        """Обновление данных карточки"""
        self.alert_data = alert_data

        # Обновление заголовка
        title = alert_data.market.title[:45] + "..." if len(alert_data.market.title) > 45 else alert_data.market.title
        self.title_label.config(text=title)

        # Обновление времени
        time_str = datetime.fromtimestamp(alert_data.analysis_time).strftime('%Y-%m-%d %H:%M:%S')
        self.time_label.config(text=f"Время: {time_str}")

        # Обновление триггера
        trigger_text = f"Триггер: {alert_data.trigger_level}"
        trigger_color = config.COLORS.get(alert_data.trigger_level.replace('%', ''), config.COLORS['ACCENT'])
        self.trigger_label.config(text=trigger_text, foreground=trigger_color)

        # Обновление категории
        category_text = f"Категория: {alert_data.market.category}"
        category_color = config.COLORS.get(alert_data.market.category.upper(), config.COLORS['ACCENT'])
        self.category_label.config(text=category_text, foreground=category_color)

        # Обновление таймфрейма
        self.timeframe_label.config(text=f"Таймфрейм: {alert_data.timeframe}")

        # Обновление цен
        self.start_price_label.config(text=f"{alert_data.start_price:.4f}")
        self.end_price_label.config(text=f"{alert_data.end_price:.4f}")

        # Обновление изменения
        change_text = f"+{alert_data.delta_percent:.2f}%"
        change_color = config.COLORS['SUCCESS'] if alert_data.delta_percent > 0 else config.COLORS['DANGER']
        self.change_label.config(text=change_text, foreground=change_color)

        # Настройка иконки
        if alert_data.trigger_level == "50%":
            self.icon_label.config(text="🔥")
        elif alert_data.trigger_level == "30%":
            self.icon_label.config(text="⚡")
        else:
            self.icon_label.config(text="📈")


class SearchableCombobox(ttk.Frame):
    """Комбобокс с возможностью поиска"""

    def __init__(self, parent, values=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.values = values or []
        self.filtered_values = self.values.copy()
        self.selected_value = tk.StringVar()

        # Создание виджетов
        self.combobox = ttk.Combobox(self, textvariable=self.selected_value, state='readonly')
        self.combobox.pack(fill=tk.X, expand=True)

        # Кнопка очистки
        self.clear_btn = ttk.Button(self, text="×", width=3)
        self.clear_btn.pack(side=tk.RIGHT, padx=(2, 0))
        self.clear_btn.config(command=self.clear_selection)

        # Обработчики событий
        self.selected_value.trace('w', self.on_selection_change)
        self.combobox.bind('<KeyRelease>', self.on_key_release)

        # Обновление значений
        self.update_values()

    def update_values(self, values=None):
        """Обновление списка значений"""
        if values is not None:
            self.values = values
            self.filtered_values = values.copy()
        self.combobox['values'] = self.filtered_values

    def on_key_release(self, event):
        """Обработка нажатия клавиш"""
        search_text = self.selected_value.get().lower()

        if search_text:
            self.filtered_values = [v for v in self.values if search_text in v.lower()]
        else:
            self.filtered_values = self.values.copy()

        self.combobox['values'] = self.filtered_values

        # Автооткрытие выпадающего списка
        if event.keysym not in ('Up', 'Down', 'Return'):
            self.combobox.event_generate('<Button-1>')

    def on_selection_change(self, *args):
        """Обработка изменения выбора"""
        current_value = self.selected_value.get()
        if current_value and current_value not in self.values:
            # Если введено значение, которого нет в списке, очищаем выбор
            self.selected_value.set('')

    def clear_selection(self):
        """Очистка выбора"""
        self.selected_value.set('')
        self.filtered_values = self.values.copy()
        self.combobox['values'] = self.filtered_values

    def get(self):
        """Получение выбранного значения"""
        return self.selected_value.get()

    def set(self, value):
        """Установка значения"""
        self.selected_value.set(value)


class NotificationBanner(ttk.Frame):
    """Баннер для уведомлений"""

    def __init__(self, parent, message="", type="info", duration=5000, **kwargs):
        super().__init__(parent, **kwargs)
        self.duration = duration
        self.type = type

        # Настройка стилей в зависимости от типа
        if type == "success":
            bg_color = "#d4edda"
            fg_color = "#155724"
            icon = "✅"
        elif type == "warning":
            bg_color = "#fff3cd"
            fg_color = "#856404"
            icon = "⚠️"
        elif type == "error":
            bg_color = "#f8d7da"
            fg_color = "#721c24"
            icon = "❌"
        else:  # info
            bg_color = "#d1ecf1"
            fg_color = "#0c5460"
            icon = "ℹ️"

        self.configure(style="Notification.TFrame")

        # Создание виджетов
        icon_label = ttk.Label(self, text=icon, font=("Segoe UI", 12), foreground=fg_color)
        icon_label.pack(side=tk.LEFT, padx=(10, 5))

        message_label = ttk.Label(self, text=message, font=("Segoe UI", 9), foreground=fg_color)
        message_label.pack(side=tk.LEFT, padx=5)

        close_btn = ttk.Button(self, text="×", width=3, style="Close.TButton")
        close_btn.pack(side=tk.RIGHT, padx=(5, 10))
        close_btn.config(command=self.hide)

        # Автоматическое скрытие
        self.after(duration, self.hide)

    def show(self):
        """Показ баннера"""
        self.pack(fill=tk.X, padx=10, pady=5)

    def hide(self):
        """Скрытие баннера"""
        self.pack_forget()


class LiveChart(tk.Canvas):
    """Живой график для отображения цен"""

    def __init__(self, parent, width=400, height=200, **kwargs):
        super().__init__(parent, width=width, height=height, **kwargs)
        self.width = width
        self.height = height
        self.data_points = []
        self.max_points = 50
        self.grid_lines = 10

        # Настройка холста
        self.configure(bg=config.COLORS['BACKGROUND'], highlightthickness=0)

        # Отрисовка сетки
        self.draw_grid()

        # Запуск обновления данных
        self.update_chart()

    def draw_grid(self):
        """Отрисовка сетки"""
        # Вертикальные линии
        for i in range(self.grid_lines + 1):
            x = i * (self.width / self.grid_lines)
            self.create_line(x, 0, x, self.height, fill="#444444", dash=(2, 4))

        # Горизонтальные линии
        for i in range(self.grid_lines + 1):
            y = i * (self.height / self.grid_lines)
            self.create_line(0, y, self.width, y, fill="#444444", dash=(2, 4))

        # Оси
        self.create_line(0, self.height / 2, self.width, self.height / 2, fill="#888888", width=1)
        self.create_line(self.width / 2, 0, self.width / 2, self.height, fill="#888888", width=1)

    def add_data_point(self, value):
        """Добавление точки данных"""
        self.data_points.append(value)
        if len(self.data_points) > self.max_points:
            self.data_points.pop(0)

    def update_chart(self):
        """Обновление графика"""
        self.delete("data_line")

        if len(self.data_points) > 1:
            # Нормализация данных для отображения
            min_val = min(self.data_points)
            max_val = max(self.data_points)
            range_val = max_val - min_val or 1

            # Отрисовка линии
            points = []
            for i, value in enumerate(self.data_points):
                x = i * (self.width / (len(self.data_points) - 1))
                y = self.height - ((value - min_val) / range_val) * self.height * 0.8 - self.height * 0.1
                points.extend([x, y])

            # Определение цвета линии в зависимости от тренда
            color = config.COLORS['SUCCESS'] if self.data_points[-1] > self.data_points[0] else config.COLORS['DANGER']

            self.create_line(points, tags="data_line", fill=color, width=2, smooth=True)

        # Планирование следующего обновления
        self.after(1000, self.update_chart)

    def set_data(self, data):
        """Установка данных для графика"""
        self.data_points = data[-self.max_points:]
        self.update_chart()


class AnimatedButton(ttk.Button):
    """Анимированная кнопка"""

    def __init__(self, parent, text="", command=None, style="Accent.TButton", **kwargs):
        super().__init__(parent, text=text, command=command, style=style, **kwargs)
        self.original_style = style
        self.is_hover = False
        self.is_pressed = False

        # Привязка событий
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<ButtonPress-1>", self.on_press)
        self.bind("<ButtonRelease-1>", self.on_release)

    def on_enter(self, event):
        """Обработка наведения"""
        self.is_hover = True
        self.configure(style="Hover.TButton")

    def on_leave(self, event):
        """Обработка ухода курсора"""
        self.is_hover = False
        self.is_pressed = False
        self.configure(style=self.original_style)

    def on_press(self, event):
        """Обработка нажатия"""
        self.is_pressed = True
        self.configure(style="Pressed.TButton")

    def on_release(self, event):
        """Обработка отпускания"""
        self.is_pressed = False
        if self.is_hover:
            self.configure(style="Hover.TButton")
        else:
            self.configure(style=self.original_style)


class DashboardCard(ttk.Frame):
    """Карточка для дашборда с иконкой и статистикой"""

    def __init__(self, parent, title="", value="", icon="📊", trend=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.title = title
        self.value = value
        self.icon = icon
        self.trend = trend

        self.create_widgets()
        self.update_data(title, value, icon, trend)

    def create_widgets(self):
        """Создание виджетов карточки"""
        self.configure(style="Card.TFrame")

        # Иконка
        self.icon_label = ttk.Label(self, text="", font=("Segoe UI", 24))
        self.icon_label.pack(pady=(10, 5))

        # Заголовок
        self.title_label = ttk.Label(self, text="", font=("Segoe UI", 10))
        self.title_label.pack()

        # Значение
        self.value_label = ttk.Label(self, text="", font=("Segoe UI", 18, "bold"))
        self.value_label.pack(pady=5)

        # Тренд
        self.trend_frame = ttk.Frame(self)
        self.trend_frame.pack(pady=(0, 10))

        self.trend_label = ttk.Label(self.trend_frame, text="")
        self.trend_label.pack(side=tk.LEFT)

        self.trend_value = ttk.Label(self.trend_frame, text="")
        self.trend_value.pack(side=tk.LEFT, padx=(5, 0))

    def update_data(self, title=None, value=None, icon=None, trend=None):
        """Обновление данных карточки"""
        if title is not None:
            self.title = title
            self.title_label.config(text=title)

        if value is not None:
            self.value = value
            self.value_label.config(text=value)

        if icon is not None:
            self.icon = icon
            self.icon_label.config(text=icon)

        if trend is not None:
            self.trend = trend
            self.update_trend(trend)

    def update_trend(self, trend):
        """Обновление тренда"""
        if trend is None:
            self.trend_frame.pack_forget()
            return

        self.trend_frame.pack(pady=(0, 10))

        if trend > 0:
            self.trend_label.config(text="↑", foreground=config.COLORS['SUCCESS'])
            self.trend_value.config(text=f"+{trend:.1f}%", foreground=config.COLORS['SUCCESS'])
        elif trend < 0:
            self.trend_label.config(text="↓", foreground=config.COLORS['DANGER'])
            self.trend_value.config(text=f"{trend:.1f}%", foreground=config.COLORS['DANGER'])
        else:
            self.trend_label.config(text="→", foreground=config.COLORS['WARNING'])
            self.trend_value.config(text="0.0%", foreground=config.COLORS['WARNING'])
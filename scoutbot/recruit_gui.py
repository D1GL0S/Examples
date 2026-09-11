# recruit_gui.py - GUI приложения OSRS Recruit Bot
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

from recruit_config import cfg, save_config, _apply_tesseract


# ════════════════════════════════════════════════════════════════════════════
#  ТУЛТИПЫ
# ════════════════════════════════════════════════════════════════════════════
class Tooltip:
    """Всплывающая подсказка при наведении на виджет."""
    def __init__(self, widget, text, delay=600):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._id = None
        self._tip = None
        widget.bind('<Enter>', self._schedule)
        widget.bind('<Leave>', self._cancel)
        widget.bind('<Button>', self._cancel)

    def _schedule(self, _event=None):
        self._cancel()
        self._id = self.widget.after(self.delay, self._show)

    def _cancel(self, _event=None):
        if self._id:
            self.widget.after_cancel(self._id)
            self._id = None
        self._hide()

    def _show(self):
        if self._tip:
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self._tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.attributes('-topmost', True)
        lbl = tk.Label(tw, text=self.text, justify='left',
                       background='#1e2a3a', foreground='#c8daf0',
                       relief='flat', borderwidth=1,
                       font=('Consolas', 9),
                       wraplength=380, padx=8, pady=5)
        lbl.pack()

    def _hide(self):
        if self._tip:
            self._tip.destroy()
            self._tip = None


def tip(widget, text):
    """Удобная обёртка: tip(widget, 'подсказка')"""
    Tooltip(widget, text)


# ════════════════════════════════════════════════════════════════════════════
#  ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ
# ════════════════════════════════════════════════════════════════════════════
log_widget = None
stats_var = None
_start_fn = None
_stop_fn = None
_is_running = None


def set_callbacks(start_fn, stop_fn, is_running_fn):
    global _start_fn, _stop_fn, _is_running
    _start_fn = start_fn
    _stop_fn = stop_fn
    _is_running = is_running_fn


# ════════════════════════════════════════════════════════════════════════════
#  LOG API
# ════════════════════════════════════════════════════════════════════════════
LEVEL_TAGS = {'INFO':'info', 'OK':'ok', 'WARN':'warn', 'ERR':'err', 'DEBUG':'dbg'}


def gui_log(msg: str, level: str = 'INFO'):
    """Добавить сообщение в лог GUI."""
    if log_widget is None:
        return
    try:
        import time
        ts = time.strftime('%H:%M:%S')
        full = f"[{ts}] [{level}] {msg}\n"
        tag = LEVEL_TAGS.get(level, 'info')
        log_widget.configure(state='normal')
        log_widget.insert(tk.END, full, tag)
        log_widget.see(tk.END)
        log_widget.configure(state='disabled')
    except Exception:
        pass


def gui_update_stats(stats: dict):
    """Обновить статистику в GUI."""
    if stats_var is None:
        return
    try:
        txt = (f"Найдено: {stats.get('found',0)}  |  "
               f"Добавлено: {stats.get('added',0)}  |  "
               f"Айронменов: {stats.get('ironman',0)}  |  "
               f"Не тот: {stats.get('wrong',0)}  |  "
               f"Миров: {stats.get('worlds',0)}")
        stats_var.set(txt)
    except Exception:
        pass


# ════════════════════════════════════════════════════════════════════════════
#  ГЛАВНОЕ ОКНО
# ════════════════════════════════════════════════════════════════════════════
class RecruitApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OSRS Recruit Bot")
        self.geometry("900x720")
        self.resizable(True, True)
        self.configure(bg="#0d0d1a")
        self._build_styles()
        self._build_ui()

    def _build_styles(self):
        s = ttk.Style(self)
        s.theme_use('clam')
        BG, BG2, ACC, FG = "#0d0d1a", "#13132b", "#1a3a6b", "#d0d8e8"
        s.configure('TNotebook', background=BG, borderwidth=0)
        s.configure('TNotebook.Tab', background=BG2, foreground=FG,
                    padding=[14, 6], font=('Consolas', 10, 'bold'))
        s.map('TNotebook.Tab',
              background=[('selected', '#1a3a6b')],
              foreground=[('selected', '#fff')])
        s.configure('TFrame', background=BG)
        s.configure('TLabel', background=BG, foreground=FG, font=('Consolas', 10))
        s.configure('TLabelframe', background=BG2, foreground=FG, font=('Consolas', 9, 'bold'))
        s.configure('TLabelframe.Label', background=BG2, foreground='#5af')
        s.configure('TEntry', fieldbackground=BG2, foreground=FG,
                    insertcolor=FG, font=('Consolas', 10))
        s.configure('TButton', background=ACC, foreground=FG,
                    font=('Consolas', 10, 'bold'), padding=[8, 4])
        s.map('TButton', background=[('active', '#2a5ab0')])
        s.configure('Start.TButton', background='#1a5c32', foreground='#afffcf')
        s.map('Start.TButton', background=[('active', '#27ae60')])
        s.configure('Stop.TButton', background='#5c1a1a', foreground='#ffafaf')
        s.map('Stop.TButton', background=[('active', '#c0392b')])
        s.configure('Pick.TButton', background='#1e3a5f', foreground='#7ec8e3',
                    font=('Consolas', 9), padding=[4, 2])
        s.map('Pick.TButton', background=[('active', '#2a5a8f')])
        self._c = {'bg': BG, 'bg2': BG2, 'acc': ACC, 'fg': FG}

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill='both', expand=True, padx=6, pady=6)
        self._tab_main = ttk.Frame(nb)
        self._tab_cfg = ttk.Frame(nb)
        self._tab_delays = ttk.Frame(nb)
        nb.add(self._tab_main, text='  Главная  ')
        nb.add(self._tab_cfg, text='  Настройки  ')
        nb.add(self._tab_delays, text='  Задержки  ')
        self._build_main()
        self._build_settings()
        self._build_delays()

    # ════════════════════════════════════════════════════════
    #  ГЛАВНАЯ ВКЛАДКА
    # ════════════════════════════════════════════════════════
    def _build_main(self):
        global log_widget, stats_var
        c = self._c
        fr = self._tab_main

        top = ttk.Frame(fr)
        top.pack(fill='x', padx=10, pady=(10, 4))

        self._start_btn = ttk.Button(top, text="▶ ЗАПУСТИТЬ",
                                     style='Start.TButton', command=self._start)
        self._start_btn.pack(side='left', padx=(0, 6))
        tip(self._start_btn,
            "Запустить бота.\n"
            "Бот начнёт сканировать миникарту, искать игроков,\n"
            "вести диалог через ИИ и совершать трейды.")

        self._stop_btn = ttk.Button(top, text="■ ОСТАНОВИТЬ",
                                    style='Stop.TButton', command=self._stop,
                                    state='disabled')
        self._stop_btn.pack(side='left', padx=(0, 16))
        tip(self._stop_btn,
            "Остановить бота.\n"
            "Бот завершит текущее действие и остановится.\n"
            "Также работает хоткей F11.")

        clr_btn = ttk.Button(top, text="Очистить лог", command=self._clear_log)
        clr_btn.pack(side='left')
        tip(clr_btn, "Очистить всё содержимое лога.")

        self._status = tk.StringVar(value="● Остановлен")
        tk.Label(top, textvariable=self._status,
                 bg=c['bg'], fg='#888', font=('Consolas', 10)
                 ).pack(side='right')

        self._stats_var = tk.StringVar(value="Статистика появится после запуска")
        stats_var = self._stats_var
        tk.Label(fr, textvariable=self._stats_var,
                 bg=c['bg'], fg='#4a8', font=('Consolas', 9)
                 ).pack(anchor='w', padx=12)

        hk = (f"  Хоткеи:  {cfg.get('hotkey_stop','F11')} — стоп  |  "
              f"{cfg.get('hotkey_approve','F1')} — одобрить ИИ  |  "
              f"{cfg.get('hotkey_reject','F2')} — отклонить ИИ")
        tk.Label(fr, text=hk, bg=c['bg'], fg='#445',
                 font=('Consolas', 8)).pack(anchor='w', padx=12)

        lf = ttk.LabelFrame(fr, text=' Лог ')
        lf.pack(fill='both', expand=True, padx=10, pady=6)

        log_txt = scrolledtext.ScrolledText(
            lf, state='disabled', wrap='word',
            bg='#070714', fg='#9be',
            font=('Consolas', 9), relief='flat')
        log_txt.pack(fill='both', expand=True, padx=3, pady=3)

        log_txt.tag_config('info', foreground='#9be')
        log_txt.tag_config('ok', foreground='#4ec95a')
        log_txt.tag_config('warn', foreground='#e5a040')
        log_txt.tag_config('err', foreground='#e05050')
        log_txt.tag_config('dbg', foreground='#445566')

        log_widget = log_txt

    def _clear_log(self):
        log_widget.configure(state='normal')
        log_widget.delete('1.0', tk.END)
        log_widget.configure(state='disabled')

    def _start(self):
        if _start_fn:
            _start_fn()
        self._start_btn.configure(state='disabled')
        self._stop_btn.configure(state='normal')
        self._status.set("▶ Работает")
        self._poll_running()

    def _stop(self):
        if _stop_fn:
            _stop_fn()
        self._set_stopped()

    def _set_stopped(self):
        self._start_btn.configure(state='normal')
        self._stop_btn.configure(state='disabled')
        self._status.set("● Остановлен")

    def _poll_running(self):
        if _is_running and _is_running():
            self.after(500, self._poll_running)
        else:
            self._set_stopped()

    # ════════════════════════════════════════════════════════
    #  НАСТРОЙКИ
    # ════════════════════════════════════════════════════════
    def _build_settings(self):
        c = self._c
        fr = self._tab_cfg

        canvas = tk.Canvas(fr, bg=c['bg'], highlightthickness=0)
        sb = ttk.Scrollbar(fr, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)

        inner = ttk.Frame(canvas)
        win = canvas.create_window((0, 0), window=inner, anchor='nw')
        inner.bind('<Configure>',
                   lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',
                    lambda e: canvas.itemconfig(win, width=e.width))
        canvas.bind_all('<MouseWheel>',
                        lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), 'units'))

        self._fields = {}

        def section(t):
            f = ttk.LabelFrame(inner, text=f'  {t}  ')
            f.pack(fill='x', padx=10, pady=(8, 3))
            return f

        def row(parent):
            r = ttk.Frame(parent)
            r.pack(fill='x', padx=8, pady=3)
            return r

        def lbl(r, text, w=28):
            ttk.Label(r, text=text+':', width=w).pack(side='left')

        # ── Описания настроек (тултипы) ─────────────────────
        FIELD_TIPS = {
            # Tesseract
            "tesseract_path": (
                "Полный путь к tesseract.exe\n"
                "Пример: C:\\Program Files\\Tesseract-OCR\\tesseract.exe\n"
                "Требуется для OCR распознавания текста в игре."
            ),
            "tessdata_dir": (
                "Папка tessdata внутри Tesseract.\n"
                "Должен лежать файл runescape2.traineddata для точного\n"
                "распознавания OSRS шрифта."
            ),

            # Координаты
            "osrs_icon": (
                "Иконка OSRS/RuneLite на таскбаре Windows (нижняя панель).\n"
                "Бот кликает сюда чтобы вернуться в игру."
            ),
            "chat_box": (
                "Поле ввода текста чата OSRS.\n"
                "Куда кликать чтобы начать печатать сообщение."
            ),
            "minimap_tl": (
                "Верхний левый угол области поиска игроков на миникарте.\n"
                "Красные точки в этой области = другие игроки."
            ),
            "minimap_br": (
                "Нижний правый угол области поиска игроков на миникарте."
            ),

            # Области
            "chat_region": (
                "Область строк сообщений чата OSRS.\n"
                "Только сам чат — без кнопок All/Game/Public и поля ввода!\n"
                "От этой области зависит распознавание ответов игрока."
            ),
            "iron_check_region": (
                "Область для проверки iron-аккаунта.\n"
                "Обычно совпадает с chat_region или чуть шире.\n"
                "Ищется слово 'iron' после попытки трейда."
            ),
            "context_menu_region": (
                "Область где появляется контекст-меню OSRS (правый клик).\n"
                "Должна покрывать место рядом с персонажем — туда где\n"
                "появляется меню с Trade/Follow/Cancel."
            ),
            "inventory_region": (
                "Область инвентаря для поиска gold.png.\n"
                "Нужно выделить прямоугольник вокруг инвентаря.\n"
                "Бот будет искать иконку золота в этой области."
            ),
            "yellow_rect_region": (
"Область поиска жёлтого прямоугольника (домашняя позиция).\n"
                "Бот ищет жёлтый квадрат и кликает по его центру.\n"
                "Используется для возврата на позицию после трейда."
            ),

            # Персонаж
            "my_nickname": (
                "Твой ник в OSRS.\n"
                "Нужен чтобы бот не считал твои собственные сообщения\n"
                "ответами игрока."
            ),

            # Изображения
            "img_loot": (
                "Путь к Loot.png — зелёная полоска которую Discord-бот\n"
                "показывает когда игрок одобрен."
            ),
            "img_trade": (
                "Путь к trade.png — скриншот заголовка трейд-окна OSRS.\n"
                "Используется чтобы определить что игрок открыл трейд."
            ),
            "img_gold": (
                "Путь к gold.png — иконка золота в инвентаре OSRS.\n"
                "Нужна для поиска золота и последующего клика (правый клик)."
            ),
            "img_offer_x": (
                "Путь к offer-x.png — кнопка 'X' которая появляется после\n"
                "правого клика на золото. Нажми на неё для ввода суммы."
            ),
            "img_trade_confirm": (
                "Путь к trade_confirm.png — первая кнопка подтверждения трейда.\n"
                "Появляется после ввода суммы золота."
            ),
            "img_trade_confirm_2": (
                "Путь к trade_confirm_2.png — вторая кнопка подтверждения.\n"
                "Появляется после нажатия первой кнопки."
            ),

            # Координаты кликов
            "gold_icon_pos": (
                "Центр иконки gold.png для клика.\n"
                "Нажми 'Кликом' и кликни на центр иконки золота."
            ),
            "offer_x_btn_pos": (
                "Центр кнопки offer-X для клика.\n"
                "Нажми 'Кликом' и кликни на центр кнопки."
            ),
            "trade_gp_input": (
                "Координаты поля ввода GP в трейд-окне.\n"
                "Нажми 'Кликом' и кликни на поле ввода суммы золота."
            ),
            "trade_confirm_btn": (
                "Координаты первой кнопки Trade (подтверждение).\n"
                "Нажми 'Кликом' и кликни на кнопку Trade внизу трейд-окна."
            ),
            "trade_confirm_btn_2": (
                "Координаты второй кнопки подтверждения.\n"
                "Нажми 'Кликом' и кликни на вторую кнопку (появляется позже)."
            ),

            # Trade OCR
            "trade_right_region": (
                "ОБЛАСТЬ OCR — ПРАВАЯ ЧАСТЬ ТРЕЙД-ОКНА.\n"
                "\n"
                "В трейд-окне: ЛЕВАЯ сторона = ТВОЙ оффер,\n"
                "              ПРАВАЯ сторона = игрок.\n"
                "\n"
                "Разметь прямоугольник вокруг области где видна\n"
                "СУММА/предметы игрока (правая сторона)."
            ),

            # Trade таймауты
            "trade_button_check_interval": (
                "Как часто проверять появление кнопок (секунды).\n"
                "Рекомендуется: 1.0 секунда."
            ),
            "trade_button_timeout": (
                "Максимальное время ожидания кнопок подтверждения (секунды).\n"
                "Если кнопки не появились за это время — трейд отменяется."
            ),

            # Поведение
            "max_players": (
                "Максимальное количество групп игроков на миникарте.\n"
                "Если больше — бот меняет мир (слишком людно)."
            ),
            "loot_confidence": (
                "Порог совпадения для поиска Loot.png (0.0–1.0).\n"
                "Если бот не находит — уменьши до 0.80.\n"
                "Если ложные срабатывания — увеличь до 0.95."
            ),
            "nick_match_threshold": (
                "Порог нечёткого совпадения ников (0.0–1.0).\n"
                "OCR иногда неточно читает символы.\n"
                "Если ники не совпадают — уменьши до 0.65."
            ),
            "world_switch_min": (
                "Минимальная пауза после смены мира (секунды).\n"
                "Нужна чтобы игра успела загрузить новый мир."
            ),
            "world_switch_max": (
                "Максимальная пауза после смены мира (секунды)."
            ),
            "reply_timeout": (
                "Сколько секунд ждать ответа от игрока в диалоге.\n"
                "Если игрок не ответил — бот завершает диалог."
            ),
            "ai_approve_timeout": (
                "Сколько секунд ждать нажатия F1/F2 для одобрения\n"
                "ответа ИИ. Если не нажато — ответ отправляется автоматически."
            ),

            # Хоткеи
            "hotkey_stop": (
                "Горячая клавиша для экстренной остановки бота.\n"
                "Работает даже когда окно бота не в фокусе."
            ),
            "hotkey_approve": (
                "Горячая клавиша одобрения ответа ИИ (отправить)."
            ),
            "hotkey_reject": (
                "Горячая клавиша отклонения ответа ИИ (не отправлять)."
            ),

            # Отладка
            "debug_screenshots": (
                "Сохранять скриншоты каждого OCR-шага в папку debug/.\n"
                "Полезно для диагностики. Замедляет работу."
            ),
            "debug_verbose": (
                "Выводить подробный лог каждого шага (уровень DEBUG).\n"
                "Полезно для диагностики."
            ),

            # AI
            "anthropic_api_key": (
                "API ключ Anthropic для ИИ-ответов.\n"
                "Получи на https://console.anthropic.com/\n"
                "ИИ используется для генерации ответов игрокам в чате."
            ),
        }

        def add_coord(parent, label, key):
            r = row(parent)
            lbl(r, label)
            vx = tk.StringVar(value=str(cfg.get(key, [0, 0])[0]))
            vy = tk.StringVar(value=str(cfg.get(key, [0, 0])[1]))
            ttk.Entry(r, textvariable=vx, width=6).pack(side='left', padx=(0, 1))
            tk.Label(r, text=',', bg=c['bg'], fg=c['fg']).pack(side='left')
            ttk.Entry(r, textvariable=vy, width=6).pack(side='left', padx=(1, 8))
            btn = ttk.Button(r, text="Кликом", style='Pick.TButton',
                       command=lambda k=key, x=vx, y=vy: self._pick_coord(k, x, y))
            btn.pack(side='left')
            tip(btn, "Скрыть окно и кликнуть на нужную точку экрана")
            if key in FIELD_TIPS:
                tip(r.winfo_children()[0], FIELD_TIPS[key])
            self._fields[key] = ('coord', vx, vy)

        def _attach_tip(widget, key):
            if key in FIELD_TIPS:
                tip(widget, FIELD_TIPS[key])

        def add_region(parent, label, key):
            r = row(parent)
            lbl(r, label)
            vals = [tk.StringVar(value=str(v)) for v in cfg.get(key, [0, 0, 100, 100])]
            for v, n in zip(vals, ['x', 'y', 'w', 'h']):
                tk.Label(r, text=n+':', bg=c['bg'], fg='#667',
                         font=('Consolas', 9)).pack(side='left')
                ttk.Entry(r, textvariable=v, width=5).pack(side='left', padx=(0, 4))
            btn = ttk.Button(r, text="Разметить", style='Pick.TButton',
                       command=lambda k=key, vs=vals: self._pick_region(k, vs))
            btn.pack(side='left', padx=(4, 0))
            tip(btn, "Зажми мышь и нарисуй прямоугольник на экране.\nEsc = отмена.")
            if key in FIELD_TIPS:
                tip(btn, FIELD_TIPS[key] + "\n\n[Зажми мышь и нарисуй прямоугольник]")
            self._fields[key] = ('region', vals)

        def add_text(parent, label, key, w=45):
            r = row(parent)
            lbl(r, label)
            v = tk.StringVar(value=str(cfg.get(key, "")))
            e = ttk.Entry(r, textvariable=v, width=w)
            e.pack(side='left')
            _attach_tip(e, key)
            self._fields[key] = ('text', v)

        def add_num(parent, label, key):
            r = row(parent)
            lbl(r, label)
            v = tk.StringVar(value=str(cfg.get(key, 0)))
            e = ttk.Entry(r, textvariable=v, width=10)
            e.pack(side='left')
            _attach_tip(e, key)
            self._fields[key] = ('number', v)

        def add_bool(parent, label, key):
            r = row(parent)
            lbl(r, label)
            v = tk.BooleanVar(value=bool(cfg.get(key, False)))
            cb = tk.Checkbutton(r, variable=v, bg=c['bg'], fg=c['fg'],
                           selectcolor=c['bg2'],
                           activebackground=c['bg'])
            cb.pack(side='left')
            _attach_tip(cb, key)
            self._fields[key] = ('bool', v)

        # ════════════════════════════════════════════════════
        #  СЕКЦИИ НАСТРОЕК
        # ════════════════════════════════════════════════════

        # Tesseract
        s = section("Tesseract OCR")
        add_text(s, "Путь к tesseract.exe", "tesseract_path", w=50)
        add_text(s, "Папка tessdata", "tessdata_dir", w=50)

        # Координаты
        s = section("Координаты (кнопка 'Кликом')")
        add_coord(s, "Иконка OSRS на таскбаре", "osrs_icon")
        add_coord(s, "Поле чата OSRS", "chat_box")
        add_coord(s, "Миникарта TL", "minimap_tl")
        add_coord(s, "Миникарта BR", "minimap_br")

        # Области
        s = section("Области (кнопка 'Разметить')")
        add_region(s, "Чат (ответы игрока)", "chat_region")
        add_region(s, "Чат iron-проверка", "iron_check_region")
        add_region(s, "Контекст-меню OSRS", "context_menu_region")
        add_region(s, "Инвентарь (поиск gold.png)", "inventory_region")
        add_region(s, "Жёлтый прямоугольник", "yellow_rect_region")

        # Персонаж
        s = section("Персонаж")
        add_text(s, "Мой ник в OSRS", "my_nickname", w=25)

        # Изображения
        s = section("Изображения")
        add_text(s, "Loot.png", "img_loot")
        add_text(s, "trade.png", "img_trade")

        # Trade - Изображения
        s = section("Трейд - Изображения")
        add_text(s, "gold.png (иконка золота)", "img_gold", w=45)
        add_text(s, "offer-x.png (кнопка X)", "img_offer_x", w=45)
        add_text(s, "trade_confirm.png (1 кнопка)", "img_trade_confirm", w=45)
        add_text(s, "trade_confirm_2.png (2 кнопка)", "img_trade_confirm_2", w=45)

        # Trade - Координаты кликов
        s = section("Трейд - Координаты кликов")
        add_coord(s, "Центр gold.png", "gold_icon_pos")
        add_coord(s, "Центр offer-X кнопки", "offer_x_btn_pos")
        add_coord(s, "Поле ввода GP", "trade_gp_input")
        add_coord(s, "Кнопка Trade (подтверждение)", "trade_confirm_btn")
        add_coord(s, "2-я кнопка подтверждения", "trade_confirm_btn_2")

        # Trade - OCR
        s = section("Трейд - OCR")
        add_region(s, "Область OCR (ПРАВАЯ сторона = игрок)", "trade_right_region")

        # Trade - Таймауты
        s = section("Трейд - Таймауты")
        add_num(s, "Интервал проверки кнопок (сек)", "trade_button_check_interval")
        add_num(s, "Таймаут ожидания кнопок (сек)", "trade_button_timeout")

        # Поведение
        s = section("Поведение")
        add_num(s, "Макс. групп на карте", "max_players")
        add_num(s, "Loot confidence", "loot_confidence")
        add_num(s, "Порог совпадения ников", "nick_match_threshold")
        add_num(s, "Смена мира мин (сек)", "world_switch_min")
        add_num(s, "Смена мира макс (сек)", "world_switch_max")
        add_num(s, "Таймаут ответа (сек)", "reply_timeout")
        add_num(s, "Таймаут одобрения ИИ", "ai_approve_timeout")

        # Хоткеи
        s = section("Горячие клавиши")
        add_text(s, "Стоп", "hotkey_stop", w=8)
        add_text(s, "Одобрить ИИ", "hotkey_approve", w=8)
        add_text(s, "Отклонить ИИ", "hotkey_reject", w=8)

        # AI
        s = section("ИИ (Anthropic)")
        add_text(s, "API ключ Anthropic", "anthropic_api_key", w=50)
        tip_text = ("Укажите API ключ Anthropic для работы ИИ.\n"
                   "Получите на https://console.anthropic.com/")
        s.winfo_children()[0].bind('<Enter>', lambda e: tip(s, tip_text))

        # Отладка
        s = section("Отладка")
        add_bool(s, "Скриншоты в папку debug/", "debug_screenshots")
        add_bool(s, "Подробный лог (DEBUG)", "debug_verbose")

        save_btn = ttk.Button(inner, text="💾  Сохранить настройки",
                              command=self._save)
        save_btn.pack(pady=14)
        tip(save_btn, "Сохранить все настройки в recruit_config.json")

    def _save(self):
        for key, val in self._fields.items():
            t = val[0]
            try:
                if t == 'coord':
                    cfg[key] = [int(val[1].get()), int(val[2].get())]
                elif t == 'region':
                    cfg[key] = [int(v.get()) for v in val[1]]
                elif t == 'number':
                    raw = val[1].get()
                    cfg[key] = float(raw) if '.' in raw else int(raw)
                elif t == 'bool':
                    cfg[key] = bool(val[1].get())
                else:
                    cfg[key] = val[1].get()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Поле '{key}': {e}")
                return
        save_config()
        _apply_tesseract()
        messagebox.showinfo("Сохранено", "Настройки сохранены!")

    # ── Выбор координаты кликом ───────────────────────────
    def _pick_coord(self, key, vx, vy):
        self.withdraw()
        ov = tk.Toplevel()
        ov.attributes('-fullscreen', True)
        ov.attributes('-alpha', 0.22)
        ov.attributes('-topmost', True)
        ov.configure(bg='#000033')
        tk.Label(ov,
                 text=f"Кликните для [{key}] (Esc = отмена)",
                 bg='#000033', fg='#00ffff',
                 font=('Consolas', 16, 'bold')
                 ).place(relx=0.5, rely=0.04, anchor='center')

        def on_click(e):
            vx.set(str(e.x_root))
            vy.set(str(e.y_root))
            ov.destroy()
            self.deiconify()

        ov.bind('<Button-1>', on_click)
        ov.bind('<Escape>', lambda e: [ov.destroy(), self.deiconify()])
        ov.focus_force()

    # ── Разметка области ──────────────────────────────────
    def _pick_region(self, key, vars_list):
        self.withdraw()
        ov = tk.Toplevel()
        ov.attributes('-fullscreen', True)
        ov.attributes('-alpha', 0.35)
        ov.attributes('-topmost', True)
        ov.configure(bg='#00001a')

        tk.Label(ov,
                 text=f"Зажмите и нарисуйте [{key}] (Esc = отмена)",
                 bg='#00001a', fg='#00ffcc',
                 font=('Consolas', 14, 'bold')
                 ).place(relx=0.5, rely=0.03, anchor='center')

        cv = tk.Canvas(ov, bg='#00001a', highlightthickness=0)
        cv.place(relwidth=1, relheight=1)
        rid, sx = None, {}

        try:
            ex = int(vars_list[0].get())
            ey = int(vars_list[1].get())
            ew = int(vars_list[2].get())
            eh = int(vars_list[3].get())
            if ew > 2 and eh > 2:
                cv.create_rectangle(ex, ey, ex + ew, ey + eh,
                                    outline='#ffff00', width=2, dash=(6, 3))
                cv.create_text(ex + ew // 2, max(ey - 14, 20),
                               text=f"Текущая: ({ex}, {ey}, {ew}, {eh})",
                               fill='#ffff00', font=('Consolas', 10))
        except Exception:
            pass

        def on_press(e):
            sx['x'], sx['y'] = e.x, e.y

        def on_drag(e):
            nonlocal rid
            if rid:
                cv.delete(rid)
            rid = cv.create_rectangle(sx['x'], sx['y'], e.x, e.y,
                                      outline='#00ffcc', width=2,
                                      fill='#001a33', stipple='gray25')

        def on_release(e):
            x1 = min(sx['x'], e.x)
            y1 = min(sx['y'], e.y)
            vars_list[0].set(str(x1))
            vars_list[1].set(str(y1))
            vars_list[2].set(str(abs(e.x - sx['x'])))
            vars_list[3].set(str(abs(e.y - sx['y'])))
            ov.destroy()
            self.deiconify()

        cv.bind('<ButtonPress-1>', on_press)
        cv.bind('<B1-Motion>', on_drag)
        cv.bind('<ButtonRelease-1>', on_release)
        ov.bind('<Escape>', lambda e: [ov.destroy(), self.deiconify()])
        ov.focus_force()

    # ════════════════════════════════════════════════════════
    #  ВКЛАДКА ЗАДЕРЖКИ
    # ════════════════════════════════════════════════════════
    def _build_delays(self):
        c = self._c
        fr = self._tab_delays

        canvas = tk.Canvas(fr, bg=c['bg'], highlightthickness=0)
        sb = ttk.Scrollbar(fr, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)

        inner = ttk.Frame(canvas)
        win = canvas.create_window((0, 0), window=inner, anchor='nw')
        inner.bind('<Configure>',
                   lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',
                    lambda e: canvas.itemconfig(win, width=e.width))
        canvas.bind_all('<MouseWheel>',
                        lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), 'units'))

        self._delay_fields = {}

        def section(t):
            f = ttk.LabelFrame(inner, text=f'  {t}  ')
            f.pack(fill='x', padx=10, pady=(8, 3))
            return f

        def row(parent):
            r = ttk.Frame(parent)
            r.pack(fill='x', padx=8, pady=3)
            return r

        def lbl(r, text, w=32):
            ttk.Label(r, text=text+':', width=w).pack(side='left')

        # Описания задержек
        DELAY_TIPS = {
            "delay_after_osrs_icon": "Пауза после клика на иконку OSRS (сек)",
            "delay_before_chat_click": "Пауза перед кликом в поле чата (сек)",
            "delay_after_chat_click": "Пауза после клика в поле чата (сек)",
            "delay_keystroke_base": "Базовое время между нажатиями клавиш (сек)",
            "delay_keystroke_random": "Макс. случайная добавка к keystroke (сек)",
            "delay_after_message": "Пауза после отправки сообщения (сек)",
            "delay_world_switch_base": "Базовая пауза после смены мира (сек)",
            "delay_world_switch_random": "Случайная добавка к паузе смены мира (сек)",
            "delay_before_player_scan": "Пауза перед сканированием игроков (сек)",
            "delay_after_player_found": "Пауза после обнаружения игрока (сек)",
            "delay_before_right_click": "Пауза перед правым кликом (сек)",
            "delay_after_right_click": "Пауза после правого клика (сек)",
            "delay_between_menu_items": "Пауза между пунктами меню (сек)",
            "delay_before_trade_open": "Пауза перед открытием трейда (сек)",
            "delay_after_trade_open": "Пауза после открытия трейда (сек)",
            "delay_before_gold_click": "Пауза перед кликом на золото (сек)",
            "delay_after_gold_right_click": "Пауза после клика на золото (сек)",
            "delay_before_gold_input": "Пауза перед вводом суммы (сек)",
            "delay_after_gold_input": "Пауза после ввода суммы (сек)",
            "delay_before_trade_confirm": "Пауза перед подтверждением трейда (сек)",
            "delay_after_first_confirm": "Пауза после первого подтверждения (сек)",
            "delay_before_second_confirm": "Пауза перед вторым подтверждением (сек)",
            "delay_after_successful_trade": "Пауза после успешного трейда (сек)",
            "delay_after_failed_trade": "Пауза после неудачного трейда (сек)",
            "delay_when_changing_world": "Пауза при смене мира (сек)",
            "delay_ocr_min": "Минимальная задержка OCR (сек)",
            "delay_ocr_max": "Максимальная задержка OCR (сек)",
            "delay_retry_base": "Базовая пауза между повторными попытками (сек)",
            "delay_retry_random": "Случайная добавка к retry (сек)",
        }

        def add_delay(parent, label, key):
            r = row(parent)
            lbl(r, label)
            v = tk.StringVar(value=str(cfg.get(key, 0)))
            e = ttk.Entry(r, textvariable=v, width=8)
            e.pack(side='left', padx=(0, 4))
            tk.Label(r, text='сек', bg=c['bg'], fg='#667').pack(side='left')
            if key in DELAY_TIPS:
                tip(e, DELAY_TIPS[key])
            self._delay_fields[key] = ('delay', v)

        # ── Секции задержек ─────────────────────────────────
        # Клики и фокус
        s = section("Клики и фокус")
        add_delay(s, "После клика OSRS", "delay_after_osrs_icon")
        add_delay(s, "Перед кликом чата", "delay_before_chat_click")
        add_delay(s, "После клика чата", "delay_after_chat_click")

        # Печать текста
        s = section("Печать текста")
        add_delay(s, "Базовый keystroke", "delay_keystroke_base")
        add_delay(s, "Случайный keystroke", "delay_keystroke_random")
        add_delay(s, "После сообщения", "delay_after_message")

        # Смена мира
        s = section("Смена мира")
        add_delay(s, "Базовая задержка", "delay_world_switch_base")
        add_delay(s, "Случайная добавка", "delay_world_switch_random")
        add_delay(s, "При смене мира", "delay_when_changing_world")

        # Поиск игроков
        s = section("Поиск игроков")
        add_delay(s, "Перед сканированием", "delay_before_player_scan")
        add_delay(s, "После нахождения", "delay_after_player_found")
        add_delay(s, "Перед правым кликом", "delay_before_right_click")
        add_delay(s, "После правого клика", "delay_after_right_click")
        add_delay(s, "Между меню", "delay_between_menu_items")

        # Трейд
        s = section("Трейд")
        add_delay(s, "Перед открытием", "delay_before_trade_open")
        add_delay(s, "После открытия", "delay_after_trade_open")
        add_delay(s, "Перед gold кликом", "delay_before_gold_click")
        add_delay(s, "После gold клика", "delay_after_gold_right_click")
        add_delay(s, "Перед вводом суммы", "delay_before_gold_input")
        add_delay(s, "После ввода суммы", "delay_after_gold_input")
        add_delay(s, "Перед подтверждением", "delay_before_trade_confirm")
        add_delay(s, "После 1-го подтверждения", "delay_after_first_confirm")
        add_delay(s, "Перед 2-м подтверждением", "delay_before_second_confirm")
        add_delay(s, "После успешного трейда", "delay_after_successful_trade")
        add_delay(s, "После неудачного трейда", "delay_after_failed_trade")

        # OCR
        s = section("OCR")
        add_delay(s, "Минимальная", "delay_ocr_min")
        add_delay(s, "Максимальная", "delay_ocr_max")

        # Retry
        s = section("Повторные попытки")
        add_delay(s, "Базовая пауза retry", "delay_retry_base")
        add_delay(s, "Случайная добавка retry", "delay_retry_random")

        # Кнопки
        btns = ttk.Frame(inner)
        btns.pack(pady=12)

        save_btn = ttk.Button(btns, text="💾 Сохранить задержки",
                              command=self._save_delays)
        save_btn.pack(side='left', padx=5)
        tip(save_btn, "Сохранить все задержки в конфигурацию")

        reset_btn = ttk.Button(btns, text="↺ Сбросить",
                               command=self._reset_delays)
        reset_btn.pack(side='left', padx=5)
        tip(reset_btn, "Сбросить все задержки к значениям по умолчанию")

    def _save_delays(self):
        """Сохранить задержки в конфиг."""
        from recruit_config import save_config
        for key, val in self._delay_fields.items():
            try:
                raw = val[1].get()
                cfg[key] = float(raw) if '.' in raw else int(raw)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Поле '{key}': {e}")
                return
        save_config()
        messagebox.showinfo("Сохранено", "Задержки сохранены!")

    def _reset_delays(self):
        """Сбросить задержки к значениям по умолчанию."""
        DEFAULT_DELAYS = {
            "delay_after_osrs_icon": 0.5,
            "delay_before_chat_click": 0.3,
            "delay_after_chat_click": 0.2,
            "delay_keystroke_base": 0.08,
            "delay_keystroke_random": 0.15,
            "delay_after_message": 0.5,
            "delay_world_switch_base": 2.0,
            "delay_world_switch_random": 1.5,
            "delay_before_player_scan": 0.3,
            "delay_after_player_found": 0.5,
            "delay_before_right_click": 0.4,
            "delay_after_right_click": 0.3,
            "delay_between_menu_items": 0.2,
            "delay_before_trade_open": 0.4,
            "delay_after_trade_open": 0.6,
            "delay_before_gold_click": 0.3,
            "delay_after_gold_right_click": 0.4,
            "delay_before_gold_input": 0.3,
            "delay_after_gold_input": 0.4,
            "delay_before_trade_confirm": 0.3,
            "delay_after_first_confirm": 0.5,
            "delay_before_second_confirm": 0.3,
            "delay_after_successful_trade": 1.5,
            "delay_after_failed_trade": 1.0,
            "delay_when_changing_world": 0.8,
            "delay_ocr_min": 0.1,
            "delay_ocr_max": 0.3,
            "delay_retry_base": 1.0,
            "delay_retry_random": 0.5,
        }
        for key, val in self._delay_fields.items():
            default = DEFAULT_DELAYS.get(key, 0)
            val[1].set(str(default))
            cfg[key] = default
        messagebox.showinfo("Сброс", "Задержки сброшены к默认值 по умолчанию!")
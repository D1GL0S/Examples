"""
recruit_config.py — все переменные и настройки бота.
"""

import json, os

CONFIG_FILE = 'recruit_config.json'

DEFAULT_CONFIG = {
    # ── Tesseract OCR ──────────────────────────────────────
    "tesseract_path":       r"D:\programms\Tesseract\tesseract.exe",
    "tessdata_dir":         r"D:\programms\Tesseract\tessdata",

    # ── Координаты (кнопка 'Кликом') ───────────────────────
    # Иконка OSRS на таскбаре Windows
    "osrs_icon":            [100, 940],
    # Поле ввода текста в чате OSRS
    "chat_box":             [7,   460],
    # Верхний левый угол области поиска игроков на миникарте
    "minimap_tl":           [15,  410],
    # Нижний правый угол области поиска игроков на миникарте
    "minimap_br":           [525, 860],

    # ── Области (кнопка 'Разметить') ─────────────────────
    # Область чата OSRS для OCR ответов игрока
    "chat_region":          [7, 460, 510, 130],
    # Область чата для проверки iron (может быть шире)
    "iron_check_region":    [7, 430, 510, 200],
    # Область где появляется контекст-меню OSRS (правый клик)
    "context_menu_region":  [0, 300, 600, 600],
    # Область инвентаря для поиска gold.png
    "inventory_region":     [0, 0, 300, 500],
    # Область поиска желтого прямоугольника (домашняя позиция)
    "yellow_rect_region":    [0, 0, 800, 600],

    # ── Персонаж ───────────────────────────────────────────
    # Твой ник в OSRS — нужен чтобы не считать свои сообщения ответами игрока
    "my_nickname":          "YourNick",
    # Масштаб миникарты → игровой экран (пикселей на экране за 1 пиксель миникарты)
    "minimap_game_scale":   4,

    # ── Изображения ───────────────────────────────────────
    # Loot.png — зелёная полоска которую Discord-бот показывает когда игрок одобрен
    "img_loot":             "Loot.png",
    # trade.png — скриншот заголовка трейд-окна OSRS
    "img_trade":            "trade.png",

    # ── Трейд — Изображения ───────────────────────────────
    # gold.PNG — иконка золота в инвентаре (искать в inventory_region)
    # ВАЖНО: файл называется gold.PNG (с большой буквы PNG)
    "img_gold":              "gold.PNG",
    # offer-x.png — скриншот меню после правого клика на gold
    "img_offer_x":           "offer-x.png",
    # trade_confirm.png — первая кнопка подтверждения трейда
    "img_trade_confirm":     "trade_confirm.png",
    # trade_confirm_2.png — вторая кнопка подтверждения
    "img_trade_confirm_2":   "trade_confirm_2.png",

    # ── Трейд — Координаты кликов ─────────────────────────
    # Центр нажатия на gold.png в инвентаре [x, y]
    "gold_icon_pos":         [950, 500],
    # Центр нажатия на offer-X кнопку [x, y]
    "offer_x_btn_pos":       [980, 520],
    # Координаты поля ввода GP в трейд-окне [x, y]
    "trade_gp_input":        [920, 450],
    # Координаты первой кнопки Trade (подтверждение) [x, y]
    "trade_confirm_btn":     [960, 560],
    # Координаты второй кнопки подтверждения [x, y]
    "trade_confirm_btn_2":   [0, 0],

    # ── Трейд — OCR ────────────────────────────────────────
    # Область для OCR ПРАВОЙ части трейд-окна (читаем сколько просит игрок)
    # ВАЖНО: правая сторона = игрок, левая = мой оффер!
    "trade_right_region":     [780, 380, 350, 80],

    # ── Трейд — Таймауты ──────────────────────────────────
    # Интервал проверки появления кнопок (секунды)
    "trade_button_check_interval": 1.0,
    # Таймаут ожидания кнопок подтверждения (секунды)
    "trade_button_timeout":  10,

    # ── Поведение ─────────────────────────────────────────
    # Максимальное количество групп игроков на миникарте
    "max_players":          5,
    # Порог совпадения для поиска Loot.png (0.0–1.0)
    "loot_confidence":      0.90,
    # Порог нечёткого совпадения ников (0.0–1.0)
    "nick_match_threshold": 0.75,
    # Минимальная пауза после смены мира (секунды)
    "world_switch_min":     8.0,
    # Максимальная пауза после смены мира (секунды)
    "world_switch_max":     10.5,
    # Сколько секунд ждать ответа от игрока в диалоге
    "reply_timeout":        30,
    # Сколько секунд ждать нажатия F1/F2 для одобрения ответа ИИ
    "ai_approve_timeout":   4.0,

    # ── Хоткеи ─────────────────────────────────────────────
    "hotkey_stop":          "F11",
    "hotkey_approve":       "F1",
    "hotkey_reject":        "F2",

    # ── Отладка ───────────────────────────────────────────
    # Сохранять скриншоты каждого OCR-шага в папку debug/
    "debug_screenshots":    True,
    # Выводить подробный лог каждого шага (уровень DEBUG)
    "debug_verbose":        True,

    # ── AI (Anthropic) ─────────────────────────────────────
    # API ключ Anthropic для ИИ-ответов
    "anthropic_api_key":    "",

    # ── Задержки (все значения в секундах) ─────────────────
    # Задержка после клика на иконку OSRS
    "delay_after_osrs_icon":        0.5,
    # Задержка перед кликом в поле чата
    "delay_before_chat_click":      0.3,
    # Задержка после клика в поле чата
    "delay_after_chat_click":       0.2,
    # Пауза между нажатиями клавиш при печати (базовое значение)
    "delay_keystroke_base":         0.08,
    # Случайное отклонение keystroke (от 0 до этого значения)
    "delay_keystroke_random":       0.15,
    # Задержка после отправки сообщения (Enter)
    "delay_after_message":          0.5,
    # Пауза после изменения мира (базовая)
    "delay_world_switch_base":      2.0,
    # Пауза после изменения мира (дополнительная случайная)
    "delay_world_switch_random":   1.5,
    # Задержка перед поиском игрока на миникарте
    "delay_before_player_scan":    0.3,
    # Задержка после обнаружения игрока
    "delay_after_player_found":     0.5,
    # Задержка перед кликом правой кнопкой на игрока
    "delay_before_right_click":     0.4,
    # Задержка после клика правой кнопкой
    "delay_after_right_click":      0.3,
    # Задержка между пунктами меню
    "delay_between_menu_items":    0.2,
    # Задержка перед открытием трейда
    "delay_before_trade_open":     0.4,
    # Задержка после открытия трейда
    "delay_after_trade_open":      0.6,
    # Задержка перед кликом на gold
    "delay_before_gold_click":     0.3,
    # Задержка после клика на gold (правый клик)
    "delay_after_gold_right_click": 0.4,
    # Задержка перед вводом суммы
    "delay_before_gold_input":      0.3,
    # Задержка после ввода суммы
    "delay_after_gold_input":      0.4,
    # Задержка перед подтверждением трейда
    "delay_before_trade_confirm":   0.3,
    # Задержка после первого подтверждения
    "delay_after_first_confirm":    0.5,
    # Задержка перед вторым подтверждением
    "delay_before_second_confirm":  0.3,
    # Задержка после успешного трейда
    "delay_after_successful_trade": 1.5,
    # Задержка после неудачного трейда
    "delay_after_failed_trade":    1.0,
    # Задержка при смене мира
    "delay_when_changing_world":   0.8,
    # Минимальная задержка OCR
    "delay_ocr_min":                0.1,
    # Максимальная задержка OCR
    "delay_ocr_max":                0.3,
    # Пауза между повторными попытками
    "delay_retry_base":             1.0,
    # Случайная добавка к retry
    "delay_retry_random":           0.5,
}

# Единый словарь — импортируется везде по ссылке
cfg = {}

def load_config():
    cfg.clear()
    cfg.update(DEFAULT_CONFIG)

    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            saved = json.load(f)
        for k, v in saved.items():
            if k in cfg:
                cfg[k] = v

    _apply_tesseract()
    return cfg

def save_config():
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

def _apply_tesseract():
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = cfg["tesseract_path"]
    os.environ['TESSDATA_PREFIX'] = cfg["tessdata_dir"]


def get_delay(key, random_key=None):
    """Получить задержку с опциональной случайной добавкой.
    
    Args:
        key: Основной ключ задержки в конфиге
        random_key: Ключ для случайной добавки (если None - случайность не добавляется)
    
    Returns:
        float: Значение задержки в секундах
    """
    import random as _rnd
    base = cfg.get(key, 0)
    if random_key:
        extra = cfg.get(random_key, 0)
        return base + _rnd.uniform(0, extra)
    return base
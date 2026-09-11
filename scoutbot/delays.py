"""
delays.py — модуль для управления задержками в боте.
Использует настройки из recruit_config.py.
"""

import time
import random


def get(key, default=0):
    """Получить задержку из конфига."""
    from recruit_config import cfg
    return cfg.get(key, default)


def sleep(key, random_key=None, default=0):
    """Пауза с использованием конфига.
    
    Args:
        key: Ключ базовой задержки в конфиге
        random_key: Ключ для случайной добавки (опционально)
        default: Значение по умолчанию если ключ не найден
    
    Returns:
        float: Фактическая задержка
    """
    from recruit_config import cfg
    
    base = cfg.get(key, default)
    extra = 0
    
    if random_key:
        extra = cfg.get(random_key, 0)
    
    total = base + random.uniform(0, extra)
    
    # Логирование для отладки
    if cfg.get('debug_verbose', False):
        extra_str = f" (+random: {extra:.3f})" if extra > 0 else ""
        print(f"  [DELAY] {key} = {total:.3f}с{extra_str}")
    
    time.sleep(total)
    return total


def sleep_keystroke():
    """Пауза между нажатиями клавиш (keystroke)."""
    sleep('delay_keystroke_base', 'delay_keystroke_random', default=0.08)


def sleep_after_click():
    """Пауза после клика."""
    sleep('delay_after_osrs_icon', default=0.5)


def sleep_chat_click(before=True):
    """Пауза вокруг клика в поле чата."""
    if before:
        sleep('delay_before_chat_click', default=0.3)
    else:
        sleep('delay_after_chat_click', default=0.2)


def sleep_after_message():
    """Пауза после отправки сообщения."""
    sleep('delay_after_message', default=0.5)


def sleep_world_switch():
    """Пауза после смены мира."""
    sleep('delay_world_switch_base', 'delay_world_switch_random', default=2.0)


def sleep_before_scan():
    """Пауза перед сканированием игроков."""
    sleep('delay_before_player_scan', default=0.3)


def sleep_after_player_found():
    """Пауза после обнаружения игрока."""
    sleep('delay_after_player_found', default=0.5)


def sleep_right_click(before=True):
    """Пауза перед/после правого клика."""
    if before:
        sleep('delay_before_right_click', default=0.4)
    else:
        sleep('delay_after_right_click', default=0.3)


def sleep_menu_item():
    """Пауза между пунктами контекстного меню."""
    sleep('delay_between_menu_items', default=0.2)


def sleep_trade_open(before=True):
    """Пауза перед/после открытия трейда."""
    if before:
        sleep('delay_before_trade_open', default=0.4)
    else:
        sleep('delay_after_trade_open', default=0.6)


def sleep_gold_click(before=True):
    """Пауза перед/после клика на золото."""
    if before:
        sleep('delay_before_gold_click', default=0.3)
    else:
        sleep('delay_after_gold_right_click', default=0.4)


def sleep_gold_input(before=True):
    """Пауза перед/после ввода суммы золота."""
    if before:
        sleep('delay_before_gold_input', default=0.3)
    else:
        sleep('delay_after_gold_input', default=0.4)


def sleep_trade_confirm(before=True, second=False):
    """Пауза перед подтверждением трейда."""
    if before:
        if second:
            sleep('delay_before_second_confirm', default=0.3)
        else:
            sleep('delay_before_trade_confirm', default=0.3)
    else:
        sleep('delay_after_first_confirm', default=0.5)


def sleep_trade_result(success=True):
    """Пауза после трейда."""
    if success:
        sleep('delay_after_successful_trade', default=1.5)
    else:
        sleep('delay_after_failed_trade',default=1.0)


def sleep_world_change():
    """Пауза при смене мира."""
    sleep('delay_when_changing_world', default=0.8)


def sleep_ocr():
    """Случайная пауза для OCR (имитация чтения)."""
    mn = get('delay_ocr_min', 0.1)
    mx = get('delay_ocr_max', 0.3)
    t = random.uniform(mn, mx)
    time.sleep(t)
    return t


def sleep_retry():
    """Пауза перед повторной попыткой."""
    sleep('delay_retry_base', 'delay_retry_random', default=1.0)
"""
trade_functions.py — новые функции для трейда с золотом.
Добавьте в recruit_main.py после секции ИИ.
"""

import pyautogui, pytesseract, time, random, re
import cv2
import numpy as np
from PIL import Image, ImageGrab


# ════════════════════════════════════════════════════════════
#  ТРЕЙД — ЧТЕНИЕ СУММЫ И ВВОД GP
# ════════════════════════════════════════════════════════════

def calculate_offer(requested_amount):
    """
    Рассчитывает сумму для трейда.
    requested_amount — сколько просит игрок (из OCR).
    Правило: +25% (середина 20-30%), округлить до 100,000.
    Примеры:
      70,000  → 87,500 → 100,000
      320,000 → 400,000 → 400,000
      150,000 → 187,500 → 200,000
    """
    if requested_amount <= 0:
        return 100000  # минимум

    offer = int(requested_amount * 1.25)
    remainder = offer % 100000
    if remainder == 0:
        result = offer
    elif remainder <= 50000:
        result = offer - remainder
    else:
        result = offer + (100000 - remainder)

    result = max(100000, result)
    print(f"[calculate_offer] Игрок просит: {requested_amount:,} → Даём: {result:,}")
    return result


def _read_trade_left_amount():
    """OCR левой части трейд-экрана — читает сумму которую просит игрок."""
    from recruit_config import cfg
    sw, sh = pyautogui.size()
    region = cfg.get("trade_left_region", [sw//2 - 400, sh//2 - 150, 350, 80])
    rx, ry, rw, rh = region

    img_pil = ImageGrab.grab(bbox=(rx, ry, rx+rw, ry+rh))
    img_cv2 = np.array(img_pil.convert('RGB'))[:, :, ::-1].copy()

    gray = cv2.cvtColor(img_cv2, cv2.COLOR_BGR2GRAY)
    gray_inv = cv2.bitwise_not(gray)
    _, thresh = cv2.threshold(gray_inv, 140, 255, cv2.THRESH_BINARY)

    tessdata = cfg["tessdata_dir"]
    whitelist = '0123456789,.'

    try:
        text = pytesseract.image_to_string(
            thresh, lang='runescape2',
            config=f'--psm 7 -c tessedit_char_whitelist={whitelist} --tessdata-dir "{tessdata}"'
        )
    except Exception:
        text = pytesseract.image_to_string(
            thresh, config=f'--psm 7 -l eng -c tessedit_char_whitelist={whitelist}'
        )

    text = text.strip()
    print(f"[_read_trade_left_amount] OCR raw: '{text}'")

    digits_only = re.sub(r'[^0-9]', '', text)
    if not digits_only:
        print(f"[_read_trade_left_amount] Не удалось прочитать сумму из '{text}'")
        return 0

    amount = int(digits_only)
    print(f"[_read_trade_left_amount] Прочитана сумма: {amount:,}")
    return amount


def enter_gold_and_trade(offer_amount):
    """Вводит сумму в трейд и подтверждает."""
    from recruit_config import cfg
    sw, sh = pyautogui.size()
    gp_input = cfg.get("trade_gp_input", [sw//2 + 100, sh//2 + 50])
    trade_btn = cfg.get("trade_confirm_btn", [sw//2, sh//2 + 180])

    print(f"[enter_gold_and_trade] Вводим {offer_amount:,} GP в трейд...")

    # Клик на поле ввода GP
    pyautogui.moveTo(gp_input[0] + random.randint(-3, 3),
                     gp_input[1] + random.randint(-3, 3),
                     duration=random.uniform(0.2, 0.4),
                     tween=pyautogui.easeOutQuad)
    time.sleep(random.uniform(0.1, 0.2))
    pyautogui.click()

    time.sleep(random.uniform(0.2, 0.4))

    # Вводим сумму
    offer_str = str(offer_amount)
    for char in offer_str:
        pyautogui.typewrite(char, interval=0)
        time.sleep(random.uniform(0.03, 0.08))

    time.sleep(random.uniform(0.3, 0.6))

    # Кликаем Trade для подтверждения
    pyautogui.moveTo(trade_btn[0] + random.randint(-3, 3),
                     trade_btn[1] + random.randint(-3, 3),
                     duration=random.uniform(0.15, 0.3),
                     tween=pyautogui.easeOutQuad)
    time.sleep(random.uniform(0.05, 0.15))
    pyautogui.click()
    print("[enter_gold_and_trade] Трейд отправлен!")


def wait_for_trade_accepted_and_complete(discord_nick, timeout=60, check_interval=3.0):
    """Ждёт что игрок подтвердит трейд. Возвращает True если трейд завершён."""
    from recruit_config import cfg
    print(f"[wait_for_trade_accepted] Ждём подтверждения трейда от '{discord_nick}' (до {timeout}с)...")

    deadline = time.time() + timeout
    prev_snapshot = ""

    while time.time() < deadline:
        time.sleep(random.uniform(check_interval - 0.5, check_interval + 0.5))

        # Проверяем что трейд-окно закрылось
        try:
            loot = pyautogui.locateOnScreen(cfg["img_trade"], confidence=0.85)
            if not loot:
                print("[wait_for_trade_accepted] Трейд завершён (окно закрылось)!")
                return True
        except Exception:
            print("[wait_for_trade_accepted] Трейд завершён!")
            return True

    print("[wait_for_trade_accepted] Таймаут ожидания подтверждения трейда")
    return False


def handle_trade_with_gold(discord_nick):
    """Полный цикл трейда с золотом."""
    print(f"[handle_trade_with_gold] Начинаем трейд с '{discord_nick}'...")

    # Ждём открытия трейд-окна
    print("[handle_trade_with_gold] Ждём открытия трейд-окна от игрока...")

    trade_opened = False
    deadline = time.time() + 60
    while time.time() < deadline:
        try:
            from recruit_config import cfg
            loot = pyautogui.locateOnScreen(cfg["img_trade"], confidence=0.85)
            if loot:
                trade_opened = True
                print("[handle_trade_with_gold] Трейд-окно открыто!")
                break
        except Exception:
            pass

        time.sleep(random.uniform(2.0, 3.0))

    if not trade_opened:
        print("[handle_trade_with_gold] Игрок не открыл трейд-окно (таймаут)")
        return False

    time.sleep(random.uniform(1.0, 1.5))

    # Читаем сумму
    requested_amount = _read_trade_left_amount()
    if requested_amount <= 0:
        print("[handle_trade_with_gold] Не удалось прочитать сумму — используем минимум 100к")
        requested_amount = 100000

    # Рассчитываем нашу сумму
    offer_amount = calculate_offer(requested_amount)

    # Вводим сумму и подтверждаем
    enter_gold_and_trade(offer_amount)

    # Ждём завершения
    success = wait_for_trade_accepted_and_complete(discord_nick)
    return success


if __name__ == '__main__':
    # Тест
    print("Тест: calculate_offer(70000) =", calculate_offer(70000))
    print("Тест: calculate_offer(320000) =", calculate_offer(320000))
    print("Тест: calculate_offer(150000) =", calculate_offer(150000))

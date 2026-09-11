"""
recruit_main.py — логика бота.
Запуск: python recruit_main.py
"""

import os, time, math, random, re, json, threading
import pyautogui, pytesseract, keyboard
import cv2
import numpy as np
from PIL import Image, ImageGrab
import PIL.ImageOps
from anthropic import Anthropic

from recruit_config import cfg, load_config, save_config, _apply_tesseract, get_delay
from recruit_lines  import pick, pick_decline
from trade_functions import handle_trade_with_gold, calculate_offer
import recruit_gui as gui

pyautogui.FAILSAFE = False
DEBUG_DIR = 'debug'
os.makedirs(DEBUG_DIR, exist_ok=True)

# ════════════════════════════════════════════════════════════
#  СТОП-СОБЫТИЕ
# ════════════════════════════════════════════════════════════
_stop_event = threading.Event()
bot_running = False

def is_running():
    return bot_running

# ════════════════════════════════════════════════════════════
#  СТАТИСТИКА И ЛОГ
# ════════════════════════════════════════════════════════════
_stats = {"found": 0, "ironman": 0, "added": 0, "wrong": 0, "worlds": 0}

def log(msg, level='INFO'):
    ts = time.strftime('%H:%M:%S')
    print(f"[{ts}] [{level}] {msg}")
    gui.gui_log(msg, level)

def dbg(msg):
    if cfg.get("debug_verbose"):
        log(msg, 'DEBUG')

def upd_stats():
    gui.gui_update_stats(_stats)

# ════════════════════════════════════════════════════════════
#  FEEDBACK
# ════════════════════════════════════════════════════════════
FEEDBACK_FILE = 'feedback_log.json'
feedback_log  = []

def load_feedback():
    global feedback_log
    if os.path.exists(FEEDBACK_FILE):
        with open(FEEDBACK_FILE, 'r', encoding='utf-8') as f:
            feedback_log = json.load(f)
    log(f"Feedback: {len(feedback_log)} записей")

def save_feedback(player_msg, ai_reply, approved):
    feedback_log.append({
        "player_msg": player_msg, "ai_reply": ai_reply,
        "approved": approved, "timestamp": time.strftime('%Y-%m-%d %H:%M:%S'),
    })
    with open(FEEDBACK_FILE, 'w', encoding='utf-8') as f:
        json.dump(feedback_log, f, ensure_ascii=False, indent=2)

def build_feedback_context():
    if not feedback_log:
        return ""
    good = [f for f in feedback_log if     f['approved']][-6:]
    bad  = [f for f in feedback_log if not f['approved']][-6:]
    ctx  = "\n\nExamples of GOOD replies:\n"
    for f in good:
        ctx += f'  Player: "{f["player_msg"]}" → You: "{f["ai_reply"]}"\n'
    if bad:
        ctx += "\nExamples of BAD replies (avoid):\n"
        for f in bad:
            ctx += f'  Player: "{f["player_msg"]}" → You (wrong): "{f["ai_reply"]}"\n'
    return ctx

# ════════════════════════════════════════════════════════════
#  ANTHROPIC
# ════════════════════════════════════════════════════════════
client = Anthropic()
SYSTEM_PROMPT = """You are a friendly OSRS player having a casual in-game chat.
Your style: very casual, short sentences, OSRS slang (gl, gz, lmao, ngl, hmu, tbh, lol).
Keep replies SHORT — max 80 characters (OSRS chat limit).
Reply ONLY with the message text, nothing else. Never sound like a bot."""

# ════════════════════════════════════════════════════════════
#  ХЕЛПЕРЫ МЫШИ / ПЕЧАТИ
# ════════════════════════════════════════════════════════════
def human_delay(mn=0.2, mx=0.6):
    t = random.uniform(mn, mx)
    dbg(f"Задержка {t:.2f}с")
    time.sleep(t)

def human_move(x, y, duration=None):
    if duration is None:
        duration = random.uniform(0.2, 0.5)
    pyautogui.moveTo(x + random.randint(-3, 3),
                     y + random.randint(-3, 3),
                     duration=duration, tween=pyautogui.easeOutQuad)

def human_click_btn(button='right', clicks=1):
    interval = random.uniform(0.08, 0.2) if clicks == 2 else 0.1
    for _ in range(clicks):
        pyautogui.click(button=button)
        if clicks > 1:
            time.sleep(interval)

def human_click(x, y, button='left'):
    human_move(x, y)
    human_delay(0.05, 0.15)
    pyautogui.click(button=button)

def human_type(text, wpm_range=(50, 80)):
    for char in text:
        if random.random() < 0.03 and char.isalpha():
            wrong = random.choice('abcdefghijklmnopqrstuvwxyz')
            pyautogui.typewrite(wrong, interval=0)
            time.sleep(random.uniform(0.06, 0.18))
            pyautogui.press('backspace')
            time.sleep(random.uniform(0.04, 0.09))
        wpm   = random.uniform(*wpm_range)
        delay = 60 / (wpm * 5)
        pyautogui.typewrite(char, interval=0)
        time.sleep(delay + random.uniform(-0.01, 0.025))

def send_chat(msg):
    cb = cfg["chat_box"]
    log(f"→ Чат: '{msg}'", 'OK')
    time.sleep(random.uniform(1.2, 3.5))
    human_click(cb[0], cb[1])
    human_delay(0.1, 0.25)
    human_type(msg)
    human_delay(0.08, 0.2)
    pyautogui.press('enter')

# ════════════════════════════════════════════════════════════
#  OCR ХЕЛПЕРЫ
# ════════════════════════════════════════════════════════════
def grab_region_pil(x, y, w, h):
    return ImageGrab.grab(bbox=(x, y, x+w, y+h))

def grab_region_cv2(x, y, w, h):
    img_pil = grab_region_pil(x, y, w, h)
    img     = np.array(img_pil.convert('RGB'))
    return img[:, :, ::-1].copy()

def save_debug_img_cv2(img_cv2, name):
    if cfg.get("debug_screenshots"):
        ts   = time.strftime('%H%M%S')
        path = os.path.join(DEBUG_DIR, f"{ts}_{name}.png")
        cv2.imwrite(path, img_cv2)
        dbg(f"Debug: {path}")

def save_debug_img_pil(img_pil, name):
    if cfg.get("debug_screenshots"):
        ts   = time.strftime('%H%M%S')
        path = os.path.join(DEBUG_DIR, f"{ts}_{name}.png")
        img_pil.save(path)
        dbg(f"Debug: {path}")

def normalize_name(name):
    return re.sub(r'[^a-z0-9 _-]', '', name.lower().strip())

def _levenshtein_ratio(s, t):
    """
    Similarity ratio на основе расстояния Левенштейна.
    1.0 = идентично, 0.0 = полностью разные.
    Более строгое чем посимвольное пересечение.
    """
    m, n = len(s), len(t)
    if m == 0 and n == 0:
        return 1.0
    if m == 0 or n == 0:
        return 0.0
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = i
        for j in range(1, n + 1):
            cost = 0 if s[i-1] == t[j-1] else 1
            curr = min(dp[j] + 1, prev + 1, dp[j-1] + cost)
            dp[j-1] = prev
            prev = curr
        dp[n] = prev
    dist = dp[n]
    return 1.0 - dist / max(m, n)

def names_match(a, b, threshold=None):
    """
    Сравнивает два ника. Использует расстояние Левенштейна — строже
    чем посимвольное пересечение (которое давало Anor~EscanorI=56%).
    Также проверяет: один содержится в другом (OCR может обрезать начало/конец).
    """
    if threshold is None:
        threshold = cfg.get("nick_match_threshold", 0.75)

    def clean(s):
        s = normalize_name(s)
        # OCR-замены
        s = s.replace('|','l').replace('0','o').replace('1','l').replace(' ','')
        return s

    ca, cb = clean(a), clean(b)
    dbg(f"Сравнение: '{ca}' vs '{cb}'")

    if not ca or not cb:
        log("Один из ников пустой", 'WARN')
        return False

    # Точное совпадение
    if ca == cb:
        log(f"Ники совпали (точно): '{a}' ~ '{b}'", 'OK')
        return True

    # Один содержит другой (OCR мог срезать первые/последние символы)
    # Но только если короткий не слишком мал (минимум 4 символа)
    shorter = ca if len(ca) <= len(cb) else cb
    longer  = cb if len(ca) <= len(cb) else ca
    if len(shorter) >= 4 and shorter in longer:
        # Проверяем что короткий составляет >= 60% длинного
        ratio = len(shorter) / len(longer)
        if ratio >= 0.6:
            log(f"Ники совпали (подстрока {ratio:.0%}): '{a}' ~ '{b}'", 'OK')
            return True

    # Расстояние Левенштейна
    lev = _levenshtein_ratio(ca, cb)
    log(f"Сходство (Levenshtein) '{a}'~'{b}': {lev:.0%} (порог {threshold:.0%})")
    if lev >= threshold:
        log(f"Ники совпали: '{a}' ~ '{b}'", 'OK')
        return True

    log(f"Ники НЕ совпали: '{a}' vs '{b}'", 'WARN')
    return False

# ════════════════════════════════════════════════════════════
#  OCR OSRS МЕНЮ — cv2 + runescape2 по context_menu_region
# ════════════════════════════════════════════════════════════
def _ocr_region_runescape(img_cv2, scale_pct=247, thresh_val=138):
    """
    Масштабирует, делает THRESH_BINARY_INV, OCR с runescape2.
    Возвращает (text, data_dict, scale_factor).
    """
    new_w = int(img_cv2.shape[1] * scale_pct / 100)
    new_h = int(img_cv2.shape[0] * scale_pct / 100)
    resized   = cv2.resize(img_cv2, (new_w, new_h), interpolation=cv2.INTER_AREA)
    gray      = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, thresh_val, 255, cv2.THRESH_BINARY_INV)

    tessdata = cfg["tessdata_dir"]
    whitelist = ('abcdefghijklmnopqrstuvwxyz'
                 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_() ')

    try:
        data = pytesseract.image_to_data(
            thresh, lang='runescape2',
            output_type=pytesseract.Output.DICT,
            config=(f'-c tessedit_char_whitelist="{whitelist}" '
                    f'--tessdata-dir "{tessdata}"')
        )
    except Exception as e:
        dbg(f"runescape2 недоступен ({e}), eng")
        data = pytesseract.image_to_data(
            thresh, lang='eng',
            output_type=pytesseract.Output.DICT,
            config='--psm 11'
        )
    return thresh, data, scale_pct / 100


def _ocr_full_text(thresh, tessdata, whitelist):
    """Возвращает полный текст OCR одной строкой (для regex-поиска)."""
    try:
        return pytesseract.image_to_string(
            thresh, lang='runescape2',
            config=(f'-c tessedit_char_whitelist="{whitelist}" '
                    f'--tessdata-dir "{tessdata}"')
        )
    except Exception:
        return pytesseract.image_to_string(thresh, lang='eng', config='--psm 6')


def _find_trade_word_coords(data, sf, rx, ry, osrs_name=None):
    """
    Ищет координаты строки Trade в контекст-меню.
    Стратегия: ищем 'trade' рядом с именем / 'with' / 'level' — исключает мусор.
    Fallback: первое слово с 'trade'.
    """
    words, lefts, tops = data['text'], data['left'], data['top']
    norm_name = osrs_name.lower().replace(' ', '') if osrs_name else ''

    # Проход 1: ищем 'trade' с контекстом (имя / with / level рядом)
    for i, w in enumerate(words):
        if 'trade' not in w.lower():
            continue
        ctx_words = [x.lower() for x in words[max(0, i-2):i+5]]
        ctx_str   = ''.join(ctx_words)
        has_with  = any('with' in cw for cw in ctx_words)
        has_name  = bool(norm_name) and norm_name[:4] in ctx_str
        has_level = 'level' in ctx_str
        if has_with or has_name or has_level:
            cx = int(lefts[i] / sf) + rx
            cy = int(tops[i]  / sf) + ry + 10
            dbg(f"Trade coords (точный): '{w}' → ({cx},{cy})")
            return cx, cy

    # Проход 2: любое слово с 'trade'
    for i, w in enumerate(words):
        if 'trade' in w.lower():
            cx = int(lefts[i] / sf) + rx
            cy = int(tops[i]  / sf) + ry + 10
            dbg(f"Trade coords (fallback): '{w}' → ({cx},{cy})")
            return cx, cy

    return None, None


def _find_keyword_coords(data, sf, rx, ry, keyword1, keyword2=None):
    """Ищет координаты ключевого слова в data."""
    words, lefts, tops = data['text'], data['left'], data['top']
    window = 2 if keyword2 else 1
    for i in range(len(words) - window + 1):
        chunk = ' '.join(words[i:i+window]).lower()
        if keyword1 in chunk and (not keyword2 or keyword2 in chunk):
            cx = int(lefts[i] / sf) + rx
            cy = int(tops[i]  / sf) + ry
            return cx, cy
    return None, None


def find_trade_in_menu_ocr(near_x=None, near_y=None):
    """
    OCR области контекст-меню OSRS.
    near_x, near_y — координаты правого клика. Если заданы, ищем меню
    В ОГРАНИЧЕННОЙ ОБЛАСТИ вокруг этой точки (±300px), а не по всему
    context_menu_region. Это исключает ложные срабатывания по чату.
    Возвращает (x, y, osrs_name) или (None, None, None).
    """
    log("Ищем 'Trade with X' в меню OSRS...")

    # Если знаем где кликнули — сужаем область поиска
    if near_x is not None and near_y is not None:
        sw, sh = pyautogui.size()
        margin = 320  # меню никогда не появляется дальше 320px от клика
        rx = max(0, near_x - margin)
        ry = max(0, near_y - margin)
        rr = min(sw, near_x + margin)
        rb = min(sh, near_y + margin)
        rw = rr - rx
        rh = rb - ry
        log(f"Область поиска меню: ({rx},{ry},{rw},{rh})", 'DEBUG')
    else:
        rx, ry, rw, rh = cfg["context_menu_region"]

    img_cv2           = grab_region_cv2(rx, ry, rw, rh)
    thresh, data, sf  = _ocr_region_runescape(img_cv2)
    save_debug_img_cv2(thresh, "context_menu_thresh")

    tessdata  = cfg["tessdata_dir"]
    whitelist = ('abcdefghijklmnopqrstuvwxyz'
                 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_() ')

    # Полный текст для regex
    full_text = _ocr_full_text(thresh, tessdata, whitelist)
    dbg(f"Полный текст меню:\n{full_text.strip()[:400]}")

    # Ищем "Trade with NAME (level-N)" или "TradewithNAME(level-N)"
    # Разные варианты склейки которые даёт OCR
    patterns = [
        # Нормальный: "Trade with Hocticc (level-125)"
        r'[Tt]rade\s+[Ww]ith\s+([A-Za-z0-9][A-Za-z0-9 _-]*?)\s*[\(\[]',
        # Склеенный: "TradewithHocticc(level-125)"
        r'[Tt]rade\s*[Ww]ith\s*([A-Za-z0-9][A-Za-z0-9_-]+)\s*[\(\[]',
        # Без скобки в конце строки
        r'[Tt]rade\s*[Ww]ith\s+([A-Za-z0-9][A-Za-z0-9 _-]{1,20}?)(?:\s*$|\n)',
        # Самый жёсткий — 'Trade' потом до '(' всё подряд
        r'[Tt]rade[Ww]ith([A-Za-z0-9][A-Za-z0-9_-]+)',
    ]

    osrs_name = None
    for pat in patterns:
        m = re.search(pat, full_text)
        if m:
            osrs_name = m.group(1).strip()
            # Убираем слово "with" если оно попало в имя (при склейке)
            osrs_name = re.sub(r'^[Ww]ith\s*', '', osrs_name).strip()
            if len(osrs_name) >= 2:
                dbg(f"Regex паттерн '{pat}' → '{osrs_name}'")
                break
            else:
                osrs_name = None

    if not osrs_name:
        log("'Trade with' не найдено (regex)", 'WARN')
        if cfg.get("debug_verbose"):
            dbg(f"Слова в меню: {[w for w in data['text'] if w.strip()][:30]}")
        return None, None, None

    # Координаты — находим слово 'trade' в word-data
    cx, cy = _find_trade_word_coords(data, sf, rx, ry, osrs_name=osrs_name)
    if cx is None:
        # Fallback: середина региона
        cx, cy = rx + rw // 4, ry + rh // 2
        dbg("Координаты Trade: fallback к центру региона")

    log(f"OSRS меню: 'Trade with {osrs_name}' на ({cx},{cy})", 'OK')
    return cx, cy, osrs_name


def find_option_in_menu_ocr(keyword1, keyword2=None, near_x=None, near_y=None):
    """
    Ищет произвольный пункт меню (напр. 'add friend').
    near_x/near_y — если заданы, ищем только в радиусе 320px от них.
    """
    if near_x is not None and near_y is not None:
        sw, sh = pyautogui.size()
        margin = 320
        rx = max(0, near_x - margin)
        ry = max(0, near_y - margin)
        rw = min(sw, near_x + margin) - rx
        rh = min(sh, near_y + margin) - ry
    else:
        rx, ry, rw, rh = cfg["context_menu_region"]
    img_cv2           = grab_region_cv2(rx, ry, rw, rh)
    thresh, data, sf  = _ocr_region_runescape(img_cv2)

    tessdata  = cfg["tessdata_dir"]
    whitelist = ('abcdefghijklmnopqrstuvwxyz'
                 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_() ')

    full_text = _ocr_full_text(thresh, tessdata, whitelist)
    search    = f"{keyword1}.*{keyword2}" if keyword2 else keyword1

    # Пробуем найти через word-data (точнее для координат)
    cx, cy = _find_keyword_coords(data, sf, rx, ry, keyword1, keyword2)
    if cx:
        dbg(f"'{keyword1} {keyword2 or ''}' на ({cx},{cy})")
        return cx, cy

    # Fallback: если в полном тексте есть — возвращаем приближённые координаты
    if re.search(search, full_text, re.IGNORECASE):
        cx, cy = rx + rw // 4, ry + rh // 2
        log(f"'{keyword1}' найдено в тексте (approx coords {cx},{cy})", 'WARN')
        return cx, cy

    log(f"'{keyword1} {keyword2 or ''}' не найдено", 'WARN')
    return None, None

# ════════════════════════════════════════════════════════════
#  OCR DISCORD-КАРТОЧКИ
#
#  Структура карточки (правее зелёной полоски Loot.png):
#    строка 1: [аватар]  Falcon Scout  APP  10/11/25, ...
#    строка 2: [ИМЯ ИГРОКА]   ← нас интересует эта строка
#    строка 3: Current World  493
#    строка 4: Combat Level   126
#    ...
#
#  Проблема "V ndetta": ник может начинаться левее позиции
#  слова "Falcon" потому что иконка аккаунта/цифра стоит
#  перед именем. Поэтому crop берём с x=0 карточки.
# ════════════════════════════════════════════════════════════
def read_nick_from_discord_card():
    log("Читаем ник из Discord-карточки...")

    # Находим Loot.png — весь экран, без region
    loot_pos = None
    try:
        loot_pos = pyautogui.locateOnScreen(cfg["img_loot"], confidence=0.95)
    except Exception as e:
        dbg(f"locateOnScreen Loot.png: {e}")

    if not loot_pos:
        log("Loot.png не найден для чтения ника", 'ERR')
        return None

    lx, ly, lw, lh = loot_pos
    log(f"Loot.png на ({lx},{ly}) w={lw} h={lh}")

    # Карточка начинается сразу правее полоски (небольшой отступ назад)
    card_x = lx + lw - 10
    card_y = ly
    card_w = 420
    card_h = lh

    dbg(f"Регион карточки: ({card_x},{card_y},{card_w},{card_h})")
    card_img = grab_region_pil(card_x, card_y, card_w, card_h)
    save_debug_img_pil(card_img, "discord_card")

    # Масштабируем x3 для точного OCR
    scale = 3
    big   = card_img.resize((card_img.width * scale, card_img.height * scale), Image.LANCZOS)

    # OCR с word-координатами для поиска "Falcon Scout"
    data = pytesseract.image_to_data(
        big,
        output_type=pytesseract.Output.DICT,
        config='--psm 11 -l eng',
    )

    words, lefts, tops, widths, heights = (
        data['text'], data['left'], data['top'], data['width'], data['height']
    )

    if cfg.get("debug_verbose"):
        visible = [w for w in words if w.strip()]
        dbg(f"Слова в карточке: {visible[:30]}")

    # Ищем строку с "Falcon Scout"
    falcon_y  = None
    row_h     = None

    for i in range(len(words)):
        w      = words[i].lower().strip()
        w_next = words[i+1].lower().strip() if i+1 < len(words) else ''

        if 'falcon' in w and 'scout' in w_next:
            falcon_y, row_h = tops[i], heights[i]
            log(f"'Falcon Scout' в карточке на scaled y={falcon_y}", 'OK')
            break
        if 'falcon' in w and 'scout' in w:
            falcon_y, row_h = tops[i], heights[i]
            log(f"'FalconScout' (слиплось) scaled y={falcon_y}", 'OK')
            break
        if w == 'falcon':
            falcon_y, row_h = tops[i], heights[i]
            log(f"Только 'Falcon' scaled y={falcon_y}", 'WARN')
            break

    if falcon_y is None:
        log("'Falcon Scout' не найден в карточке", 'ERR')
        save_debug_img_pil(big, "discord_card_big_debug")
        return None

    # ── Обрезаем строку ника ──────────────────────────────
    #
    # КЛЮЧЕВОЕ ИСПРАВЛЕНИЕ:
    # Начинаем с x=0 (левый край карточки), а НЕ от позиции слова Falcon.
    # Это гарантирует что первые символы ника (напр. "V" в "Vndetta")
    # не обрезаются если они левее заголовка.
    #
    nick_top_s    = falcon_y + row_h + 4       # сразу под строкой Falcon Scout
    nick_height_s = max(row_h + 10, 70)        # высота с запасом
    nick_left_s   = 0                          # с самого левого края карточки
    nick_width_s  = big.width                  # вся ширина карточки

    log(f"Область ника (scaled): x={nick_left_s} y={nick_top_s} "
        f"w={nick_width_s} h={nick_height_s} "
        f"[реал: x={card_x} y={card_y + nick_top_s//scale} "
        f"w={card_w} h={nick_height_s//scale}]")

    nick_crop = big.crop((nick_left_s, nick_top_s,
                          nick_left_s + nick_width_s,
                          nick_top_s  + nick_height_s))
    save_debug_img_pil(nick_crop, "nick_crop_color")

    # Инвертируем (Discord: светлый текст на тёмном фоне)
    nick_gray = nick_crop.convert('L')
    nick_inv  = PIL.ImageOps.invert(nick_gray)
    save_debug_img_pil(nick_inv, "nick_crop_inv")

    # OCR — psm 7 (одна строка текста)
    raw = pytesseract.image_to_string(
        nick_inv,
        config=(
            '--psm 7 -l eng '
            '-c tessedit_char_whitelist='
            'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_- '
        )
    ).strip()

    dbg(f"OCR ника raw: '{raw}'")

    # Берём первую непустую строку и убираем лишние пробелы внутри
    # (OCR иногда ставит пробел между символами одного слова)
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        log("Ник не считан", 'ERR')
        return None

    # Убираем пробелы внутри ника — они появляются из-за иконки аккаунта
    # перед именем (маленький значок iron/normal выглядит как отдельный символ)
    nick_raw = lines[0]

    # Если первое "слово" это один символ (иконка/артефакт) — пропускаем его
    parts = nick_raw.split()
    if len(parts) >= 2 and len(parts[0]) == 1:
        # Первый символ скорее всего артефакт OCR от иконки аккаунта
        nick_clean = ''.join(parts[1:])
        dbg(f"Убираем первый символ-артефакт '{parts[0]}' → '{nick_clean}'")
    else:
        # Убираем все пробелы (join без разделителя) — ник в OSRS без пробелов
        nick_clean = ''.join(parts)

    log(f"Discord ник: '{nick_clean}'", 'OK')
    return nick_clean

# ════════════════════════════════════════════════════════════
#  IRON-ПРОВЕРКА
# ════════════════════════════════════════════════════════════
# ════════════════════════════════════════════════════════════
#  ЧАТ — ЧТЕНИЕ И ПАРСИНГ
#
#  Формат строки OSRS чата: [HH:MM] PlayerName: text
#  Строка ввода внизу:      PlayerName: text*   (не парсим)
#  Системные сообщения — без двоеточия-имени или зелёным цветом.
# ════════════════════════════════════════════════════════════

# Регулярка для строки чата с временем
_CHAT_LINE_RE = re.compile(r'\[?(\d{1,2}:\d{2})\]?\s*([A-Za-z0-9][A-Za-z0-9 _-]{0,19}):\s*(.+)')

def _ocr_one_region(rx, ry, rw, rh, label=''):
    """
    OCR чата OSRS (быстрая версия).

    OSRS чат: тёмный фон, светлый текст.
    Стратегия: инверсия → runescape2 (основной) → eng (fallback).
    Один проход, один порог — быстро чтобы не тормозить Loot.png detection.
    """
    if rw < 10 or rh < 10:
        return ''

    img_cv2 = grab_region_cv2(rx, ry, rw, rh)

    # Масштабируем x3 для точности OCR
    scale   = 3
    img_big = cv2.resize(img_cv2,
                         (img_cv2.shape[1]*scale, img_cv2.shape[0]*scale),
                         interpolation=cv2.INTER_LANCZOS4)
    gray = cv2.cvtColor(img_big, cv2.COLOR_BGR2GRAY)

    # Инвертируем: белый/жёлтый текст OSRS → тёмный на белом фоне
    gray_inv = cv2.bitwise_not(gray)
    _, thresh = cv2.threshold(gray_inv, 150, 255, cv2.THRESH_BINARY)

    if label:
        save_debug_img_cv2(gray,   f"chat_{label}_gray")
        save_debug_img_cv2(thresh, f"chat_{label}_thresh")

    tessdata = cfg["tessdata_dir"]
    wl = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 :.,!()-_'

    # Основной: runescape2 — кастомный OSRS-шрифт, точнее для игрового чата
    try:
        text = pytesseract.image_to_string(
            thresh, lang='runescape2',
            config=f'--psm 6 -c tessedit_char_whitelist={wl} --tessdata-dir "{tessdata}"'
        )
        if len(text.strip()) > 3:
            return text
    except Exception as e:
        dbg(f"runescape2 OCR: {e}")

    # Fallback: eng
    text = pytesseract.image_to_string(
        thresh, config=f'--psm 6 -l eng -c tessedit_char_whitelist={wl}'
    )
    return text

def _ocr_chat_region():
    """
    Читает чат. Пробует chat_region, затем iron_check_region как запасной.
    Возвращает строку с наибольшим кол-вом символов.
    """
    rx, ry, rw, rh = cfg["chat_region"]
    text1 = _ocr_one_region(rx, ry, rw, rh, 'main')

    # Запасной регион (обычно шире)
    rx2, ry2, rw2, rh2 = cfg.get("iron_check_region", [rx, ry, rw, rh])
    text2 = _ocr_one_region(rx2, ry2, rw2, rh2, 'fallback')

    best = text1 if len(text1.strip()) >= len(text2.strip()) else text2
    dbg(f"Chat OCR main({len(text1.strip())}c) fallback({len(text2.strip())}c) "
        f"→ best({len(best.strip())}c)")
    dbg(f"Chat text: '{best[:300]}'")
    return best

def detect_my_nickname():
    """
    Определяет свой ник из строки ввода чата — она всегда внизу.
    Формат строки ввода: "NickName: текст*" или просто "NickName:*"
    Возвращает нормализованный ник или '' если не нашёл.
    """
    raw = _ocr_chat_region()
    # Строка ввода — последняя непустая строка
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        return ''
    # Обычно последние 1-2 строки — строка ввода (может переноситься)
    for line in reversed(lines[-3:]):
        # Ищем паттерн "Name:" или "Name: text*"
        m = re.match(r'^([A-Za-z0-9][A-Za-z0-9 _-]{0,19}):', line)
        if m:
            nick = normalize_name(m.group(1))
            # Проверяем что это не строка с временем [HH:MM]
            if not re.match(r"^\d{1,2}:\d{2}", line):
                dbg(f"Автоопределение ника: '{nick}'")
                return nick
    return ''

def get_my_nickname():
    """
    Возвращает свой ник: из конфига если задан, иначе автоопределение.
    Кэширует результат автоопределения.
    """
    saved = normalize_name(cfg.get("my_nickname", ""))
    if saved:
        return saved
    # Автоопределение
    detected = detect_my_nickname()
    if detected:
        cfg["my_nickname"] = detected
        log(f"Автоопределён ник: '{detected}'", 'OK')
    return detected

def read_chat_lines():
    """
    Читает чат и возвращает список (time_str, name, text).
    Фильтрует: строку ввода, свои сообщения, системные уведомления.
    """
    raw  = _ocr_chat_region()
    my_nick = get_my_nickname()
    result  = []

    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        m = _CHAT_LINE_RE.match(line)
        if not m:
            continue
        ts, name, text = m.group(1), m.group(2).strip(), m.group(3).strip()
        # Пропускаем свои сообщения
        if my_nick and normalize_name(name) == my_nick:
            continue
        result.append((ts, name, text))

    dbg(f"Чат строки: {result[-5:]}")
    return result

def read_chat_text():
    """Возвращает весь сырой текст чата нижним регистром (для поиска ключевых слов)."""
    text = _ocr_chat_region().lower()
    dbg(f"Chat raw (200): '{text[:200]}'")
    return text

def get_new_messages(player_name, since_lines):
    """
    Возвращает новые строки от player_name которых не было в since_lines.
    since_lines — предыдущий результат read_chat_lines().
    """
    current = read_chat_lines()
    norm    = normalize_name(player_name)
    old_set = {(ts, normalize_name(nm), txt) for ts, nm, txt in since_lines}
    new     = []
    for ts, name, text in current:
        if normalize_name(name) == norm:
            if (ts, norm, text) not in old_set:
                new.append((ts, name, text))
    return new

def check_iron_via_chat():
    """Ищет слово 'iron' в chat_region."""
    log("Проверяем чат на 'iron'...")
    text  = read_chat_text()
    found = bool(re.search(r'\biron\b', text))
    log(f"Iron найден: {found}", 'WARN' if found else 'OK')
    return found

def _chat_snapshot():
    """Быстрый снимок сырого текста чата для сравнения."""
    return read_chat_text().replace(' ', '').lower()

def _check_trade_window():
    """Проверяет открыто ли трейд-окно через trade.png."""
    img_trade = cfg.get("img_trade", "trade.png")
    try:
        pos = pyautogui.locateOnScreen(img_trade, confidence=0.85)
        if pos:
            log("Трейд-окно открыто (trade.png найден)", 'OK')
            return True
    except Exception:
        pass
    return False

def _find_player_reply_in_raw(raw_text, player_name, prev_snapshot):
    """
    Ищет новый ответ игрока в сыром OCR-тексте.
    OCR сливает слова без пробелов: '1042KingrConYo' → ищем ник без пробелов.
    Возвращает строку ответа или None.
    """
    norm = normalize_name(player_name).replace(' ', '')
    raw_ns = raw_text.replace(' ', '').lower()

    # Ищем новые блоки текста которых не было в prev_snapshot
    # Стратегия: если raw_ns длиннее prev или содержит новый контент
    if raw_ns == prev_snapshot:
        return None  # ничего нового

    # Ищем строки с ником игрока в сыром тексте (с пробелами и без)
    for line in raw_text.splitlines():
        line_ns = line.replace(' ', '').lower()
        # Пропускаем системные сообщения (начинаются с 4 цифр = время без двоеточия)
        if re.match(r'^\d{4}', line_ns):
            # Формат: '1042KingrConYo' — время+ник+текст слиплись
            # Ищем ник после времени
            after_time = re.sub(r'^\d{4}', '', line_ns)
            if after_time.startswith(norm):
                reply_raw = after_time[len(norm):]
                if reply_raw and len(reply_raw) > 1:
                    # Восстанавливаем читаемый вид через оригинальную строку
                    dbg(f"Ник найден в строке: '{line}' → ответ: '{reply_raw}'")
                    return reply_raw
        else:
            # Нормальный формат '[HH:MM] Nick: text' или 'Nick: text'
            if norm in line_ns and ':' in line:
                parts = line.split(':', 1)
                if len(parts) == 2:
                    reply = parts[1].strip()
                    if reply and len(reply) > 1:
                        return reply
    return None

def wait_for_trade_or_reply(player_name, timeout=90, check_interval=4.0):
    """
    Ждёт одно из:
      - Открытие трейд-окна (trade.png на экране)
      - Новое сообщение от player_name в чате
    Проверяет каждые 3-5 сек.
    Возвращает: ('trade_accepted',) | ('chat', text) | ('timeout',)
    """
    log(f"Ждём реакции от '{player_name}' (до {timeout}с, интервал {check_interval}с)...")
    deadline      = time.time() + timeout
    prev_snapshot = _chat_snapshot()

    while time.time() < deadline:
        if _stop_event.is_set():
            return ('timeout',)

        time.sleep(random.uniform(check_interval - 0.5, check_interval + 0.5))

        # 1. Трейд-окно открылось?
        if _check_trade_window():
            return ('trade_accepted',)

        # 2. Новый текст в чате?
        raw_text    = read_chat_text()
        cur_snapshot = raw_text.replace(' ', '').lower()

        reply = _find_player_reply_in_raw(raw_text, player_name, prev_snapshot)
        if reply:
            log(f"Ответ игрока: '{reply}'", 'OK')
            return ('chat', reply)

        prev_snapshot = cur_snapshot

    log(f"Таймаут {timeout}с", 'WARN')
    return ('timeout',)

# ════════════════════════════════════════════════════════════
#  ЧАТ OCR
# ════════════════════════════════════════════════════════════
def read_chat():
    img  = grab_region_pil(*cfg["chat_region"])
    text = pytesseract.image_to_string(img, config='--psm 6 -l eng')
    return [l.strip() for l in text.splitlines() if l.strip()]

def get_player_reply(player_name, wait_sec=None):
    if wait_sec is None:
        wait_sec = cfg["reply_timeout"]
    norm     = normalize_name(player_name)
    deadline = time.time() + wait_sec
    last     = set(read_chat())
    log(f"Ждём ответа от '{player_name}' ({wait_sec}с)...")
    while time.time() < deadline:
        if _stop_event.is_set():
            return None
        time.sleep(2.5)
        current = read_chat()
        for line in current:
            if line in last:
                continue
            if norm in normalize_name(line) and ':' in line:
                reply = line.split(':', 1)[-1].strip()
                if reply:
                    log(f"Игрок: '{reply}'", 'OK')
                    return reply
        last = set(current)
    log("Нет ответа", 'WARN')
    return None

# ════════════════════════════════════════════════════════════
#  ПОИСК ИГРОКОВ НА МИНИКАРТЕ
# ════════════════════════════════════════════════════════════
def find_red_pixels():
    tl = cfg["minimap_tl"]
    br = cfg["minimap_br"]
    w  = br[0] - tl[0]
    h  = br[1] - tl[1]
    img = grab_region_cv2(tl[0], tl[1], w, h)
    pixels = []
    for x in range(img.shape[1]):
        for y in range(img.shape[0]):
            b, g, r = img[y, x]
            if r < 5 and g > 190 and b > 190:
                pixels.append((tl[0]+x, tl[1]+y))
    dbg(f"Красных пикселей: {len(pixels)}")
    return pixels

def create_arrays(red_pixels):
    arrays = []
    while red_pixels:
        cur   = red_pixels.pop(0)
        group = [cur]
        to_add = []
        for i, p in enumerate(red_pixels):
            if any(math.sqrt((a[0]-p[0])**2+(a[1]-p[1])**2) <= 10 for a in group):
                group.append(p)
                to_add.append(i)
        for idx in reversed(to_add):
            group.append(red_pixels.pop(idx))
        arrays.append(group)
    return arrays



def click_array(array):
    if not array:
        return
    avg_x = sum(p[0] for p in array) // len(array)
    avg_y = sum(p[1] for p in array) // len(array)
    tx    = avg_x + random.randint(-5, 5)
    ty    = avg_y + 30 + random.randint(-3, 3)
    log(f"Клик по игроку ({tx},{ty})")
    human_move(tx, ty)
    human_delay(0.05, 0.2)
    human_click_btn(button='right', clicks=1)
    human_delay(0.01, 0.2)
    human_click_btn(button='right', clicks=1)
    if random.random() < 0.2:
        human_click_btn(button='right', clicks=1)
    time.sleep(random.uniform(3.5, 4.5))

# ════════════════════════════════════════════════════════════
#  ДОМАШНЯЯ ПОЗИЦИЯ — ЖЁЛТЫЙ ПРЯМОУГОЛЬНИК
#
#  В TOA рейде RuneLite рисует жёлтые прямоугольники на тайлах.
#  Наш персонаж должен стоять в ЦЕНТРАЛЬНОМ из них.
#  Положение прямоугольников меняется в зависимости от угла камеры.
#  Поэтому ищем их программно по жёлтым пикселям каждый раз.
# ════════════════════════════════════════════════════════════

def find_yellow_rectangles(search_region=None):
    """
    Находит жёлтые прямоугольники на экране (RuneLite tile overlays).
    Жёлтый в OSRS: R>200, G>200, B<80.

    search_region = (x, y, w, h) — область поиска.
    Если None — ищет по всему экрану.

    Возвращает список (cx, cy, area) отсортированный по X координате.
    cx, cy — центр прямоугольника в экранных координатах.
    """
    if search_region:
        rx, ry, rw, rh = search_region
    else:
        sw, sh = pyautogui.size()
        rx, ry, rw, rh = 0, 0, sw, sh

    img = grab_region_cv2(rx, ry, rw, rh)

    # Маска жёлтых пикселей
    lower = np.array([0,   180, 180], dtype=np.uint8)   # BGR
    upper = np.array([80,  255, 255], dtype=np.uint8)
    mask  = cv2.inRange(img, lower, upper)

    save_debug_img_cv2(mask, "yellow_mask")

    # Морфология — заполняем разрывы в линиях
    kernel = np.ones((3, 3), np.uint8)
    mask   = cv2.dilate(mask, kernel, iterations=2)
    mask   = cv2.erode(mask,  kernel, iterations=1)

    # Находим контуры
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    rects = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 1000:   # слишком маленькие — пропускаем
            continue
        x, y, w, h = cv2.boundingRect(cnt)
        cx = rx + x + w // 2
        cy = ry + y + h // 2
        rects.append((cx, cy, area, x, y, w, h))

    # Сортируем по X (слева направо)
    rects.sort(key=lambda r: r[0])

    if rects:
        dbg(f"Жёлтых прямоугольников: {len(rects)}, "
            f"позиции X: {[r[0] for r in rects]}")
    else:
        dbg("Жёлтых прямоугольников не найдено")

    return rects

def find_center_rectangle(search_region=None):
    """
    Находит жёлтый прямоугольник и возвращает его центр.
    Берём самый большой найденный контур.
    """
    rects = find_yellow_rectangles(search_region)
    dbg(f"Найдено {len(rects)} жёлтых контуров")

    if not rects:
        log("Жёлтый прямоугольник не найден", 'WARN')
        return None

    # Берём самый большой по площади
    best = max(rects, key=lambda r: r[2])
    cx, cy = best[0], best[1]
    log(f"Жёлтый прямоугольник → центр ({cx},{cy}) area={best[2]:.0f}", 'OK')
    return cx, cy

def go_to_home_position():
    """
    Кликает в домашнюю позицию (центральный жёлтый прямоугольник).

    Приоритет:
      1. home_region из конфига (настраивается кнопкой Разметить в GUI)
         → надёжнее всего — просто разметь центр rect_B один раз
      2. Автопоиск жёлтых прямоугольников через cv2 (если home_region не задан)
    """
    # Приоритет 1: home_region из конфига
    hr = cfg.get("home_region", [0, 0, 0, 0])
    x, y, w, h = hr
    if w > 5 and h > 5:
        cx = x + w // 2
        cy = y + h // 2
        log(f"home_region → ({cx},{cy})")
        human_move(cx, cy)
        human_delay(0.05, 0.1)
        pyautogui.click()
        time.sleep(random.uniform(1.0, 1.8))
        return

    # Приоритет 2: автопоиск (если home_region не настроен)
    log("home_region не настроен — пробуем автопоиск жёлтых прямоугольников", 'WARN')
    sw, sh = pyautogui.size()
    search = (0, sh // 5, sw * 2 // 3, sh * 3 // 5)
    pos = find_center_rectangle(search_region=search)

    if pos is None:
        log("Домашняя позиция не найдена — настрой home_region в Настройках!", 'ERR')
        return

    cx, cy = pos
    log(f"Автопоиск → ({cx},{cy})")
    human_move(cx, cy)
    human_delay(0.05, 0.1)
    pyautogui.click()
    time.sleep(random.uniform(1.0, 1.8))

# ════════════════════════════════════════════════════════════
#  ТРЕЙД + СРАВНЕНИЕ НИКОВ + IRON
# ════════════════════════════════════════════════════════════
def check_player(player_x, player_y, discord_nick):
    """
    Кликает Trade with, читает chat_region.
    - Если 'iron' в чате → 'ironman'
    - Если 'busy' / 'sending trade offer' → 'ok' (игрок обычный, начинаем диалог)
    - Если 'Trade with' не найдено → 'trade_failed'
    - Если ники не совпали → 'wrong_player'
    Возвращает: 'ok' | 'ironman' | 'wrong_player' | 'trade_failed'
    """
    log(f"Правый клик ({player_x},{player_y}) для трейда...")
    # Запоминаем текущее состояние чата чтобы потом найти новые сообщения
    chat_before = read_chat_lines()
    human_move(player_x, player_y)
    human_delay(0.2, 0.4)
    pyautogui.click(button='right')
    human_delay(0.7, 1.0)

    tx, ty, osrs_name = find_trade_in_menu_ocr(near_x=player_x, near_y=player_y)

    if tx is None:
        pyautogui.press('escape')
        log("Trade with не найдено в меню", 'WARN')
        return 'trade_failed'

    if not names_match(osrs_name, discord_nick):
        log(f"Ники НЕ совпали: Discord='{discord_nick}' OSRS='{osrs_name}'", 'WARN')
        pyautogui.press('escape')
        return 'wrong_player'

    log("Ники совпали — кликаем Trade...", 'OK')
    # Двигаем мышь на строку Trade и кликаем — БЕЗ движения мыши после!
    # pyautogui.moveTo НЕ вызываем после клика — это заставляет персонажа идти
    pyautogui.moveTo(tx + random.randint(-2, 2),
                     ty + random.randint(-2, 2),
                     duration=random.uniform(0.15, 0.25),
                     tween=pyautogui.easeOutQuad)
    human_delay(0.05, 0.12)
    pyautogui.click()
    log(f"Кликнули Trade на ({tx},{ty})", 'DEBUG')

    # Сохраняем снимок чата ДО — для сравнения что появилось нового
    snapshot_before = _chat_snapshot()

    # Ждём 5 сек — за это время OSRS пишет в чат результат трейда.
    # Ключевые слова (OCR часто сливает слова без пробелов — ищем в обоих форматах)
    # «Sending trade offer»  «busy at the moment»  «Iron» (ironman)
    KEYWORDS_RAW = [
        'sendingtradeoffer', 'busyatthemoment', 'tradeoffer',
        'alreadyonthatworld', 'wishtotrade', 'otherplayerdeclined',
    ]
    KEYWORDS_IRON = ['ironman', 'groupironman', 'hardcoreironman', 'ultimateironman']

    time.sleep(4.0)
    chat_text   = read_chat_text()
    chat_nospace = chat_text.replace(' ', '').lower()
    dbg(f"Чат после трейда (no-space 150c): '{chat_nospace[:150]}'")

    # Проверяем iron
    if 'iron' in chat_nospace:
        log("Iron найден в чате после трейда — пропускаем", 'WARN')
        _stats["ironman"] += 1
        upd_stats()
        go_to_home_position()
        return 'ironman'

    # Проверяем что трейд ушёл
    trade_sent = any(kw in chat_nospace for kw in KEYWORDS_RAW)
    if trade_sent:
        log("Трейд отправлен — начинаем диалог", 'OK')
        return 'ok'

    # Ключевых слов нет — ники совпали, продолжаем диалог в любом случае
    log("Ключевые слова не найдены но ники совпали — продолжаем диалог", 'WARN')
    return 'ok'



# ════════════════════════════════════════════════════════════
#  ДОБАВЛЕНИЕ В ДРУЗЬЯ
# ════════════════════════════════════════════════════════════
def add_friend(player_x, player_y, discord_nick):
    log(f"Добавляем {discord_nick} в друзья...")
    human_move(player_x, player_y)
    human_delay(0.2, 0.4)
    pyautogui.click(button='right')
    human_delay(0.7, 1.0)

    # Передаём координаты игрока чтобы искать меню только рядом
    cx, cy = find_option_in_menu_ocr('add', 'friend',
                                      near_x=player_x, near_y=player_y)
    if cx is None:
        pyautogui.press('escape')
        log("'Add friend' не найдено", 'ERR')
        return False

    log(f"'Add friend' на ({cx},{cy})")
    human_move(cx, cy)
    human_delay(0.1, 0.25)
    pyautogui.click()
    time.sleep(random.uniform(1.0, 2.0))

    try:
        br  = cfg["minimap_br"]
        img = grab_region_cv2(0, 0, br[0], br[1])
        mask  = (img[:,:,1].astype(int) > 150) & \
                (img[:,:,1].astype(int) > img[:,:,2].astype(int) * 1.5) & \
                (img[:,:,1].astype(int) > img[:,:,0].astype(int) * 1.5)
        green = int(np.sum(mask))
        added = green > 15
        dbg(f"Зелёных пикселей: {green}")
    except Exception as e:
        log(f"Ошибка проверки зелёного ника: {e}", 'ERR')
        added = False

    if added:
        log(f"✓ {discord_nick} добавлен!", 'OK')
        _stats["added"] += 1
        upd_stats()
    else:
        log("Клик был, зелёный ник не подтверждён", 'WARN')
    return added

# ════════════════════════════════════════════════════════════
#  ИИ
# ════════════════════════════════════════════════════════════
def ai_reply_with_approval(player_msg, history):
    system = SYSTEM_PROMPT + build_feedback_context()
    log("Генерируем ответ ИИ...")
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=60, system=system, messages=history,
        )
        reply = response.content[0].text.strip()[:80]
    except Exception as e:
        log(f"Ошибка API: {e}", 'ERR')
        return None, False

    log(f"ИИ: '{reply}'")
    log(f"{cfg['hotkey_approve']}=отправить  {cfg['hotkey_reject']}=пропустить ({cfg['ai_approve_timeout']}с)")

    deadline = time.time() + cfg["ai_approve_timeout"]
    while time.time() < deadline:
        if keyboard.is_pressed(cfg["hotkey_approve"]):
            save_feedback(player_msg, reply, True)
            return reply, True
        if keyboard.is_pressed(cfg["hotkey_reject"]):
            save_feedback(player_msg, reply, False)
            return reply, False
        time.sleep(0.05)

    save_feedback(player_msg, reply, True)
    return reply, True

def player_seems_positive(reply):
    negative = ['no','nah','nope','go away','leave','stop',
                'not interested','piss off','f off','reported']
    result = not any(w in reply.lower() for w in negative)
    if not result:
        log(f"Негативный ответ: '{reply}'", 'WARN')
    return result

# ════════════════════════════════════════════════════════════
#  ЧЕЛОВЕЧНОЕ ПРИВЕТСТВИЕ ПО НИКУ
# ════════════════════════════════════════════════════════════
def human_greet_name(nick):
    """
    Делает человечное приветствие из ника.
    Берёт самую длинную букво-часть ника (без цифр и спецсимволов).

    Примеры:
      'TonkaT1iI'  → 'hey Tonka'   (Tonka — самая длинная часть)
      'JDAOD1231'  → 'yo JDAOD'
      'NiceGadod'  → 'hi Gadod'    (CamelCase: Nice, Gadod → берём длиннейший)
      'EscanorI'   → 'hey Escanor'
    """
    greetings = ['hey', 'yo', 'hi', 'heyy', 'oi', 'sup']

    # Убираем цифры и спецсимволы, оставляем буквы и пробелы
    clean = re.sub(r'[^A-Za-z ]', '', nick).strip()
    if not clean:
        clean = re.sub(r'[^A-Za-z0-9]', '', nick)  # fallback: только буквы+цифры

    # Разбиваем по CamelCase и пробелам
    split = re.sub(r'([a-z])([A-Z])', r'\1 \2', clean)
    parts = [p for p in re.split(r'\s+', split) if len(p) >= 2]

    if not parts:
        name_part = clean[:12] if clean else nick[:12]
    else:
        # Берём самую длинную часть — скорее всего настоящее имя
        name_part = max(parts, key=len)

    # Капитализируем первую букву — выглядит естественно
    name_part = name_part[0].upper() + name_part[1:].lower()
    name_part = name_part[:12]

    greet = random.choice(greetings)
    return f"{greet} {name_part}"

# ════════════════════════════════════════════════════════════
#  ДИАЛОГ
# ════════════════════════════════════════════════════════════
def run_conversation(player_x, player_y, discord_nick):
    """
    Флоу:
      trade with отправлен
      → приветствие
      → ждём реакцию (trade.png ИЛИ сообщение в чате, каждые 3-5с)
      → если нет реакции → go_home, пропускаем
      → если реакция → Line 1 + Line 2
      (остальной диалог будет в следующей версии)
    """
    log(f"=== Диалог с '{discord_nick}' ===")
    history = []

    def say(n):
        msg = pick(n)
        log(f"[Line {n}] '{msg}'", 'OK')
        send_chat(msg)
        history.append({"role": "assistant", "content": msg})

    # Ответы на вопрос "сколько брюшек нужно?"
    BREW_COUNT_REPLIES = [
        "just a few pots is enough :)",
        "10-20 is more than enough, ty",
        "like 10-15 pots would be great",
        "just a handful lol, like 10-20",
        "not many, 10-20 is plenty ty",
        "a few is fine, like 10-20 pots",
    ]

    def is_asking_how_many(text):
        t = text.lower()
        return any(w in t for w in ['how many', 'how much', 'how many pots',
                                     'many brews', 'much pots', 'how many brews',
                                     'how many would', 'how many do'])

    # ── Приветствие сразу после трейда ──────────────────────
    time.sleep(random.uniform(1.5, 2.5))
    greeting = human_greet_name(discord_nick)
    log(f"Приветствие: '{greeting}'", 'OK')
    send_chat(greeting)
    history.append({"role": "assistant", "content": greeting})

    # ── Ждём реакцию: трейд-окно или сообщение ──────────────
    log("Ждём реакцию (trade.png или сообщение, до 90с)...")
    result = wait_for_trade_or_reply(discord_nick, timeout=90, check_interval=4.0)

    if _stop_event.is_set():
        return

    if result[0] == 'timeout':
        log("Нет реакции на приветствие — возвращаемся на позицию", 'WARN')
        go_to_home_position()
        return

    if result[0] == 'trade_accepted':
        log("Игрок принял трейд!", 'OK')
        human_delay(0.5, 0.8)
        pyautogui.press('escape')
        time.sleep(random.uniform(0.5, 1.0))

    elif result[0] == 'chat':
        reply = result[1]
        history.append({"role": "user", "content": reply})
        log(f"Игрок написал: '{reply}'")

        # Если негативный ответ — вежливо прощаемся
        if not player_seems_positive(reply):
            send_chat(pick_decline())
            go_to_home_position()
            return

    # ── Line 1: просим брюшки ────────────────────────────────
    time.sleep(random.uniform(1.0, 2.0))
    say(1)

    # ── Ждём ответа на Line 1 ────────────────────────────────
    log("Ждём ответа на Line 1 (до 90с)...")
    result = wait_for_trade_or_reply(discord_nick, timeout=90, check_interval=4.0)

    if _stop_event.is_set():
        return

    if result[0] == 'timeout':
        log("Нет ответа на Line 1 — возвращаемся", 'WARN')
        go_to_home_position()
        return

    if result[0] == 'trade_accepted':
        log("Игрок открыл трейд!", 'OK')
        human_delay(0.5, 0.8)
        pyautogui.press('escape')
        time.sleep(random.uniform(0.5, 1.0))

    elif result[0] == 'chat':
        reply = result[1]
        history.append({"role": "user", "content": reply})

        # Спрашивает сколько брюшек нужно?
        if is_asking_how_many(reply):
            brew_reply = random.choice(BREW_COUNT_REPLIES)
            log(f"Отвечаем на вопрос о количестве: '{brew_reply}'", 'OK')
            send_chat(brew_reply)
            history.append({"role": "assistant", "content": brew_reply})
            # Ждём ещё ответа после нашего уточнения
            result2 = wait_for_trade_or_reply(discord_nick, timeout=60, check_interval=4.0)
            if result2[0] == 'timeout' or _stop_event.is_set():
                go_to_home_position()
                return
            if result2[0] == 'trade_accepted':
                human_delay(0.5, 0.8)
                pyautogui.press('escape')
            elif result2[0] == 'chat':
                r2 = result2[1]
                history.append({"role": "user", "content": r2})
                if not player_seems_positive(r2):
                    send_chat(pick_decline())
                    go_to_home_position()
                    return

        elif not player_seems_positive(reply):
            send_chat(pick_decline())
            go_to_home_position()
    time.sleep(random.uniform(0.8, 1.5))
    # ── Line 2: объясняем (забыли рестокнуться) ─────────────
    time.sleep(random.uniform(0.8, 1.5))
    say(2)

    # ── Ждём трейд и даём золото (+25%, кратное 100к) ───────
    log("Ждём трейд от игрока для оплаты...", 'OK')
    trade_success = handle_trade_with_gold(discord_nick)

    if not trade_success:
        log("Трейд не состоялся — возвращаемся", 'WARN')
        go_to_home_position()
        return

    time.sleep(random.uniform(1.5, 2.5))

    # ── Lines 3-8: благодарим, small talk, прощаемся ────────
    log(f"Продолжаем Lines 3-8 с '{discord_nick}'...", 'OK')
    for line_num in range(3, 9):
        time.sleep(random.uniform(2.5, 4.5))
        say(line_num)
        time.sleep(random.uniform(1.0, 2.0))

    time.sleep(random.uniform(1.0, 2.0))

    # ── Добавляем в друзья ──────────────────────────────────
    log(f"Добавляем '{discord_nick}' в друзья...", 'OK')
    add_friend(player_x, player_y, discord_nick)
    _stats["added"] += 1
    upd_stats()

    log(f"=== Диалог с '{discord_nick}' завершён (Lines 1-8 + трейд) ===", 'OK')
    go_to_home_position()
# ════════════════════════════════════════════════════════════
#  ОБРАБОТКА ОДОБРЕННОГО ИГРОКА
# ════════════════════════════════════════════════════════════
def handle_approved_player(array):
    _stats["found"] += 1
    upd_stats()
    log("★ Loot.png найден!", 'OK')

    discord_nick = read_nick_from_discord_card()
    oi = cfg["osrs_icon"]

    if not discord_nick:
        log("Ник не считан → возвращаемся в игру", 'ERR')
        human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
        pyautogui.click(oi)
        return False

    log("Возвращаемся в OSRS...")
    human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
    human_delay(0.1, 0.3)
    pyautogui.click(oi)
    time.sleep(random.uniform(1.5, 2.0))

    avg_x    = sum(p[0] for p in array) // len(array)
    avg_y    = sum(p[1] for p in array) // len(array)
    player_x = avg_x
    player_y = avg_y + 30
    log(f"Координаты игрока: ({player_x},{player_y})")

    result = check_player(player_x, player_y, discord_nick)

    if result == 'wrong_player':
        _stats["wrong"] += 1
        upd_stats()
        return True
    if result == 'ironman':
        log("Айронмен — пропускаем", 'WARN')
        return False
    if result == 'trade_failed':
        log("Трейд не открылся (промах) — пропускаем без смены мира", 'WARN')
        return False

    time.sleep(random.uniform(1.0, 2.0))
    run_conversation(player_x, player_y, discord_nick)
    go_to_home_position()
    return False

# ════════════════════════════════════════════════════════════
#  ГЛАВНЫЙ ЦИКЛ
# ════════════════════════════════════════════════════════════
def bot_loop():
    global bot_running
    _stop_event.clear()
    load_feedback()
    log("=== БОТ ЗАПУЩЕН ===", 'OK')
    log(f"Tesseract: {cfg['tesseract_path']}")
    # Автоопределение своего ника при старте
    my_nick = get_my_nickname()
    if my_nick:
        log(f"Мой ник: '{my_nick}'", 'OK')
    else:
        log("Мой ник не определён — укажи в настройках или дай боту прочитать чат", 'WARN')
    log(f"TESSDATA_PREFIX: {os.environ.get('TESSDATA_PREFIX','не задан')}")
    log(f"context_menu_region: {cfg['context_menu_region']}")

    oi = cfg["osrs_icon"]
    br = cfg["minimap_br"]

    pyautogui.rightClick(br[0], br[1])
    time.sleep(1)
    go_to_home_position()

    processed = []

    while not _stop_event.is_set():
        if keyboard.is_pressed(cfg["hotkey_stop"]):
            log("Стоп хоткей", 'WARN')
            break

        pixels = find_red_pixels()
        arrays = create_arrays(pixels)
        log(f"Групп игроков: {len(arrays)}")

        if not arrays or len(arrays) > cfg["max_players"]:
            human_delay(0.5, 1.2)
            pyautogui.press('right', presses=2)
            _stats["worlds"] += 1
            upd_stats()
            log("Смена мира...")
            processed = []
            _interruptible_sleep(random.uniform(cfg["world_switch_min"],
                                                cfg["world_switch_max"]))
            continue

        random.shuffle(arrays)

        for array in arrays:
            if _stop_event.is_set():
                break
            if array[0] in processed:
                continue

            log(f"--- Группа {array[0]} ---")

            # Шаг 1: правый клик по игроку на миникарте (игра сворачивается)
            click_array(array)

            # Шаг 2: возвращаемся в OSRS
            log("Возвращаемся в OSRS для проверки Loot.png...")
            human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
            human_delay(0.1, 0.3)
            pyautogui.click(oi)

            # Шаг 3: ждём пока Discord-бот обработает и покажет Loot.png
            wait_t = random.uniform(2.7, 3.3)
            log(f"Ждём {wait_t:.1f}с (Discord проверяет ник)...")
            time.sleep(wait_t)

            # Ищем Loot.png на всём экране без ограничений
            loot = None
            try:
                loot = pyautogui.locateOnScreen(cfg["img_loot"], confidence=0.95)
                if loot:
                    log(f"Loot.png найден на {loot}", 'OK')
            except Exception as e:
                dbg(f"locateOnScreen Loot.png: {e}")

            if loot:
                need_switch = handle_approved_player(array)
                if need_switch:
                    processed = []
                    break
            else:
                log("Не одобрен")
                human_delay(0.15, 0.3)
                human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
                pyautogui.click(oi)
                human_delay(0.1, 0.2)
                pyautogui.rightClick(br[0]+random.randint(-5,5),
                                     br[1]+random.randint(-5,5))

            processed.append(array[0])

        if not _stop_event.is_set():
            human_delay(0.5, 1.0)
            pyautogui.press('right', presses=2)
            _stats["worlds"] += 1
            upd_stats()
            log("Смена мира (обход завершён)")
            processed = []
            _interruptible_sleep(random.uniform(cfg["world_switch_min"],
                                                cfg["world_switch_max"]))

    bot_running = False
    log("=== БОТ ОСТАНОВЛЕН ===", 'WARN')


def _interruptible_sleep(seconds):
    """Sleep разбитый на 0.5с — прерывается по _stop_event."""
    steps = int(seconds / 0.5)
    for _ in range(steps):
        if _stop_event.is_set():
            return
        time.sleep(0.5)
    remaining = seconds - steps * 0.5
    if remaining > 0 and not _stop_event.is_set():
        time.sleep(remaining)


def start_bot():
    global bot_running
    if bot_running:
        return
    bot_running = True
    threading.Thread(target=bot_loop, daemon=True).start()

def stop_bot():
    global bot_running
    _stop_event.set()
    bot_running = False
    log("Команда остановки отправлена...", 'WARN')


if __name__ == '__main__':
    load_config()
    gui.set_callbacks(start_bot, stop_bot, lambda: bot_running)
    app = gui.RecruitApp()
    app.mainloop()

"""
recruit_main.py — основной файл бота.
Запускать: python recruit_main.py

Зависимости:
    pip install pyautogui pytesseract keyboard pillow anthropic
    + Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki
"""

# ════ Стандартные импорты ════════════════════════════════════
import os, sys, time, math, random, re, json, threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from PIL import Image
import PIL.ImageOps
import pyautogui
import pytesseract
import keyboard
from anthropic import Anthropic

# ════ Наши модули ════════════════════════════════════════════
from recruit_config import cfg, load_config, save_config, _apply_tesseract
from recruit_lines  import pick, pick_decline

pyautogui.FAILSAFE = False

# ════════════════════════════════════════════════════════════
#  ПАПКА ОТЛАДОЧНЫХ СКРИНШОТОВ
# ════════════════════════════════════════════════════════════
DEBUG_DIR = 'debug'
os.makedirs(DEBUG_DIR, exist_ok=True)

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
    log(f"Feedback: загружено {len(feedback_log)} записей")

def save_feedback(player_msg, ai_reply, approved):
    feedback_log.append({
        "player_msg": player_msg,
        "ai_reply":   ai_reply,
        "approved":   approved,
        "timestamp":  time.strftime('%Y-%m-%d %H:%M:%S'),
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
        ctx += "\nExamples of BAD replies (avoid these):\n"
        for f in bad:
            ctx += f'  Player: "{f["player_msg"]}" → You (wrong): "{f["ai_reply"]}"\n'
    return ctx

# ════════════════════════════════════════════════════════════
#  LOG
# ════════════════════════════════════════════════════════════
_log_widget   = None
_stats_widget = None

_stats = {
    "found":    0,
    "ironman":  0,
    "added":    0,
    "wrong":    0,
    "worlds":   0,
}

def log(msg, level='INFO'):
    ts   = time.strftime('%H:%M:%S')
    full = f"[{ts}] [{level}] {msg}"
    print(full)
    if _log_widget:
        try:
            _log_widget.configure(state='normal')
            # Цвет по уровню
            tag = {'INFO': 'info', 'OK': 'ok', 'WARN': 'warn',
                   'ERR': 'err', 'DEBUG': 'dbg'}.get(level, 'info')
            _log_widget.insert(tk.END, full + '\n', tag)
            _log_widget.see(tk.END)
            _log_widget.configure(state='disabled')
        except Exception:
            pass

def dbg(msg):
    if cfg.get("debug_verbose"):
        log(msg, 'DEBUG')

def update_stats_widget():
    if _stats_widget:
        try:
            txt = (f"Найдено: {_stats['found']}  |  "
                   f"Добавлено: {_stats['added']}  |  "
                   f"Айронменов: {_stats['ironman']}  |  "
                   f"Не тот: {_stats['wrong']}  |  "
                   f"Миров сменено: {_stats['worlds']}")
            _stats_widget.set(txt)
        except Exception:
            pass

# ════════════════════════════════════════════════════════════
#  ANTHROPIC
# ════════════════════════════════════════════════════════════
client = Anthropic()

SYSTEM_PROMPT = """You are a friendly OSRS player having a casual in-game chat.
You're following a loose script: you asked to buy brews, they agreed/declined, you're chatting about RNG and raids.
Your style: very casual, short sentences, OSRS slang (gl, gz, lmao, ngl, hmu, tbh, lol), friendly and natural.
Keep replies SHORT — max 80 characters (OSRS chat limit).
Reply ONLY with the message text, nothing else.
Never sound like a bot. Match the vibe of the player's message."""

# ════════════════════════════════════════════════════════════
#  ЧЕЛОВЕКОПОДОБНЫЕ ХЕЛПЕРЫ
# ════════════════════════════════════════════════════════════
def human_delay(mn=0.2, mx=0.6):
    t = random.uniform(mn, mx)
    dbg(f"Задержка {t:.2f}с")
    time.sleep(t)

def human_move(x, y, duration=None):
    if duration is None:
        duration = random.uniform(0.2, 0.5)
    tx = x + random.randint(-3, 3)
    ty = y + random.randint(-3, 3)
    dbg(f"Движение → ({tx},{ty}) за {duration:.2f}с")
    pyautogui.moveTo(tx, ty, duration=duration, tween=pyautogui.easeOutQuad)

def human_click_btn(button='right', clicks=1):
    interval = random.uniform(0.08, 0.2) if clicks == 2 else 0.1
    dbg(f"Клик {button} x{clicks}")
    for _ in range(clicks):
        pyautogui.click(button=button)
        if clicks > 1:
            time.sleep(interval)

def human_click(x, y, button='left'):
    human_move(x, y)
    human_delay(0.05, 0.15)
    dbg(f"Клик {button} на ({x},{y})")
    pyautogui.click(button=button)

def human_type(text, wpm_range=(50, 80)):
    dbg(f"Печатаем: '{text}'")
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
def screenshot_region(x, y, w, h):
    dbg(f"Скриншот региона ({x},{y},{w},{h})")
    return pyautogui.screenshot(region=(x, y, w, h))

def save_debug_img(img, name):
    """Сохраняет изображение в папку debug/ если включён debug_screenshots."""
    if cfg.get("debug_screenshots"):
        ts   = time.strftime('%H%M%S')
        path = os.path.join(DEBUG_DIR, f"{ts}_{name}.png")
        img.save(path)
        dbg(f"Debug скриншот сохранён: {path}")

def ocr_image(img, scale=3, config='--psm 6'):
    img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    return pytesseract.image_to_string(img, config=config)

def normalize_name(name):
    return re.sub(r'[^a-z0-9 _-]', '', name.lower().strip())

def names_match(a, b, threshold=None):
    if threshold is None:
        threshold = cfg.get("nick_match_threshold", 0.75)

    def clean(s):
        s = normalize_name(s)
        s = s.replace('|','l').replace('0','o').replace('1','l').replace(' ','')
        return s

    ca, cb = clean(a), clean(b)
    dbg(f"Сравнение ников clean: '{ca}' vs '{cb}'")

    if not ca or not cb:
        log("Один из ников пустой после нормализации", 'WARN')
        return False
    if ca == cb or ca in cb or cb in ca:
        log(f"Ники совпали точно: '{a}' ~ '{b}'", 'OK')
        return True
    longer  = ca if len(ca) >= len(cb) else cb
    shorter = cb if len(ca) >= len(cb) else ca
    ratio   = sum(1 for c in shorter if c in longer) / len(longer)
    log(f"Сходство ников '{a}' ~ '{b}': {ratio:.0%} (порог {threshold:.0%})")
    return ratio >= threshold

# ════════════════════════════════════════════════════════════
#  OCR DISCORD-КАРТОЧКИ — ищем "Falcon Scout" → ник ниже
# ════════════════════════════════════════════════════════════
def read_nick_from_discord_card():
    """
    1. OCR всего экрана
    2. Ищет слова 'falcon' и 'scout' рядом
    3. Берёт Y-координату этой строки
    4. OCR область НИЖЕ (следующая строка = ник игрока)
    """
    log("Читаем ник из Discord-карточки...", 'DEBUG')
    screen_w, screen_h = pyautogui.size()

    full_img = screenshot_region(0, 0, screen_w, screen_h)
    save_debug_img(full_img, "full_screen")

    scale = 2
    big   = full_img.resize((full_img.width * scale, full_img.height * scale), Image.LANCZOS)

    dbg("OCR полного экрана для поиска 'Falcon Scout'...")
    data = pytesseract.image_to_data(
        big,
        output_type=pytesseract.Output.DICT,
        config='--psm 11 -l eng',
    )

    words   = data['text']
    lefts   = data['left']
    tops    = data['top']
    widths  = data['width']
    heights = data['height']

    # Лог всех слов для отладки
    if cfg.get("debug_verbose"):
        found_words = [w for w in words if w.strip()]
        dbg(f"OCR слова на экране: {found_words[:40]}")

    # Ищем "Falcon Scout" (могут быть рядом или слиплись)
    falcon_idx = None
    falcon_y   = None
    row_h      = None

    for i in range(len(words)):
        w = words[i].lower().strip()
        w_next = words[i+1].lower().strip() if i+1 < len(words) else ''

        # Вариант 1: два слова рядом
        if 'falcon' in w and 'scout' in w_next:
            falcon_idx = i
            falcon_y   = tops[i]
            row_h      = heights[i]
            log(f"Нашли 'Falcon Scout' (2 слова) на scaled y={falcon_y}", 'OK')
            break

        # Вариант 2: одно слипшееся слово
        if 'falcon' in w and 'scout' in w:
            falcon_idx = i
            falcon_y   = tops[i]
            row_h      = heights[i]
            log(f"Нашли 'FalconScout' (слиплось) на scaled y={falcon_y}", 'OK')
            break

        # Вариант 3: просто "falcon" (scout может не распознаться)
        if w == 'falcon':
            falcon_idx = i
            falcon_y   = tops[i]
            row_h      = heights[i]
            log(f"Нашли 'Falcon' (одно слово) на scaled y={falcon_y}", 'WARN')
            break

    if falcon_y is None:
        log("'Falcon Scout' не найден на экране", 'ERR')
        return None

    # Ник находится НИЖЕ строки с Falcon Scout
    # В карточке между строками ~4-6px (scaled)
    nick_top_s    = falcon_y + row_h + 4
    nick_height_s = max(row_h + 10, 32)

    # Расширенная область: от falcon_x минус небольшой отступ, ширина 500px
    nick_left_s   = max(0, lefts[falcon_idx] - 10)
    nick_width_s  = 500  # +200px от прежних 300

    # Переводим в реальные координаты
    nick_x = nick_left_s  // scale
    nick_y = nick_top_s   // scale
    nick_w = nick_width_s // scale
    nick_h = nick_height_s// scale

    log(f"Область ника: x={nick_x} y={nick_y} w={nick_w} h={nick_h}")

    nick_img = screenshot_region(nick_x, nick_y, nick_w, nick_h)
    save_debug_img(nick_img, "nick_region_raw")

    # Увеличиваем и инвертируем (синий текст на тёмном фоне)
    nick_big  = nick_img.resize((nick_img.width * 4, nick_img.height * 4), Image.LANCZOS)
    nick_gray = nick_big.convert('L')
    nick_inv  = PIL.ImageOps.invert(nick_gray)
    save_debug_img(nick_inv, "nick_region_processed")

    raw = pytesseract.image_to_string(
        nick_inv,
        config=(
            '--psm 7 -l eng '
            '-c tessedit_char_whitelist='
            'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_- '
        )
    ).strip()

    dbg(f"OCR raw ника: '{raw}'")
    lines = [l.strip() for l in raw.splitlines() if l.strip()]

    if lines:
        nick = lines[0]
        log(f"Discord ник: '{nick}'", 'OK')
        return nick

    log("Ник не считан под 'Falcon Scout'", 'ERR')
    return None

# ════════════════════════════════════════════════════════════
#  ПОИСК ИГРОКОВ НА МИНИКАРТЕ
# ════════════════════════════════════════════════════════════
def is_red_pixel(pixel):
    return pixel[0] < 5 and pixel[1] > 190 and pixel[2] > 190

def find_red_pixels():
    tl = cfg["minimap_tl"]
    br = cfg["minimap_br"]
    dbg(f"Поиск красных пикселей в области ({tl})→({br})")
    shot = pyautogui.screenshot()
    data = shot.load()
    pixels = []
    for x in range(tl[0], br[0] + 1):
        for y in range(tl[1], br[1] + 1):
            if is_red_pixel(data[x, y]):
                pixels.append((x, y))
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
    dbg(f"Групп сформировано: {len(arrays)}")
    return arrays

def click_array(array):
    """Клик по игроку — игра сворачивается после двойного клика по нику."""
    if not array:
        return
    avg_x = sum(p[0] for p in array) // len(array)
    avg_y = sum(p[1] for p in array) // len(array)
    tx    = avg_x + random.randint(-5, 5)
    ty    = avg_y + 30 + random.randint(-3, 3)
    log(f"Клик по игроку на ({tx},{ty})")
    human_move(tx, ty)
    human_delay(0.05, 0.2)
    human_click_btn(button='right', clicks=1)
    human_delay(0.01, 0.2)
    human_click_btn(button='right', clicks=1)
    if random.random() < 0.2:
        human_click_btn(button='right', clicks=1)
    time.sleep(random.uniform(3.5, 4.5))

# ════════════════════════════════════════════════════════════
#  OCR КОНТЕКСТ-МЕНЮ OSRS
# ════════════════════════════════════════════════════════════
def find_option_in_menu_ocr(keyword1, keyword2=None):
    screen_w, screen_h = pyautogui.size()
    img  = screenshot_region(0, 0, screen_w, screen_h)
    data = pytesseract.image_to_data(
        img.resize((img.width * 2, img.height * 2), Image.LANCZOS),
        output_type=pytesseract.Output.DICT,
        config='--psm 11 -l eng',
    )
    words, lefts, tops, widths, heights = (
        data['text'], data['left'], data['top'], data['width'], data['height']
    )
    window = 2 if keyword2 else 1
    for i in range(len(words) - window + 1):
        chunk = ' '.join(words[i:i+window]).lower()
        if keyword1 in chunk and (not keyword2 or keyword2 in chunk):
            cx = (lefts[i] + widths[i] // 2) // 2
            cy = (tops[i]  + heights[i] // 2) // 2
            dbg(f"Нашли '{keyword1} {keyword2}' на ({cx},{cy})")
            return cx, cy
    log(f"'{keyword1} {keyword2}' не найдено в меню", 'WARN')
    return None, None

def find_trade_in_menu_ocr():
    """Возвращает (x, y, osrs_name) строки 'Trade with X'."""
    log("Ищем 'Trade with X' в меню OSRS...")
    screen_w, screen_h = pyautogui.size()
    img  = screenshot_region(0, 0, screen_w, screen_h)
    save_debug_img(img, "context_menu")

    data = pytesseract.image_to_data(
        img.resize((img.width * 2, img.height * 2), Image.LANCZOS),
        output_type=pytesseract.Output.DICT,
        config='--psm 11 -l eng',
    )
    words, lefts, tops, widths, heights = (
        data['text'], data['left'], data['top'], data['width'], data['height']
    )

    if cfg.get("debug_verbose"):
        dbg(f"Слова в меню: {[w for w in words if w.strip()][:30]}")

    for i in range(len(words) - 2):
        chunk = ' '.join(words[i:i+5]).lower()
        if 'trade' in chunk and 'with' in chunk:
            sub = words[i:i+6]
            try:
                wi       = next(j for j, w in enumerate(sub) if 'with' in w.lower())
                osrs_name = ' '.join(sub[wi+1:]).strip()
            except StopIteration:
                osrs_name = ''
            cx = (lefts[i] + widths[i] // 2) // 2
            cy = (tops[i]  + heights[i] // 2) // 2
            log(f"OSRS меню: 'Trade with {osrs_name}' на ({cx},{cy})", 'OK')
            return cx, cy, osrs_name

    log("'Trade with' не найдено в меню OSRS", 'WARN')
    return None, None, None

# ════════════════════════════════════════════════════════════
#  ТРЕЙД + СРАВНЕНИЕ НИКОВ
# ════════════════════════════════════════════════════════════
def check_ironman_and_nick(player_x, player_y, discord_nick):
    """
    Возвращает: 'ok' | 'ironman' | 'wrong_player'
    """
    log(f"Правый клик по игроку ({player_x},{player_y}) для проверки трейда...")
    human_move(player_x, player_y)
    human_delay(0.2, 0.4)
    pyautogui.click(button='right')
    human_delay(0.5, 0.8)

    tx, ty, osrs_name = find_trade_in_menu_ocr()

    if tx is None:
        log("'Trade with' не найдено → пропускаем", 'WARN')
        pyautogui.press('escape')
        return 'ironman'

    if not names_match(osrs_name, discord_nick):
        log(f"Ники НЕ совпали: Discord='{discord_nick}' OSRS='{osrs_name}' → смена мира", 'WARN')
        pyautogui.press('escape')
        return 'wrong_player'

    log(f"Ники совпали! Кликаем Trade...", 'OK')
    human_move(tx, ty)
    human_delay(0.1, 0.25)
    pyautogui.click()
    time.sleep(random.uniform(1.5, 2.5))

    img  = screenshot_region(0, 0, *pyautogui.size())
    text = ocr_image(img).lower()
    dbg(f"OCR трейд-экрана: '{text[:100]}'")

    if 'trade' in text and ('offer' in text or 'waiting' in text):
        log("Трейд открылся — не айронмен!", 'OK')
        human_delay(0.6, 1.2)
        pyautogui.press('escape')
        return 'ok'

    log("Трейд-экран не найден → айронмен", 'WARN')
    return 'ironman'

# ════════════════════════════════════════════════════════════
#  ДОБАВЛЕНИЕ В ДРУЗЬЯ
# ════════════════════════════════════════════════════════════
def add_friend(player_x, player_y, discord_nick):
    log(f"Добавляем {discord_nick} в друзья...")
    human_move(player_x, player_y)
    human_delay(0.2, 0.4)
    pyautogui.click(button='right')
    human_delay(0.5, 0.8)

    cx, cy = find_option_in_menu_ocr('add', 'friend')
    if cx is None:
        pyautogui.press('escape')
        log("'Add friend' не найдено в меню", 'ERR')
        return False

    log(f"Нашли 'Add friend' на ({cx},{cy}), кликаем...")
    human_move(cx, cy)
    human_delay(0.1, 0.25)
    pyautogui.click()
    time.sleep(random.uniform(1.0, 2.0))

    # Проверка зелёного ника
    try:
        sw, sh = pyautogui.size()
        img  = screenshot_region(0, 0, sw // 2, sh)
        data = img.load()
        green = 0
        for x in range(img.width):
            for y in range(img.height):
                r, g, b = data[x, y][:3]
                if g > 150 and g > r * 1.5 and g > b * 1.5:
                    green += 1
        added = green > 15
        dbg(f"Зелёных пикселей: {green}")
    except Exception as e:
        log(f"Ошибка проверки зелёного ника: {e}", 'ERR')
        added = False

    if added:
        log(f"✓ {discord_nick} добавлен в друзья!", 'OK')
        _stats["added"] += 1
        update_stats_widget()
    else:
        log("Зелёный ник не найден, но клик был выполнен", 'WARN')
    return added

# ════════════════════════════════════════════════════════════
#  ИИ
# ════════════════════════════════════════════════════════════
def ai_reply_with_approval(player_msg, history):
    system = SYSTEM_PROMPT + build_feedback_context()
    log("Генерируем ответ через ИИ...")
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=60,
            system=system,
            messages=history,
        )
        reply = response.content[0].text.strip()[:80]
    except Exception as e:
        log(f"Ошибка API Claude: {e}", 'ERR')
        return None, False

    log(f"ИИ предлагает: '{reply}'")
    log(f"{cfg['hotkey_approve']} = отправить  |  {cfg['hotkey_reject']} = пропустить  ({cfg['ai_approve_timeout']}с)")

    deadline = time.time() + cfg["ai_approve_timeout"]
    while time.time() < deadline:
        if keyboard.is_pressed(cfg["hotkey_approve"]):
            save_feedback(player_msg, reply, True)
            log("ИИ ответ одобрен", 'OK')
            return reply, True
        if keyboard.is_pressed(cfg["hotkey_reject"]):
            save_feedback(player_msg, reply, False)
            log("ИИ ответ отклонён", 'WARN')
            return reply, False
        time.sleep(0.05)

    log("Таймаут — авто-отправка ИИ ответа")
    save_feedback(player_msg, reply, True)
    return reply, True

def player_seems_positive(reply):
    negative = ['no', 'nah', 'nope', 'go away', 'leave', 'stop',
                'not interested', 'piss off', 'f off', 'reported']
    result = not any(w in reply.lower() for w in negative)
    if not result:
        log(f"Игрок кажется негативным: '{reply}'", 'WARN')
    return result

# ════════════════════════════════════════════════════════════
#  ЧАТ OCR
# ════════════════════════════════════════════════════════════
def read_chat():
    cr  = cfg["chat_region"]
    img = screenshot_region(*cr)
    txt = ocr_image(img, scale=3)
    lines = [l.strip() for l in txt.splitlines() if l.strip()]
    dbg(f"Чат OCR ({len(lines)} строк): {lines[:5]}")
    return lines

def get_player_reply(player_name, wait_sec=None, check_interval=2.5):
    if wait_sec is None:
        wait_sec = cfg["reply_timeout"]
    norm_name  = normalize_name(player_name)
    deadline   = time.time() + wait_sec
    last_lines = set(read_chat())
    log(f"Ждём ответа от '{player_name}' ({wait_sec}с)...")
    while time.time() < deadline:
        if keyboard.is_pressed(cfg["hotkey_stop"]):
            return None
        time.sleep(check_interval)
        current = read_chat()
        for line in current:
            if line in last_lines:
                continue
            if norm_name in normalize_name(line) and ':' in line:
                reply = line.split(':', 1)[-1].strip()
                if reply:
                    log(f"Ответ игрока: '{reply}'", 'OK')
                    return reply
        last_lines = set(current)
    log("Игрок не ответил", 'WARN')
    return None

# ════════════════════════════════════════════════════════════
#  ДИАЛОГ
# ════════════════════════════════════════════════════════════
def run_conversation(player_x, player_y, discord_nick):
    log(f"=== Начинаем диалог с '{discord_nick}' ===")
    history = []

    def say(line_num):
        msg = pick(line_num)
        log(f"[Line {line_num}] → '{msg}'", 'OK')
        send_chat(msg)
        history.append({"role": "assistant", "content": msg})

    def wait_reply(sec=None):
        reply = get_player_reply(discord_nick, wait_sec=sec)
        if reply:
            history.append({"role": "user", "content": reply})
        return reply

    def handle_unexpected(reply):
        log(f"Нестандартный ответ: '{reply}' → передаём ИИ")
        if not player_seems_positive(reply):
            send_chat(pick_decline())
            return False
        ai_msg, approved = ai_reply_with_approval(reply, history)
        if ai_msg and approved:
            send_chat(ai_msg)
            history.append({"role": "assistant", "content": ai_msg})
        return True

    # Line 1 — просим брюшки
    say(1)
    reply = wait_reply()
    if not reply:
        log("Line 1: нет ответа, выходим из диалога", 'WARN')
        return
    positive = any(w in reply.lower() for w in
                   ['sure','yeah','ok','yep','yes','ofc','no prob','of course'])
    log(f"Line 1 ответ позитивный: {positive}")
    if not positive:
        if not handle_unexpected(reply):
            return
        reply = wait_reply(20)
        if not reply:
            return

    # Line 2 — объясняем
    time.sleep(random.uniform(0.5, 1.5))
    say(2)
    reply = wait_reply()
    if not reply:
        return

    # Line 3 — благодарим
    say(3)

    # Line 4 — спрашиваем про рнг
    time.sleep(random.uniform(1.0, 2.5))
    say(4)
    reply = wait_reply()
    if not reply:
        return
    on_topic = any(w in reply.lower() for w in
                   ['drop','luck','rng','dry','spooned','spoon','yeah','nah','lol','nothing','purp','pet'])
    log(f"Line 4 ответ по теме: {on_topic}")
    if not on_topic:
        if not handle_unexpected(reply):
            return

    # Line 5 — про себя
    time.sleep(random.uniform(1.0, 2.0))
    say(5)
    reply = wait_reply()
    if reply and not player_seems_positive(reply):
        handle_unexpected(reply)
        return

    # Line 6 — уходим помогать айронам
    time.sleep(random.uniform(0.8, 2.0))
    say(6)

    # Добавляем в друзья между Line 6 и Line 7
    time.sleep(random.uniform(0.5, 1.2))
    add_friend(player_x, player_y, discord_nick)

    # Line 7 — говорим что добавили
    time.sleep(random.uniform(0.5, 1.5))
    say(7)

    # Line 8 — прощаемся
    time.sleep(random.uniform(1.0, 2.5))
    say(8)

    log(f"=== Диалог с '{discord_nick}' завершён ===", 'OK')

# ════════════════════════════════════════════════════════════
#  ОБРАБОТКА ОДОБРЕННОГО ИГРОКА
# ════════════════════════════════════════════════════════════
def handle_approved_player(array):
    """Возвращает True если нужна немедленная смена мира."""
    _stats["found"] += 1
    update_stats_widget()
    log("★ Loot.png найден — игрок одобрен!", 'OK')

    # Читаем ник из Discord (игра сейчас свёрнута)
    discord_nick = read_nick_from_discord_card()

    oi = cfg["osrs_icon"]

    if not discord_nick:
        log("Ник не считан → возвращаемся в игру и пропускаем", 'ERR')
        human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
        human_delay(0.1, 0.3)
        pyautogui.click(oi)
        return False

    # Возвращаемся в OSRS
    log("Возвращаемся в OSRS...")
    human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
    human_delay(0.1, 0.3)
    pyautogui.click(oi)
    time.sleep(random.uniform(1.5, 2.0))

    # Координаты игрока из миникарты
    avg_x    = sum(p[0] for p in array) // len(array)
    avg_y    = sum(p[1] for p in array) // len(array)
    player_x = avg_x
    player_y = avg_y + 30
    log(f"Координаты игрока: ({player_x},{player_y})")

    result = check_ironman_and_nick(player_x, player_y, discord_nick)

    if result == 'wrong_player':
        _stats["wrong"] += 1
        update_stats_widget()
        return True   # нужна смена мира

    if result == 'ironman':
        _stats["ironman"] += 1
        update_stats_widget()
        log("Айронмен — пропускаем", 'WARN')
        return False

    # Всё ок — диалог
    time.sleep(random.uniform(1.0, 2.0))
    run_conversation(player_x, player_y, discord_nick)
    return False

# ════════════════════════════════════════════════════════════
#  ГЛАВНЫЙ ЦИКЛ БОТА
# ════════════════════════════════════════════════════════════
bot_running = False

def bot_loop():
    global bot_running
    load_feedback()
    log("=== БОТ ЗАПУЩЕН ===", 'OK')
    log(f"Tesseract: {cfg['tesseract_path']}")
    log(f"TESSDATA_PREFIX: {os.environ.get('TESSDATA_PREFIX','не задан')}")

    oi = cfg["osrs_icon"]
    br = cfg["minimap_br"]

    pyautogui.rightClick(br[0], br[1])
    pyautogui.screenshot()
    time.sleep(1)

    processed_positions = []

    while bot_running:
        if keyboard.is_pressed(cfg["hotkey_stop"]):
            log("Остановлено хоткеем", 'WARN')
            bot_running = False
            break

        red_pixels = find_red_pixels()
        arrays     = create_arrays(red_pixels)
        log(f"Групп игроков: {len(arrays)}")

        if not arrays or len(arrays) > cfg["max_players"]:
            human_delay(0.5, 1.2)
            pyautogui.press('right', presses=2)
            _stats["worlds"] += 1
            update_stats_widget()
            log("Смена мира...")
            processed_positions = []
            time.sleep(random.uniform(cfg["world_switch_min"], cfg["world_switch_max"]))
            continue

        random.shuffle(arrays)
        need_world_switch = False

        for array in arrays:
            if not bot_running:
                return
            if array[0] in processed_positions:
                dbg(f"Позиция {array[0]} уже обработана, пропуск")
                continue

            log(f"--- Обрабатываем группу {array[0]} ---")

            # Кликаем по игроку (игра сворачивается)
            click_array(array)

            # Возвращаемся в игру для проверки Loot.png
            log("Возвращаемся в OSRS для проверки Loot.png...")
            human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
            human_delay(0.1, 0.3)
            pyautogui.click(oi)

            wait_t = random.uniform(2.7, 3.3)
            log(f"Ждём {wait_t:.1f}с перед проверкой Loot.png...")
            time.sleep(wait_t)

            loot = None
            try:
                loot = pyautogui.locateOnScreen(
                    cfg["img_loot"],
                    confidence=cfg["loot_confidence"]
                )
                if loot:
                    log(f"Loot.png найден на {loot}", 'OK')
            except Exception as e:
                dbg(f"locateOnScreen ошибка: {e}")

            if loot:
                need_switch = handle_approved_player(array)
                if need_switch:
                    need_world_switch = True
                    processed_positions = []
                    break
            else:
                log("Игрок не одобрен (Loot.png не найден)")
                human_delay(0.15, 0.3)
                human_move(oi[0] + random.randint(-3,3), oi[1] + random.randint(-3,3))
                pyautogui.click(oi)
                human_delay(0.1, 0.2)
                pyautogui.rightClick(
                    br[0] + random.randint(-5,5),
                    br[1] + random.randint(-5,5)
                )

            processed_positions.append(array[0])

        human_delay(0.5, 1.0)
        pyautogui.press('right', presses=2)
        _stats["worlds"] += 1
        update_stats_widget()
        log("Смена мира (обход завершён)")
        processed_positions = []
        time.sleep(random.uniform(cfg["world_switch_min"], cfg["world_switch_max"]))

    log("=== БОТ ОСТАНОВЛЕН ===", 'WARN')

# ════════════════════════════════════════════════════════════
#  GUI
# ════════════════════════════════════════════════════════════
class RecruitApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OSRS Recruit Bot")
        self.geometry("860x640")
        self.resizable(True, True)
        self.configure(bg="#0d0d1a")
        self._build_styles()
        self._build_ui()

    def _build_styles(self):
        s = ttk.Style(self)
        s.theme_use('clam')
        BG, BG2, ACC, FG, RED = "#0d0d1a", "#13132b", "#1a3a6b", "#d0d8e8", "#c0392b"
        s.configure('TNotebook',         background=BG,  borderwidth=0)
        s.configure('TNotebook.Tab',     background=BG2, foreground=FG,
                    padding=[14,6], font=('Consolas',10,'bold'))
        s.map('TNotebook.Tab',
              background=[('selected','#1a3a6b')],
              foreground=[('selected','#ffffff')])
        s.configure('TFrame',            background=BG)
        s.configure('TLabel',            background=BG,  foreground=FG, font=('Consolas',10))
        s.configure('TLabelframe',       background=BG2, foreground=FG, font=('Consolas',9,'bold'))
        s.configure('TLabelframe.Label', background=BG2, foreground='#5af')
        s.configure('TEntry',            fieldbackground=BG2, foreground=FG,
                    insertcolor=FG, font=('Consolas',10))
        s.configure('TButton',           background=ACC, foreground=FG,
                    font=('Consolas',10,'bold'), padding=[8,4])
        s.map('TButton',                 background=[('active','#2a5ab0')])
        s.configure('Start.TButton',     background='#1a5c32', foreground='#afffcf')
        s.map('Start.TButton',           background=[('active','#27ae60')])
        s.configure('Stop.TButton',      background='#5c1a1a', foreground='#ffafaf')
        s.map('Stop.TButton',            background=[('active', RED)])
        s.configure('Pick.TButton',      background='#1e3a5f', foreground='#7ec8e3',
                    font=('Consolas',9), padding=[4,2])
        s.map('Pick.TButton',            background=[('active','#2a5a8f')])
        self._c = {'bg':BG,'bg2':BG2,'acc':ACC,'fg':FG,'red':RED}

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill='both', expand=True, padx=6, pady=6)
        self._tab_main = ttk.Frame(nb)
        self._tab_cfg  = ttk.Frame(nb)
        nb.add(self._tab_main, text=' ▶  Главная ')
        nb.add(self._tab_cfg,  text=' ⚙  Настройки ')
        self._build_main()
        self._build_settings()

    # ─── ГЛАВНАЯ ───────────────────────────────────────────
    def _build_main(self):
        global _log_widget, _stats_widget
        c  = self._c
        fr = self._tab_main

        # Кнопки и статус
        top = ttk.Frame(fr)
        top.pack(fill='x', padx=10, pady=(10,4))

        self._start_btn = ttk.Button(top, text="▶ ЗАПУСТИТЬ",
                                     style='Start.TButton', command=self._start)
        self._start_btn.pack(side='left', padx=(0,6))

        self._stop_btn = ttk.Button(top, text="■ ОСТАНОВИТЬ",
                                    style='Stop.TButton', command=self._stop,
                                    state='disabled')
        self._stop_btn.pack(side='left', padx=(0,16))

        ttk.Button(top, text="Очистить лог", command=self._clear_log
                   ).pack(side='left')

        self._status = tk.StringVar(value="● Остановлен")
        tk.Label(top, textvariable=self._status,
                 bg=c['bg'], fg='#888', font=('Consolas',10)
                 ).pack(side='right')

        # Статистика
        self._stats_var = tk.StringVar(value="")
        _stats_widget   = self._stats_var
        tk.Label(fr, textvariable=self._stats_var,
                 bg=c['bg'], fg='#4a8', font=('Consolas',9)
                 ).pack(anchor='w', padx=12)

        # Хоткеи
        hk = (f"  Хоткеи:  {cfg.get('hotkey_stop')} — стоп  |  "
              f"{cfg.get('hotkey_approve')} — одобрить ИИ  |  "
              f"{cfg.get('hotkey_reject')} — отклонить ИИ")
        tk.Label(fr, text=hk, bg=c['bg'], fg='#445',
                 font=('Consolas',8)).pack(anchor='w', padx=12)

        # Лог
        lf = ttk.LabelFrame(fr, text=' Лог ')
        lf.pack(fill='both', expand=True, padx=10, pady=6)

        self._log = scrolledtext.ScrolledText(
            lf, state='disabled', wrap='word',
            bg='#070714', fg='#9be',
            font=('Consolas', 9), relief='flat')
        self._log.pack(fill='both', expand=True, padx=3, pady=3)

        # Цветные теги лога
        self._log.tag_config('info',  foreground='#9be')
        self._log.tag_config('ok',    foreground='#4ec95a')
        self._log.tag_config('warn',  foreground='#e5a040')
        self._log.tag_config('err',   foreground='#e05050')
        self._log.tag_config('dbg',   foreground='#556677')

        _log_widget = self._log

    def _clear_log(self):
        self._log.configure(state='normal')
        self._log.delete('1.0', tk.END)
        self._log.configure(state='disabled')

    def _start(self):
        global bot_running
        if bot_running:
            return
        bot_running = True
        self._start_btn.configure(state='disabled')
        self._stop_btn.configure(state='normal')
        self._status.set("● Работает")
        threading.Thread(target=bot_loop, daemon=True).start()
        self.after(600, self._watch)

    def _stop(self):
        global bot_running
        bot_running = False
        self._start_btn.configure(state='normal')
        self._stop_btn.configure(state='disabled')
        self._status.set("● Остановлен")

    def _watch(self):
        global bot_running
        if not bot_running:
            self._start_btn.configure(state='normal')
            self._stop_btn.configure(state='disabled')
            self._status.set("● Остановлен")
        else:
            self.after(600, self._watch)

    # ─── НАСТРОЙКИ ─────────────────────────────────────────
    def _build_settings(self):
        c  = self._c
        fr = self._tab_cfg

        canvas = tk.Canvas(fr, bg=c['bg'], highlightthickness=0)
        sb     = ttk.Scrollbar(fr, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)

        inner = ttk.Frame(canvas)
        win   = canvas.create_window((0,0), window=inner, anchor='nw')
        inner.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfig(win, width=e.width))
        canvas.bind_all('<MouseWheel>', lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), 'units'))

        self._fields = {}

        def section(t):
            f = ttk.LabelFrame(inner, text=f' {t} ')
            f.pack(fill='x', padx=10, pady=(8,3))
            return f

        def row_frame(parent):
            r = ttk.Frame(parent)
            r.pack(fill='x', padx=8, pady=3)
            return r

        def lbl(parent, text, w=24):
            ttk.Label(parent, text=text+':', width=w).pack(side='left')

        def add_coord(parent, label, key):
            r = row_frame(parent)
            lbl(r, label)
            vx = tk.StringVar(value=str(cfg[key][0]))
            vy = tk.StringVar(value=str(cfg[key][1]))
            ttk.Entry(r, textvariable=vx, width=6).pack(side='left', padx=(0,1))
            tk.Label(r, text=',', bg=c['bg'], fg=c['fg']).pack(side='left')
            ttk.Entry(r, textvariable=vy, width=6).pack(side='left', padx=(1,8))
            ttk.Button(r, text="Кликом", style='Pick.TButton',
                       command=lambda k=key,x=vx,y=vy: self._pick_coord(k,x,y)
                       ).pack(side='left')
            self._fields[key] = ('coord', vx, vy)

        def add_region(parent, label, key):
            r = row_frame(parent)
            lbl(r, label)
            vals = [tk.StringVar(value=str(v)) for v in cfg[key]]
            for v, n in zip(vals, ['x','y','w','h']):
                tk.Label(r, text=n+':', bg=c['bg'], fg='#667',
                         font=('Consolas',9)).pack(side='left')
                ttk.Entry(r, textvariable=v, width=5).pack(side='left', padx=(0,4))
            ttk.Button(r, text="Разметить", style='Pick.TButton',
                       command=lambda k=key,vs=vals: self._pick_region(k,vs)
                       ).pack(side='left', padx=(4,0))
            self._fields[key] = ('region', vals)

        def add_text(parent, label, key, w=38):
            r = row_frame(parent)
            lbl(r, label)
            v = tk.StringVar(value=str(cfg[key]))
            ttk.Entry(r, textvariable=v, width=w).pack(side='left')
            self._fields[key] = ('text', v)

        def add_num(parent, label, key):
            r = row_frame(parent)
            lbl(r, label)
            v = tk.StringVar(value=str(cfg[key]))
            ttk.Entry(r, textvariable=v, width=10).pack(side='left')
            self._fields[key] = ('number', v)

        def add_bool(parent, label, key):
            r = row_frame(parent)
            lbl(r, label)
            v = tk.BooleanVar(value=bool(cfg[key]))
            tk.Checkbutton(r, variable=v, bg=c['bg'], fg=c['fg'],
                           selectcolor=c['bg2'], activebackground=c['bg']
                           ).pack(side='left')
            self._fields[key] = ('bool', v)

        # Tesseract
        s = section("Tesseract")
        add_text(s, "tesseract.exe",      "tesseract_path", w=45)
        add_text(s, "tessdata папка",     "tessdata_dir",   w=45)

        # Координаты
        s = section("Координаты (кнопка 'Кликом' — кликнешь на экране)")
        add_coord(s, "OSRS иконка таскбар",   "osrs_icon")
        add_coord(s, "Поле чата OSRS",        "chat_box")
        add_coord(s, "Миникарта TL",          "minimap_tl")
        add_coord(s, "Миникарта BR",          "minimap_br")

        # Области
        s = section("Области (кнопка 'Разметить' — рисуешь прямоугольник)")
        add_region(s, "Чат OSRS (x,y,w,h)",  "chat_region")

        # Картинки
        s = section("Картинки")
        add_text(s, "loop.png",    "img_loop")
        add_text(s, "Loot.png",    "img_loot")

        # Поведение
        s = section("Поведение")
        add_num(s,  "Макс. групп игроков",     "max_players")
        add_num(s,  "Loot confidence",         "loot_confidence")
        add_num(s,  "Nick match threshold",    "nick_match_threshold")
        add_num(s,  "Смена мира мин (сек)",    "world_switch_min")
        add_num(s,  "Смена мира макс (сек)",   "world_switch_max")
        add_num(s,  "Таймаут ответа (сек)",    "reply_timeout")
        add_num(s,  "Таймаут одобрения ИИ",    "ai_approve_timeout")

        # Хоткеи
        s = section("Хоткеи")
        add_text(s, "Стоп",         "hotkey_stop",    w=8)
        add_text(s, "Одобрить ИИ",  "hotkey_approve", w=8)
        add_text(s, "Отклонить ИИ", "hotkey_reject",  w=8)

        # Отладка
        s = section("Отладка")
        add_bool(s, "Сохранять debug скриншоты", "debug_screenshots")
        add_bool(s, "Подробный лог (DEBUG)",      "debug_verbose")

        # Кнопка сохранить
        ttk.Button(inner, text="💾  Сохранить настройки",
                   command=self._save).pack(pady=14)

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
                    cfg[key] = val[1].get()
                else:
                    cfg[key] = val[1].get()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Поле '{key}': {e}")
                return
        save_config()
        _apply_tesseract()
        messagebox.showinfo("Сохранено", "Настройки сохранены!")
        log("Настройки сохранены", 'OK')

    # ── Выбор координаты кликом ───────────────────────────
    def _pick_coord(self, key, vx, vy):
        self.withdraw()
        log(f"Выберите точку для '{key}' — кликните на экране  (Esc = отмена)")

        ov = tk.Toplevel()
        ov.attributes('-fullscreen', True)
        ov.attributes('-alpha', 0.22)
        ov.attributes('-topmost', True)
        ov.configure(bg='#000033')

        tk.Label(ov,
                 text=f"Кликните для  [ {key} ]   (Esc = отмена)",
                 bg='#000033', fg='#00ffff',
                 font=('Consolas',16,'bold')
                 ).place(relx=0.5, rely=0.04, anchor='center')

        def on_click(e):
            vx.set(str(e.x_root))
            vy.set(str(e.y_root))
            log(f"'{key}' = ({e.x_root}, {e.y_root})", 'OK')
            ov.destroy()
            self.deiconify()

        ov.bind('<Button-1>', on_click)
        ov.bind('<Escape>',   lambda e: [ov.destroy(), self.deiconify()])
        ov.focus_force()

    # ── Разметка области перетаскиванием ─────────────────
    def _pick_region(self, key, vars_list):
        """
        Показывает прозрачный оверлей.
        Пользователь рисует прямоугольник — x,y,w,h записываются.
        """
        self.withdraw()
        log(f"Разметьте область для '{key}' — зажмите и тяните мышкой  (Esc = отмена)")

        ov = tk.Toplevel()
        ov.attributes('-fullscreen', True)
        ov.attributes('-alpha', 0.30)
        ov.attributes('-topmost', True)
        ov.configure(bg='#00001a')

        tk.Label(ov,
                 text=f"Зажмите и нарисуйте область  [ {key} ]   (Esc = отмена)",
                 bg='#00001a', fg='#00ffcc',
                 font=('Consolas',14,'bold')
                 ).place(relx=0.5, rely=0.03, anchor='center')

        canvas = tk.Canvas(ov, bg='#00001a', highlightthickness=0)
        canvas.place(relwidth=1, relheight=1)

        rect_id  = None
        start_xy = {}

        def on_press(e):
            start_xy['x'] = e.x
            start_xy['y'] = e.y

        def on_drag(e):
            nonlocal rect_id
            if rect_id:
                canvas.delete(rect_id)
            rect_id = canvas.create_rectangle(
                start_xy['x'], start_xy['y'], e.x, e.y,
                outline='#00ffcc', width=2, fill='#001a33',
                stipple='gray25'
            )

        def on_release(e):
            x1 = min(start_xy['x'], e.x)
            y1 = min(start_xy['y'], e.y)
            x2 = max(start_xy['x'], e.x)
            y2 = max(start_xy['y'], e.y)
            w  = x2 - x1
            h  = y2 - y1
            vars_list[0].set(str(x1))
            vars_list[1].set(str(y1))
            vars_list[2].set(str(w))
            vars_list[3].set(str(h))
            log(f"'{key}' = ({x1},{y1},{w},{h})", 'OK')
            ov.destroy()
            self.deiconify()

        canvas.bind('<ButtonPress-1>',   on_press)
        canvas.bind('<B1-Motion>',       on_drag)
        canvas.bind('<ButtonRelease-1>', on_release)
        ov.bind('<Escape>', lambda e: [ov.destroy(), self.deiconify()])
        ov.focus_force()


# ════════════════════════════════════════════════════════════
#  ЗАПУСК
# ════════════════════════════════════════════════════════════
if __name__ == '__main__':
    load_config()
    app = RecruitApp()
    app.mainloop()
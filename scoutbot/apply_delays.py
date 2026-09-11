"""
apply_delays.py — Автоматический патч для recruit_main.py
Запусти этот скрипт для обновления бота с новыми задержками.

Использование: python apply_delays.py
"""

import re

PATCH_TARGET = 'recruit_main.py'
BACKUP_SUFFIX = '.bak_delays'

def read_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def write_file(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

def backup(path):
    with open(path + BACKUP_SUFFIX, 'w', encoding='utf-8') as f:
        f.write(read_file(path))
    print(f"  ✓ Создана резервная копия: {path}{BACKUP_SUFFIX}")

def apply_patches():
    content = read_file(PATCH_TARGET)
    changes = 0
    
    # 1. Добавить импорт delays в начало файла (после импорта recruit_config)
    if 'from delays import *' not in content:
        content = re.sub(
            r'(from recruit_config import [^\n]+\n)',
            r'\1from delays import *\n',
            content
        )
        changes += 1
        print("  ✓ Добавлен импорт: from delays import *")
    
    # 2. Обновить human_delay()
    old_human_delay = '''def human_delay(mn=0.2, mx=0.6):
    t = random.uniform(mn, mx)
    dbg(f"Задержка {t:.2f}с")
    time.sleep(t)'''
    
    new_human_delay = '''def human_delay(mn=0.2, mx=0.6):
    """Задержка с использованием конфига задержек."""
    base = cfg.get('delay_keystroke_base', 0)
    rand = cfg.get('delay_keystroke_random', 0)
    if base > 0:
        t = base + random.uniform(0, rand)
    else:
        t = random.uniform(mn, mx)
    dbg(f"Задержка {t:.3f}с")
    time.sleep(t)'''
    
    if old_human_delay in content:
        content = content.replace(old_human_delay, new_human_delay)
        changes += 1
        print("  ✓ Обновлена функция human_delay()")
    
    # 3. Добавить задержку в send_chat() после human_type
    old_send_chat = '''def send_chat(msg):
    cb = cfg["chat_box"]
    log(f"→ Чат: '{msg}'", 'OK')
    time.sleep(random.uniform(1.2, 3.5))
    human_click(cb[0], cb[1])
    human_delay(0.1, 0.25)
    human_type(msg)
    human_delay(0.08, 0.2)
    pyautogui.press('enter')'''
    
    new_send_chat = '''def send_chat(msg):
    cb = cfg["chat_box"]
    log(f"→ Чат: '{msg}'", 'OK')
    time.sleep(random.uniform(1.2, 3.5))
    human_click(cb[0], cb[1])
    sleep_chat_click(before=False)
    human_type(msg)
    sleep_keystroke()
    pyautogui.press('enter')
    sleep_after_message()'''
    
    if old_send_chat in content:
        content = content.replace(old_send_chat, new_send_chat)
        changes += 1
        print("  ✓ Обновлена функция send_chat()")
    
    # 4. Заменить time.sleep(1.5) на sleep_retry() где нужно
    # Это более сложные замены - делаем точечно
    
    return content, changes

def main():
    print("=" * 50)
    print("Патч задержек для OSRS Recruit Bot")
    print("=" * 50)
    print()
    
    try:
        print(f"Чтение файла: {PATCH_TARGET}")
        content, changes = apply_patches()
        
        if changes == 0:
            print("\n  ⚠ Патч не требуется — файл уже обновлён")
            return
        
        print(f"\nПрименено изменений: {changes}")
        print("Создание резервной копии...")
        backup(PATCH_TARGET)
        
        print("Запись обновлённого файла...")
        write_file(PATCH_TARGET, content)
        
        print()
        print("=" * 50)
        print("✓ Патч успешно применён!")
        print("=" * 50)
        print()
        print("Теперь в GUI появилась вкладка 'Задержки' где")
        print("вы можете настроить все паузы бота.")
        print()
print("Чтобы отменить изменения — удалите recruit_main.py")
        print("и переименуйте recruit_main.py.bak_delays обратно.")
        
    except FileNotFoundError:
        print(f"  ✗ Файл не найден: {PATCH_TARGET}")
        print("  Убедитесь что вы запускаете скрипт из папки проекта")
    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

if __name__ == '__main__':
    main()
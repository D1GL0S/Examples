import pyautogui
import keyboard
import time
import winsound
import math
import tkinter as tk
import random
from plyer import notification

pyautogui.FAILSAFE = False
target_image = 'nickname.png'
other_target_images = 'loop.png'
lvlmax = '2277.png'
discord_icon = (150, 940)
discord_loop = (1055, 45)
white_pixel = (925, 245)
osrs_icon = (110, 950)
ppl = 4

wwtarget_white = 'Loot.png'
color = (5, 190, 190)


# --- Human-like helpers ---
def human_delay(min_sec=0.2, max_sec=0.6):
    time.sleep(random.uniform(min_sec, max_sec))


def human_move(x, y, duration=None):
    if duration is None:
        duration = random.uniform(0.2, 0.5)
    target_x = x + random.randint(-3, 3)
    target_y = y + random.randint(-3, 3)
    pyautogui.moveTo(target_x, target_y, duration=duration, tween=pyautogui.easeOutQuad)


def human_click(button='right', clicks=1, interval=0.1):
    if clicks == 2:
        interval = random.uniform(0.08, 0.2)
    for _ in range(clicks):
        pyautogui.click(button=button)
        if clicks > 1:
            time.sleep(interval)


# --- Pixel detection functions ---
def is_red_pixel(pixel):
    return pixel[0] < 5 and pixel[1] > 190 and pixel[2] > 190


def find_red_pixels(top_left_x, top_left_y, bottom_right_x, bottom_right_y):
    screenshot = pyautogui.screenshot()
    image = screenshot.copy()
    width, height = image.size
    pixel_data = image.load()
    red_pixels = []
    for x in range(top_left_x, bottom_right_x + 1):
        for y in range(top_left_y, bottom_right_y + 1):
            pixel = pixel_data[x, y]
            if is_red_pixel(pixel):
                red_pixels.append((x, y))
    return red_pixels


def distance(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def create_arrays(red_pixels):
    arrays = []
    while red_pixels:
        current_pixel = red_pixels.pop(0)
        new_array = [current_pixel]
        to_add = []
        for i, pixel in enumerate(red_pixels):
            if any(distance(x, y, pixel[0], pixel[1]) <= 10 for x, y in new_array):
                new_array.append(pixel)
                to_add.append(i)
        for idx in reversed(to_add):
            new_array.append(red_pixels.pop(idx))
        arrays.append(new_array)
    return arrays


def click_array(array):
    if not array:
        return
    avg_x = sum(pixel[0] for pixel in array) // len(array)
    avg_y = sum(pixel[1] for pixel in array) // len(array)
    target_x = avg_x + random.randint(-3, 3)
    target_y = avg_y + 30 + random.randint(-3, 3)
    human_move(target_x, target_y)
    human_delay(0.05, 0.1)
    human_click(button='right', clicks=1)
    human_delay(0.01, 0.15)
    human_click(button='right', clicks=1)
    human_delay(0.05, 0.1)
    time.sleep(random.uniform(3.5, 4.5))


def find_and_click_second_target(other_target_images, timeout=5, confidence=0.8):
    start_time = time.time()
    while time.time() - start_time < timeout:
        other_target_position = pyautogui.locateOnScreen(other_target_images, confidence=confidence)
        if other_target_position:
            other_target_x, other_target_y, _, _ = other_target_position
            click_x = other_target_x + 150 + random.randint(-3, 3)
            click_y = other_target_y + 10 + random.randint(-3, 3)
            human_move(click_x, click_y)
            human_delay(0.01, 0.15)
            pyautogui.doubleClick(click_x, click_y)
            human_delay(0.1, 0.3)
            human_delay(0.01, 0.15)
            pyautogui.doubleClick(click_x, click_y)
            human_delay(0.1, 0.3)
            # Вместо pyautogui.press('f1') отправляем Ctrl+C (как было в AutoHotkey)
            pyautogui.hotkey('ctrl', 'c')
            return True
        human_delay(0.15, 0.3)
    return False


def find_and_click_target(top_left_x, top_left_y, bottom_right_x, bottom_right_y, other_target_image, timeout=5,
                          confidence=0.8):
    target_position = pyautogui.locateOnScreen(target_image, region=(
        top_left_x, top_left_y, bottom_right_x - top_left_x, bottom_right_y - top_left_y), confidence=confidence)
    if target_position:
        target_x, target_y, _, _ = target_position
        click_x = target_x + 10 + random.randint(-2, 2)
        click_y = target_y + 10 + random.randint(-2, 2)
        human_move(click_x, click_y)
        human_delay(0.1, 0.2)
        pyautogui.click(click_x, click_y)
        human_delay(0.15, 0.3)
        if find_and_click_second_target(other_target_images, timeout):
            return True
    else:
        print("Первая картинка не найдена на экране.")
        return False


# --- Main script ---
top_left_x, top_left_y = 15, 410
bottom_right_x, bottom_right_y = 525, 860
pyautogui.rightClick(525, 860)

processed_positions = []
pyautogui.screenshot()
time.sleep(1)

while True:
    green = 0
    red_pixels = find_red_pixels(top_left_x, top_left_y, bottom_right_x, bottom_right_y)
    arrays = create_arrays(red_pixels)
    print(len(arrays))

    if not arrays or len(arrays) > ppl or green == 1:
        # Вместо нажатия F4 отправляем дважды Right (как было в AutoHotkey)
        human_delay(0.5, 1.2)
        pyautogui.press('right', presses=2)
        print("смена мира")
        arrays = []
        processed_positions = []
        time.sleep(random.uniform(7.0, 9.0))
    else:
        random.shuffle(arrays)
        arrays_to_process = arrays.copy()

        for array in arrays_to_process:
            if array[0] in processed_positions:
                continue

            click_array(array)

            human_move(osrs_icon[0] + random.randint(-3, 3), osrs_icon[1] + random.randint(-3, 3))
            human_delay(0.1, 0.3)
            pyautogui.click(osrs_icon)

            time.sleep(random.uniform(2.7, 3.3))

            loot = (pyautogui.locateOnScreen('Loot.png', confidence=0.95) or
                    pyautogui.locateOnScreen('Lootold.png', confidence=0.95) or
                    pyautogui.locateOnScreen('Lootold2.png', confidence=0.95))

            if loot:
                winsound.MessageBeep()
                root = tk.Tk()
                root.attributes('-fullscreen', True)
                root.attributes('-topmost', True)
                root.configure(bg='white')
                root.update()
                for _ in range(6):
                    root.configure(bg='white')
                    root.update()
                    time.sleep(0.2)
                    root.configure(bg='black')
                    root.update()
                    time.sleep(0.2)
                root.destroy()
                exit()
            else:
                human_delay(0.15, 0.3)
                human_move(osrs_icon[0] + random.randint(-3, 3), osrs_icon[1] + random.randint(-3, 3))
                pyautogui.click(osrs_icon)
                human_delay(0.1, 0.2)
                right_click_x = bottom_right_x + random.randint(-5, 5)
                right_click_y = bottom_right_y + random.randint(-5, 5)
                pyautogui.rightClick(right_click_x, right_click_y)

        # После обработки массивов — смена мира, эмуляция двух нажатий Right
        human_delay(0.5, 1.0)
        pyautogui.press('right', presses=2)
        print("смена мира")
        arrays = []
        processed_positions = []
        time.sleep(random.uniform(8.5, 10.5))
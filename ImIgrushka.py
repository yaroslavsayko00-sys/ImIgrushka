import asyncio
import json
import os
import random
from datetime import datetime, timedelta
from telethon import TelegramClient, events

# --- НАСТРОЙКИ ---
API_ID = 39044379  # Вставь свой api_id (число)
API_HASH = 'ff8453357f3c85038372fa4587366026'  # Вставь свой api_hash (строка)
TARGET_USER = 'IIuoneR'  # Юзернейм без @
STATE_FILE = 'pioner_state.json'  # Файл для сохранения прогресса

client = TelegramClient('my_session', API_ID, API_HASH)


# Загрузка и сохранение прогресса (чтобы при перезапуске счетчик не сбивался)
def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    # Стартовые значения (День 1 уже был, начинаем со 2-го с завтрашнего дня)
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    return {'day': 2, 'next_date': tomorrow, 'answered': False}


def save_state(state):
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=4)


# Генерация случайного времени на конкретную дату с 09:00 до 23:59
def get_random_time(date_str):
    base_date = datetime.strptime(date_str, '%Y-%m-%d')
    hour = random.randint(9, 23)
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return base_date.replace(hour=hour, minute=minute, second=second)


# Прослушка входящих сообщений от @IIuoneR
@client.on(events.NewMessage(from_users=TARGET_USER, incoming=True))
async def handler(event):
    state = load_state()
    if not state['answered']:
        print(f"\n[!] УРА! Получен ответ от @{TARGET_USER}: {event.raw_text}")
        state['answered'] = True
        save_state(state)
        print("Рассылка остановлена. Скрипт завершает работу.")
        await client.disconnect()


# Основной цикл отправки
async def scheduler():
    await client.start()
    print(f"Аккаунт подключен. Следим за @{TARGET_USER}...")

    while True:
        state = load_state()
        if state['answered']:
            break

        target_dt = get_random_time(state['next_date'])
        now = datetime.now()

        # На случай, если скрипт запустили поздно, а выпавшее время уже прошло
        if target_dt <= now:
            if now.hour < 23:
                target_dt = now + timedelta(minutes=random.randint(1, 59))
            else:
                # Переносим на следующий день
                next_d = (now + timedelta(days=1)).strftime('%Y-%m-%d')
                state['next_date'] = next_d
                save_state(state)
                continue

        wait_seconds = (target_dt - now).total_seconds()
        print(f"[*] День {state['day']} запланирован на {target_dt.strftime('%d.%m.%Y %H:%M:%S')}. Жду...")

        # Спим до нужного времени (проверяем статус каждые 10 сек, чтобы вовремя выйти при ответе)
        while datetime.now() < target_dt:
            if load_state()['answered']:
                return
            await asyncio.sleep(min(10, (target_dt - datetime.now()).total_seconds()))

        # Проверяем еще раз перед самой отправкой
        state = load_state()
        if state['answered']:
            break

        # Отправка сообщения
        msg = f"Жду привета от Пионера день {state['day']}"
        await client.send_message(TARGET_USER, msg)
        print(f"[+] Отправлено ({datetime.now().strftime('%H:%M:%S')}): {msg}")

        # Обновляем счетчик и ставим следующую дату на завтра
        state['day'] += 1
        next_day_dt = datetime.strptime(state['next_date'], '%Y-%m-%d') + timedelta(days=1)
        state['next_date'] = next_day_dt.strftime('%Y-%m-%d')
        save_state(state)


if __name__ == '__main__':
    loop = asyncio.get_event_loop()
    try:
        loop.run_until_complete(scheduler())
    except KeyboardInterrupt:
        print("\nСкрипт остановлен вручную.")

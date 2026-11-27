import asyncio
import json
import os
import random
from datetime import datetime, timedelta, timezone
from aiohttp import web
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# --- НАСТРОЙКИ ---
API_ID = 39044379
API_HASH = 'ff8453357f3c85038372fa4587366026'
TARGET_USER = 'IIuoneR'
STATE_FILE = 'pioner_state.json'

# Берем строку сессии из настроек Render (Environment -> SESSION_STRING)
SESSION_STRING = os.environ.get('SESSION_STRING', '').strip()

if not SESSION_STRING:
    raise RuntimeError("ОШИБКА: Переменная SESSION_STRING не задана в настройках Environment на Render!")

# Часовой пояс Минск / Москва (UTC+3)
TZ_MSK = timezone(timedelta(hours=3))

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)


def now_msk():
    return datetime.now(TZ_MSK).replace(tzinfo=None)


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    tomorrow = (now_msk() + timedelta(days=1)).strftime('%Y-%m-%d')
    return {'day': 2, 'next_date': tomorrow, 'answered': False}


def save_state(state):
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=4)


def get_random_time(date_str):
    base_date = datetime.strptime(date_str, '%Y-%m-%d')
    hour = random.randint(9, 23)
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return base_date.replace(hour=hour, minute=minute, second=second)


@client.on(events.NewMessage(from_users=TARGET_USER, incoming=True))
async def handler(event):
    state = load_state()
    if not state['answered']:
        print(f"\n[!] УРА! Получен ответ от @{TARGET_USER}: {event.raw_text}")
        state['answered'] = True
        save_state(state)
        print("Рассылка остановлена.")
        await client.disconnect()


async def start_dummy_server():
    app = web.Application()
    app.router.add_get('/', lambda request: web.Response(text="Bot is running!"))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    print(f"Веб-заглушка запущена на порту {port}")


async def scheduler():
    await start_dummy_server()
    await client.start()
    print(f"Аккаунт подключен. Следим за @{TARGET_USER}...")

    while True:
        state = load_state()
        if state['answered']:
            break

        target_dt = get_random_time(state['next_date'])
        now = now_msk()

        if target_dt <= now:
            if now.hour < 23:
                target_dt = now + timedelta(minutes=random.randint(1, 59))
            else:
                next_d = (now + timedelta(days=1)).strftime('%Y-%m-%d')
                state['next_date'] = next_d
                save_state(state)
                continue

        print(f"[*] День {state['day']} запланирован на {target_dt.strftime('%d.%m.%Y %H:%M:%S')} (MSK). Жду...")

        while now_msk() < target_dt:
            if load_state()['answered']:
                return
            await asyncio.sleep(min(10, (target_dt - now_msk()).total_seconds()))

        state = load_state()
        if state['answered']:
            break

        msg = f"Жду привета от Пионера день {state['day']}"
        await client.send_message(TARGET_USER, msg)
        print(f"[+] Отправлено ({now_msk().strftime('%H:%M:%S')} MSK): {msg}")

        state['day'] += 1
        next_day_dt = datetime.strptime(state['next_date'], '%Y-%m-%d') + timedelta(days=1)
        state['next_date'] = next_day_dt.strftime('%Y-%m-%d')
        save_state(state)


if __name__ == '__main__':
    try:
        asyncio.run(scheduler())
    except KeyboardInterrupt:
        print("\nСкрипт остановлен вручную.")

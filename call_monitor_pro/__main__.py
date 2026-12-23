import asyncio, logging, os, wave
from pathlib import Path
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from pytgcalls import PyTgCalls
from .config import settings
from .database import Database
from .panel import register_panel
from .monitor import CallMonitor

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO), format='%(asctime)s | %(levelname)s | %(name)s | %(message)s')
log = logging.getLogger('call-monitor-pro')

def create_silence(path, seconds=180):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(path, 'wb') as audio:
        audio.setnchannels(2)
        audio.setsampwidth(2)
        audio.setframerate(48000)
        chunk = bytes(48000 * 2 * 2)
        for _ in range(seconds):
            audio.writeframesraw(chunk)

async def main():
    required = {'TELEGRAM_API_ID': settings.api_id, 'TELEGRAM_API_HASH': settings.api_hash, 'BOT_TOKEN': settings.bot_token, 'USER_SESSION': settings.user_session, 'ADMIN_IDS': settings.admin_ids}
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise RuntimeError('Missing or empty Railway Variables: ' + ', '.join(missing))
    Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    silence_path = os.path.join(settings.data_dir, 'monitor_silence.wav')
    create_silence(silence_path)
    db = Database(os.path.join(settings.data_dir, 'call_monitor.sqlite3'))
    user = TelegramClient(StringSession(settings.user_session), settings.api_id, settings.api_hash)
    bot = TelegramClient('call_monitor_bot', settings.api_id, settings.api_hash)
    await user.start()
    await bot.start(bot_token=settings.bot_token)
    # Prime Telethon's entity cache so alert group IDs resolve reliably.
    await bot.get_dialogs()
    calls = PyTgCalls(user)
    await calls.start()
    monitor = CallMonitor(user, bot, db, settings, calls, silence_path)
    user.add_event_handler(monitor.on_raw_update, events.Raw)
    register_panel(bot, db, settings, monitor)
    log.info('CALL MONITOR PRO started; monitoring user ID=%s', (await user.get_me()).id)
    try:
        await asyncio.gather(user.run_until_disconnected(), bot.run_until_disconnected())
    finally:
        await bot.disconnect()
        await user.disconnect()

if __name__ == '__main__':
    asyncio.run(main())

import asyncio, logging, os
from pathlib import Path
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from .config import settings
from .database import Database
from .panel import register_panel
from .monitor import CallMonitor
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO), format='%(asctime)s | %(levelname)s | %(name)s | %(message)s')
log = logging.getLogger('call-monitor-pro')
async def main():
    required = [settings.api_id, settings.api_hash, settings.bot_token, settings.user_session, settings.admin_ids]
    if not all(required): raise RuntimeError('Set TELEGRAM_API_ID, TELEGRAM_API_HASH, BOT_TOKEN, USER_SESSION and ADMIN_IDS in Railway Variables')
    Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    db = Database(os.path.join(settings.data_dir, 'call_monitor.sqlite3'))
    user = TelegramClient(StringSession(settings.user_session), settings.api_id, settings.api_hash)
    bot = TelegramClient('call_monitor_bot', settings.api_id, settings.api_hash)
    await user.start(); await bot.start(bot_token=settings.bot_token)
    monitor = CallMonitor(user, bot, db, settings)
    user.add_event_handler(monitor.on_raw_update, events.Raw)
    register_panel(bot, db, settings, monitor)
    log.info('CALL MONITOR PRO started; monitoring user ID=%s', (await user.get_me()).id)
    try: await asyncio.gather(user.run_until_disconnected(), bot.run_until_disconnected())
    finally: await bot.disconnect(); await user.disconnect()
if __name__ == '__main__': asyncio.run(main())

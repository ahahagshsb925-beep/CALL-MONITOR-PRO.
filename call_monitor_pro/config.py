import os
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()
def _int(v, default=0):
    try: return int(v)
    except (TypeError, ValueError): return default
@dataclass(frozen=True)
class Settings:
    api_id: int = _int(os.getenv('TELEGRAM_API_ID'))
    api_hash: str = os.getenv('TELEGRAM_API_HASH', '')
    bot_token: str = os.getenv('BOT_TOKEN', '')
    user_session: str = os.getenv('USER_SESSION', '')
    admin_ids: tuple = tuple(_int(x) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip())
    alert_chat_id: int = _int(os.getenv('ALERT_CHAT_ID'))
    data_dir: str = os.getenv('DATA_DIR', 'data')
    poll_interval: int = max(10, _int(os.getenv('POLL_INTERVAL'), 20))
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
settings = Settings()

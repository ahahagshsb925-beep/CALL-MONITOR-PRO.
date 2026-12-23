import asyncio
import logging
from telethon import types, utils

log = logging.getLogger(__name__)

class CallMonitor:
    def __init__(self, user, bot, db, settings, calls, silence_path):
        self.user, self.bot, self.db, self.settings = user, bot, db, settings
        self.calls, self.silence_path = calls, silence_path
        self.call_chats = {}
        self.join_tasks = {}
        self.active_calls = set()

    async def notify(self, text, buttons=None):
        if self.settings.alert_chat_id:
            try:
                await self.bot.send_message(self.settings.alert_chat_id, text, buttons=buttons)
            except Exception:
                log.exception('Could not send alert')

    async def _keep_monitor_in_call(self, chat):
        # The silent track is refreshed before it ends so the monitor remains connected.
        while chat in self.active_calls:
            try:
                await self.calls.play(chat, self.silence_path)
                log.info('Monitoring account joined voice chat silently: %s', chat)
                await asyncio.sleep(165)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception('Could not join/refresh voice chat for %s', chat)
                await asyncio.sleep(20)

    async def on_raw_update(self, update):
        try:
            if isinstance(update, types.UpdateGroupCall):
                chat = utils.get_peer_id(types.PeerChannel(update.chat_id))
                self.call_chats[update.call.id] = chat
                if isinstance(update.call, types.GroupCallDiscarded) or getattr(update.call, 'discarded', False):
                    self.active_calls.discard(chat)
                    task = self.join_tasks.pop(chat, None)
                    if task:
                        task.cancel()
                    log.info('Group call ended for %s', chat)
                    return
                if self.db.group(chat):
                    self.active_calls.add(chat)
                    task = self.join_tasks.get(chat)
                    if task is None or task.done():
                        self.join_tasks[chat] = asyncio.create_task(self._keep_monitor_in_call(chat))
                return

            if not isinstance(update, types.UpdateGroupCallParticipants):
                return
            chat = self.call_chats.get(update.call.id)
            if not chat or not self.db.group(chat):
                return
            for part in (update.participants or []):
                peer = getattr(part, 'peer', None)
                if not isinstance(peer, types.PeerUser):
                    continue
                uid = peer.user_id
                if getattr(part, 'left', False):
                    seconds = self.db.end_session(chat, uid)
                    if seconds is not None:
                        await self.notify(f'📴 خروج من المكالمة\\nالمجموعة: {chat}\\nالحساب: {uid}\\nالمدة المرصودة: {seconds} ثانية')
                else:
                    if self.db.start_session(chat, uid) and not self.db.is_trusted(uid):
                        await self.notify(f'📞 دخول مكالمة\\nالمجموعة: {chat}\\nالحساب: {uid}')
        except Exception:
            log.exception('Failed to process raw call update')

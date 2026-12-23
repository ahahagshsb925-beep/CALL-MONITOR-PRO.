import logging
from telethon import types, utils
log=logging.getLogger(__name__)
class CallMonitor:
    def __init__(self,user,bot,db,settings): self.user,self.bot,self.db,self.settings=user,bot,db,settings; self.call_chats={}
    async def notify(self,text,buttons=None):
        if self.settings.alert_chat_id:
            try: await self.bot.send_message(self.settings.alert_chat_id,text,buttons=buttons)
            except Exception: log.exception('Could not send alert')
    async def on_raw_update(self,update):
        try:
            if isinstance(update,types.UpdateGroupCall):
                chat=utils.get_peer_id(types.PeerChannel(update.chat_id))
                self.call_chats[update.call.id]=chat
                return
            if not isinstance(update,types.UpdateGroupCallParticipants): return
            chat=self.call_chats.get(update.call.id)
            if not chat or not self.db.group(chat): return
            for part in (update.participants or []):
                peer=getattr(part,'peer',None)
                if not isinstance(peer,types.PeerUser): continue
                uid=peer.user_id
                if getattr(part,'left',False):
                    seconds=self.db.end_session(chat,uid)
                    if seconds is not None: await self.notify(f'📴 خروج من المكالمة\nالمجموعة: {chat}\nالحساب: {uid}\nالمدة المرصودة: {seconds} ثانية')
                else:
                    if self.db.start_session(chat,uid) and not self.db.is_trusted(uid):
                        await self.notify(f'📞 دخول مكالمة\nالمجموعة: {chat}\nالحساب: {uid}',None)
        except Exception: log.exception('Failed to process raw call update')

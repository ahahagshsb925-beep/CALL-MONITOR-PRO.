from telethon import events, Button, functions, types
from telethon.tl.types import ChatBannedRights

def register_panel(bot,db,settings,monitor):
    def is_admin(uid): return uid in settings.admin_ids
    @bot.on(events.NewMessage(pattern=r'^/start$'))
    async def start(e):
        if not is_admin(e.sender_id): return
        await e.reply('🛡️ CALL MONITOR PRO\nلوحة الإدارة جاهزة.\n/addgroup ID — إضافة مجموعة\n/groups — المجموعات\n/live — حالة الخدمة\n/report — أفضل المشاركين\n/suspects — سجلات المراجعة\n/trust ID — إضافة للموثوقين\n/untrust ID — إزالة من الموثوقين')
    @bot.on(events.NewMessage(pattern=r'^/addgroup\s+(-?\d+)$'))
    async def addgroup(e):
        if not is_admin(e.sender_id): return
        cid=int(e.pattern_match.group(1))
        try:
            entity=await monitor.user.get_entity(cid); title=getattr(entity,'title',str(cid))
            db.add_group(cid,title); db.log_action(e.sender_id,'add_group',str(cid))
            await e.reply(f'✅ تمت إضافة: {title}\nتأكد أن حساب المراقبة والبوت موجودان بالمجموعة.')
        except Exception as ex: await e.reply(f'تعذرت الإضافة: {type(ex).__name__}')
    @bot.on(events.NewMessage(pattern=r'^/groups$'))
    async def groups(e):
        if not is_admin(e.sender_id): return
        rows=db.groups(); msg='📚 المجموعات:\n'+'\n'.join(f'{r["title"]} — {r["chat_id"]}' for r in rows) if rows else 'لا توجد مجموعات مسجلة.'
        await e.reply(msg)
    @bot.on(events.NewMessage(pattern=r'^/live$'))
    async def live(e):
        if is_admin(e.sender_id): await e.reply(f'🟢 الخدمة تعمل\nالمجموعات المسجلة: {len(db.groups())}\nمصدر الرصد: تحديثات تيليجرام')
    @bot.on(events.NewMessage(pattern=r'^/report$'))
    async def report(e):
        if not is_admin(e.sender_id): return
        rows=db.report(7); msg='🏆 أفضل المشاركين — آخر 7 أيام\n'+'\n'.join(f'{i+1}. {r["user_id"]} | {r["joins"]} مرات | {r["seconds"]//60} دقيقة' for i,r in enumerate(rows)) if rows else 'لا توجد بيانات بعد.'
        await e.reply(msg)
    @bot.on(events.NewMessage(pattern=r'^/suspects$'))
    async def suspects(e):
        if not is_admin(e.sender_id): return
        rows=db.suspicious_list(); msg='🔎 سجلات للمراجعة:\n'+'\n'.join(f'المجموعة {r["chat_id"]} — الحساب {r["user_id"]}' for r in rows) if rows else 'لا توجد سجلات معلّقة.'
        await e.reply(msg)
    @bot.on(events.NewMessage(pattern=r'^/trust\s+(\d+)$'))
    async def trust(e):
        if not is_admin(e.sender_id): return
        uid=int(e.pattern_match.group(1)); db.trust(uid,e.sender_id); db.log_action(e.sender_id,'trust',str(uid)); await e.reply('✅ تمت إضافة الحساب لقائمة الثقة.')
    @bot.on(events.NewMessage(pattern=r'^/untrust\s+(\d+)$'))
    async def untrust(e):
        if not is_admin(e.sender_id): return
        uid=int(e.pattern_match.group(1)); db.untrust(uid); db.log_action(e.sender_id,'untrust',str(uid)); await e.reply('✅ تمت إزالة الحساب من قائمة الثقة.')
    @bot.on(events.NewMessage(pattern=r'^/ban\s+(-?\d+)\s+(\d+)$'))
    async def ban(e):
        if not is_admin(e.sender_id): return
        cid,uid=map(int,e.pattern_match.groups())
        try:
            entity=await bot.get_input_entity(cid); user=await bot.get_input_entity(uid)
            await bot(functions.channels.EditBannedRequest(entity,user,ChatBannedRights(until_date=None,view_messages=True)))
            db.log_action(e.sender_id,'ban',f'{cid}:{uid}'); await e.reply('⛔ تم الحظر إذا كانت صلاحيات البوت تسمح.')
        except Exception as ex: await e.reply(f'فشل الحظر: {type(ex).__name__}. تأكد من صلاحيات البوت.')
    @bot.on(events.NewMessage(pattern=r'^/unban\s+(-?\d+)\s+(\d+)$'))
    async def unban(e):
        if not is_admin(e.sender_id): return
        cid,uid=map(int,e.pattern_match.groups())
        try:
            entity=await bot.get_input_entity(cid); user=await bot.get_input_entity(uid)
            await bot(functions.channels.EditBannedRequest(entity,user,ChatBannedRights(until_date=None)))
            db.log_action(e.sender_id,'unban',f'{cid}:{uid}'); await e.reply('✅ تم فك الحظر.')
        except Exception as ex: await e.reply(f'فشل فك الحظر: {type(ex).__name__}.')

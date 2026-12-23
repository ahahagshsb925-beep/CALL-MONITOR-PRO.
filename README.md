# CALL MONITOR PRO

Telegram group-call activity monitor with a private admin panel.

## First version
- Dedicated Telegram user session receives group-call participant updates.
- Bot account provides a private admin panel and sends alerts.
- Observed join/leave events and durations are stored in SQLite.
- Group registration, live status, reports and trust-list management.

## Important limitations
Telegram does not guarantee delivery of every transient participant state to every client. Very short appearances may be missed; durations are based on received events. Polling is a recovery aid, not a guarantee of second-by-second completeness. The user account must be a legitimate member of each monitored group. The bot needs suitable administrator permissions for moderation. No Telegram permissions are bypassed. Suspicious signals are alerts for human review, not proof of abuse, and do not trigger automatic bans.

## Railway setup
Create a Railway service from this repository and add these variables in Railway Variables. Do not commit .env or session strings.
Required: TELEGRAM_API_ID, TELEGRAM_API_HASH, BOT_TOKEN, USER_SESSION, ADMIN_IDS.
Optional: ALERT_CHAT_ID, DATA_DIR (default data), POLL_INTERVAL (default 20).

Open the bot and send /start from an account listed in ADMIN_IDS. Add a group with /addgroup -100... after both the monitoring user and bot have joined the group. Use /groups, /live, /report, /trust ID and /untrust ID.

Keep the user session and bot token private. Use only in groups where monitoring is disclosed and authorized.

from pyrogram import Client
from config import API_ID, API_HASH, BOT_TOKEN, MAX_PARALLEL_UPLOADS, MAX_QUEUED_UPLOADS
from handlers.private_upload import handle_private_upload
from handlers.start import handle_start
from utils.telegram_messages import TelegramMessages

app = Client(
    "telegram-s3-uploader",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    workers=max(Client.WORKERS, MAX_PARALLEL_UPLOADS + MAX_QUEUED_UPLOADS + 2),
    max_concurrent_transmissions=MAX_PARALLEL_UPLOADS,
    sleep_threshold=0,
)

telegram_messages = TelegramMessages()
handle_start(app, telegram_messages)
handle_private_upload(app, telegram_messages)

print("Starting Telegram S3 uploader")
app.run()

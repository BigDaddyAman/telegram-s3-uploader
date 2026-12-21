from pyrogram import filters
from config import is_allowed_user

def handle_start(app, telegram):

    @app.on_message(filters.command("start") & filters.private)
    async def start_handler(client, message):
        if not message.from_user or not is_allowed_user(message.from_user.id):
            await telegram.send(message.reply, "⛔ You are not allowed to use this bot.")
            return

        await telegram.send(
            message.reply,
            "✅ Bot is alive!\n\n"
            "📤 Send me any file and I will upload it to storage."
        )

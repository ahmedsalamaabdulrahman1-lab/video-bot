import asyncio
import os
import tempfile
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from yt_dlp import YoutubeDL

TOKEN = os.environ["BOT_TOKEN"]
MAX_SIZE = 50 * 1024 * 1024  # حد رفع الملفات للبوتات


def download(url: str, folder: str) -> Path:
    options = {
        "outtmpl": f"{folder}/%(id)s.%(ext)s",
        "format": "best[ext=mp4][filesize<50M]/best[ext=mp4]/best",
        "noplaylist": True,
        "quiet": True,
    }
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)
        return Path(ydl.prepare_filename(info))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ابعتلي رابط الفيديو وأنا أنزلهولك.")


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    if not url.startswith(("http://", "https://")):
        await update.message.reply_text("ابعت رابط صحيح.")
        return

    status = await update.message.reply_text("جاري التحميل...")
    try:
        with tempfile.TemporaryDirectory() as folder:
            path = await asyncio.to_thread(download, url, folder)
            if path.stat().st_size > MAX_SIZE:
                await status.edit_text("الفيديو أكبر من 50 ميجا.")
                return
            with path.open("rb") as video:
                await update.message.reply_video(video)
        await status.delete()
    except Exception as error:
        print(error)
        await status.edit_text("معرفتش أنزل الرابط ده. اتأكد إنه عام.")


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.run_polling()


if __name__ == "__main__":
    main()

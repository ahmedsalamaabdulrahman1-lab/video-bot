import asyncio
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from telegram import InputMediaPhoto, Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from yt_dlp import YoutubeDL

TOKEN = os.environ["BOT_TOKEN"]
MAX_SIZE = 50 * 1024 * 1024
PHOTOS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEOS = {".mp4", ".mov", ".m4v"}
AUDIO = {".mp3", ".m4a"}


def download(url: str, folder: str) -> list:
    options = {
        "outtmpl": f"{folder}/%(id)s.%(ext)s",
        "format": "best[ext=mp4][filesize<50M]/best[ext=mp4]/best",
        "noplaylist": True,
        "quiet": True,
    }
    try:
        with YoutubeDL(options) as ydl:
            ydl.extract_info(url, download=True)
    except Exception as error:
        print(error)

    files = [p for p in Path(folder).rglob("*") if p.is_file()]
    if not files:
        subprocess.run(
            [sys.executable, "-m", "gallery_dl", "-D", folder, "--", url],
            timeout=180,
        )
        files = [p for p in Path(folder).rglob("*") if p.is_file()]
    return sorted(f for f in files if f.suffix != ".part")


async def send_files(message, files):
    photos = [f for f in files if f.suffix.lower() in PHOTOS]
    for i in range(0, len(photos), 10):
        group = photos[i:i + 10]
        if len(group) == 1:
            await message.reply_photo(group[0].read_bytes())
        else:
            await message.reply_media_group(
                [InputMediaPhoto(p.read_bytes()) for p in group]
            )

    for f in files:
        if f in photos:
            continue
        ext = f.suffix.lower()
        data = f.read_bytes()
        if ext in VIDEOS:
            await message.reply_video(data)
        elif ext in AUDIO:
            await message.reply_audio(data, filename=f.name)
        else:
            await message.reply_document(data, filename=f.name)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ابعتلي الرابط وأنا أنزلهولك.")


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    if not url.startswith(("http://", "https://")):
        await update.message.reply_text("ابعت رابط صحيح.")
        return

    status = await update.message.reply_text("جاري التحميل...")
    try:
        with tempfile.TemporaryDirectory() as folder:
            files = await asyncio.to_thread(download, url, folder)
            if not files:
                await status.edit_text("معرفتش أنزل الرابط ده. اتأكد إنه عام.")
                return
            small = [f for f in files if f.stat().st_size <= MAX_SIZE]
            await send_files(update.message, small)
            if len(small) < len(files):
                await status.edit_text("فيه ملفات أكبر من 50 ميجا ما اتبعتتش.")
                return
        await status.delete()
    except Exception as error:
        print(error)
        await status.edit_text("حصلت مشكلة وأنا بنزل الرابط.")


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.run_polling()


if __name__ == "__main__":
    main()

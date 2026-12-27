import asyncio
import tempfile
from urllib.parse import urlparse

from ddgs import DDGS
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          MessageHandler, filters)

import bot2


def search(words):
    results = DDGS().videos(words, max_results=8)
    return [(r["title"], r["content"]) for r in results if r.get("content")]


async def handle_text(update, context):
    text = update.message.text.strip()
    if text.startswith(("http://", "https://")):
        await bot2.handle_link(update, context)
        return

    status = await update.message.reply_text("بدوّر...")
    try:
        results = await asyncio.to_thread(search, text)
    except Exception as error:
        print(error)
        results = []
    if not results:
        await status.edit_text("ما لقيتش نتايج.")
        return

    buttons = []
    for number, (title, url) in enumerate(results):
        site = urlparse(url).netloc.replace("www.", "")
        key = f"{status.message_id}:{number}"
        context.user_data[key] = url
        buttons.append([InlineKeyboardButton(f"{site} | {title[:45]}", callback_data=key)])
    await status.edit_text("اختار الفيديو:", reply_markup=InlineKeyboardMarkup(buttons))


async def choose(update, context):
    query = update.callback_query
    await query.answer()
    url = context.user_data.get(query.data)
    if not url:
        await query.message.reply_text("ابحث تاني.")
        return

    status = await query.message.reply_text("جاري التحميل...")
    try:
        with tempfile.TemporaryDirectory() as folder:
            files = await asyncio.to_thread(bot2.download, url, folder)
            small = [f for f in files if f.stat().st_size <= bot2.MAX_SIZE]
            if not small:
                await status.edit_text(f"معرفتش أبعت الملف، ده الرابط:\n{url}")
                return
            await bot2.send_files(query.message, small)
        await status.delete()
    except Exception as error:
        print(error)
        await status.edit_text(f"حصلت مشكلة، ده الرابط:\n{url}")


def run():
    app = Application.builder().token(bot2.TOKEN).build()
    app.add_handler(CommandHandler("start", bot2.start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(choose))
    app.run_polling()


bot2.main = run
try:
    import bot3  # دمج الصور والصوت
except ModuleNotFoundError as error:
    if error.name != "bot3":
        raise
    run()

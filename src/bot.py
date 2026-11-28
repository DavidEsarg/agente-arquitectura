import asyncio
import os

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (ApplicationBuilder, CommandHandler, ContextTypes,
                          MessageHandler, filters)

from agent import responder
from rag import get_coleccion, get_modelo

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


async def manejar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pregunta = update.message.text
    # Avisa que la respuesta está en proceso (el modelo puede tardar unos segundos)
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id, action=ChatAction.TYPING
    )
    # El agente es código síncrono: se ejecuta en otro hilo para no bloquear el bot
    respuesta, _ = await asyncio.to_thread(responder, pregunta, update.effective_user.id)
    await update.message.reply_text(respuesta[:4000])   # Telegram admite 4096 caracteres


# Carga el modelo de embeddings y abre el índice al arrancar, para que la
# primera pregunta no tenga que esperar.
print("Cargando el modelo de embeddings y el índice...", flush=True)
get_modelo()
get_coleccion()
print("Listo. El bot está escuchando.", flush=True)

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler(["start", "help"], manejar))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar))
app.run_polling()
import os
import json
import logging
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes

# ─── CONFIGURAZIONE ────────────────────────────────────────────────────────────
BOT_TOKEN = "8834600055:AAGuzESuwxqPjfwIeh89kVDYIPwyMCb9GfE"   # Token da @BotFather
MY_CHANNEL = "@phonehub_8394"            # Il tuo canale principale (es. @iphone_usati)
CONFIG_FILE = "mercatini.json"              # File dove vengono salvati i mercatini
ADMIN_ID = 231629113                        # Il tuo Telegram User ID (vedi istruzioni)
# ───────────────────────────────────────────────────────────────────────────────

logging.basicConfig(level=logging.INFO)

def load_mercatini():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return []

def save_mercatini(lista):
    with open(CONFIG_FILE, "w") as f:
        json.dump(lista, f, indent=2)

# ── Comando /start ──────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    await update.message.reply_text(
        "👋 Ciao! Sono il tuo bot per i mercatini.\n\n"
        "📋 *Comandi disponibili:*\n"
        "/aggiungi @nomegruppo — aggiunge un mercatino\n"
        "/rimuovi @nomegruppo — rimuove un mercatino\n"
        "/lista — mostra tutti i mercatini attivi\n\n"
        "Quando pubblichi un annuncio sul tuo canale, lo ri-pubblico automaticamente ovunque! 🚀",
        parse_mode="Markdown"
    )

# ── Comando /aggiungi ───────────────────────────────────────────────────────────
async def aggiungi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("⚠️ Usa: /aggiungi @nomegruppo")
        return
    target = context.args[0]
    mercatini = load_mercatini()
    if target in mercatini:
        await update.message.reply_text(f"ℹ️ {target} è già nella lista!")
        return
    mercatini.append(target)
    save_mercatini(mercatini)
    await update.message.reply_text(f"✅ Aggiunto: {target}")

# ── Comando /rimuovi ────────────────────────────────────────────────────────────
async def rimuovi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("⚠️ Usa: /rimuovi @nomegruppo")
        return
    target = context.args[0]
    mercatini = load_mercatini()
    if target not in mercatini:
        await update.message.reply_text(f"ℹ️ {target} non è nella lista.")
        return
    mercatini.remove(target)
    save_mercatini(mercatini)
    await update.message.reply_text(f"🗑️ Rimosso: {target}")

# ── Comando /lista ──────────────────────────────────────────────────────────────
async def lista(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    mercatini = load_mercatini()
    if not mercatini:
        await update.message.reply_text("📭 Nessun mercatino configurato.\nUsa /aggiungi @nomegruppo per iniziare.")
        return
    testo = "📋 *Mercatini attivi:*\n\n" + "\n".join(f"• {m}" for m in mercatini)
    await update.message.reply_text(testo, parse_mode="Markdown")

# ── Ri-pubblicazione automatica dal canale ──────────────────────────────────────
async def relay_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.channel_post
    if not msg:
        return

    # Controlla che il messaggio venga dal tuo canale
    chat = msg.chat
    if chat.username and f"@{chat.username}" != MY_CHANNEL:
        return
    if not chat.username and str(chat.id) != MY_CHANNEL:
        return

    mercatini = load_mercatini()
    if not mercatini:
        return

    ok, fail = 0, 0
    for target in mercatini:
        try:
            if msg.photo:
                # Messaggio con foto
                await context.bot.send_photo(
                    chat_id=target,
                    photo=msg.photo[-1].file_id,
                    caption=msg.caption or "",
                    parse_mode="HTML"
                )
            elif msg.text:
                # Messaggio solo testo
                await context.bot.send_message(
                    chat_id=target,
                    text=msg.text,
                    parse_mode="HTML"
                )
            elif msg.video:
                await context.bot.send_video(
                    chat_id=target,
                    video=msg.video.file_id,
                    caption=msg.caption or "",
                    parse_mode="HTML"
                )
            ok += 1
        except Exception as e:
            logging.error(f"Errore su {target}: {e}")
            fail += 1

    logging.info(f"Annuncio inviato: {ok} ok, {fail} errori")

# ── Avvio ───────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aggiungi", aggiungi))
    app.add_handler(CommandHandler("rimuovi", rimuovi))
    app.add_handler(CommandHandler("lista", lista))
    app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POSTS, relay_post))
    print("🤖 Bot avviato! In ascolto...")
    app.run_polling()

if __name__ == "__main__":
    main()

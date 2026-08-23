import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

# ضع التوكن الخاص بك كاملاً هنا
TELEGRAM_TOKEN = "8913527401:AAFoyDX3p3WaHp8wIz1lDxAYFukNKglkDpU"

def get_guerrilla_email():
    url = "https://www.guerrillamail.com/ajax.php?f=get_email_address"
    try:
        res = requests.get(url, timeout=10).json()
        return res.get("email_addr"), res.get("sid_token")
    except Exception:
        return None, None

def check_guerrilla_messages(sid_token):
    url = f"https://www.guerrillamail.com/ajax.php?f=check_email&seq=0&sid_token={sid_token}"
    try:
        res = requests.get(url, timeout=10).json()
        return res.get("list", [])
    except Exception:
        return []

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    email, sid_token = get_guerrilla_email()
    if not email:
        await update.message.reply_text("❌ تعذر إنشاء البريد حالياً. يرجى المحاولة لاحقاً.")
        return

    context.user_data['email'] = email
    context.user_data['sid_token'] = sid_token

    keyboard = [
        [InlineKeyboardButton("🔄 تحديث الصندوق", callback_data="check_mail")],
        [InlineKeyboardButton("📧 بريد جديد", callback_data="new_mail")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    msg = f"✨ **عنوان بريدك المؤقت:**\n\n`{email}`\n\nاستخدم الأزرار بالأسفل للتحقق من الرسائل الواردة."
    await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "new_mail":
        email, sid_token = get_guerrilla_email()
        if email:
            context.user_data['email'] = email
            context.user_data['sid_token'] = sid_token
            keyboard = [
                [InlineKeyboardButton("🔄 تحديث الصندوق", callback_data="check_mail")],
                [InlineKeyboardButton("📧 بريد جديد", callback_data="new_mail")]
            ]
            await query.edit_message_text(
                f"✨ **تم إنشاء بريد جديد:**\n\n`{email}`",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            await query.message.reply_text("❌ حدث خطأ أثناء جلب البريد.")

    elif query.data == "check_mail":
        sid_token = context.user_data.get('sid_token')
        if not sid_token:
            await query.message.reply_text("⚠️ أرسل /start أولاً.")
            return

        mails = check_guerrilla_messages(sid_token)
        # الاستثناء من رسالة الترحيب التلقائية الخاصة بالخدمة
        filtered_mails = [m for m in mails if m.get('mail_from') != 'no-reply@guerrillamail.com']

        if not filtered_mails:
            await query.answer("📭 لا توجد رسائل جديدة حتى الآن.", show_alert=True)
        else:
            for mail in filtered_mails:
                sender = mail.get('mail_from', 'غير معروف')
                subject = mail.get('mail_subject', 'بدون عنوان')
                excerpt = mail.get('mail_excerpt', 'لا يوجد نص')
                
                text_msg = f"📩 **رسالة جديدة!**\n\n**من:** `{sender}`\n**الموضوع:** {subject}\n\n**محتوى الرسالة:**\n{excerpt}"
                await query.message.reply_text(text_msg, parse_mode="Markdown")

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    
    print("Bot is working successfully...")
    app.run_polling()

if __name__ == '__main__':
    main()

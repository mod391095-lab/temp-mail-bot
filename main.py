import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# ضع توكن البوت هنا
TELEGRAM_TOKEN = "8913527401:AAFoyDX3p3WaHp8wIz1lDxAYFukNKglkDpU"

# الحصول على بريد عشوائي من 1SecMail API
def get_random_email():
    url = "https://www.1secmail.com/api/v1/?action=genRandomMailbox&count=1"
    response = requests.get(url)
    if response.status_code == 200 and response.json():
        return response.json()[0]
    return None

# جلب الرسائل الواردة
def check_messages(login, domain):
    url = f"https://www.1secmail.com/api/v1/?action=getMessages&login={login}&domain={domain}"
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    return []

# قراءة محتوى رسالة محددة
def read_message(login, domain, msg_id):
    url = f"https://www.1secmail.com/api/v1/?action=readMessage&login={login}&domain={domain}&id={msg_id}"
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📧 إنشاء بريد جديد", callback_data="gen_email")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "أهلاً بك! اضغط على الزر أدناه للحصول على بريد إلكتروني وهمي مؤقت:",
        reply_markup=reply_markup
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "gen_email":
        email = get_random_email()
        if not email:
            await query.edit_message_text("حدث خطأ أثناء إنشاء البريد، حاول مجدداً.")
            return

        login, domain = email.split("@")
        context.user_data["login"] = login
        context.user_data["domain"] = domain

        keyboard = [
            [InlineKeyboardButton("🔄 فحص صندوق الوارد", callback_data="check_inbox")],
            [InlineKeyboardButton("📧 بريد جديد", callback_data="gen_email")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            f"إليك بريدك المؤقت:\n`{email}`\n\nاستخدم هذا البريد لاستقبال الرسائل ثم اضغط **فحص صندوق الوارد**.",
            parse_mode="Markdown",
            reply_markup=reply_markup
        )

    elif query.data == "check_inbox":
        login = context.user_data.get("login")
        domain = context.user_data.get("domain")

        if not login or not domain:
            await query.edit_message_text("يرجى إنشاء بريد إلكتروني أولاً.")
            return

        messages = check_messages(login, domain)

        if not messages:
            keyboard = [
                [InlineKeyboardButton("🔄 إعادة الفحص", callback_data="check_inbox")],
                [InlineKeyboardButton("📧 بريد جديد", callback_data="gen_email")]
            ]
            await query.edit_message_text(
                f"لا توجد رسائل جديدة بعد لـ:\n`{login}@{domain}`",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            for msg in messages[:3]: # قراءة أول 3 رسائل فقط
                full_msg = read_message(login, domain, msg["id"])
                if full_msg:
                    text_body = full_msg.get("textBody", "لا يوجد محتوى نصي.")
                    response_text = (
                        f"📬 **رسالة جديدة!**\n\n"
                        f"**من:** `{full_msg.get('from')}`\n"
                        f"**الموضوع:** {full_msg.get('subject')}\n\n"
                        f"**المحتوى:**\n{text_body[:1000]}"
                    )
                    await query.message.reply_text(response_text, parse_mode="Markdown")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("بوت الإيميلات يعمل الآن...")
    app.run_polling()
                  

import requests, pyotp, random, string, secrets, time, threading
from flask import Flask, request
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = "9208692238:AAEjEPIUh4JBMg-GXhMvw8ibW1Emc3mWkF8"
ADMIN_PASSWORD = "01011979"
user_mails = {}
user_waiting = {}

KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("🛒 Buy Now"), KeyboardButton("🔑 Mail Code")],
        [KeyboardButton("🔮 2FA Code")],
        [KeyboardButton("💸 Deposit"), KeyboardButton("🎯 Dashboard")],
        [KeyboardButton("🦄 Support")],
    ],
    resize_keyboard=True
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ADVANCE — Mail • IP • 2FA\n\nস্বাগতম! নিচ থেকে একটা অপশন বেছে নাও 👇", reply_markup=KEYBOARD)

async def hotmail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        r = requests.get("https://api.mail.tm/domains", timeout=10).json()
        domain = r['hydra:member'][0]['domain']
        name = ''.join(random.choices(string.ascii_lowercase, k=8))
        email = f"{name}@{domain}"
        password = secrets.token_hex(6)
        requests.post("https://api.mail.tm/accounts", json={"address": email, "password": password}, timeout=10)
        t = requests.post("https://api.mail.tm/token", json={"address": email, "password": password}, timeout=10).json()
        user_mails[update.effective_user.id] = {"email": email, "password": password, "token": t.get('token')}
        await update.message.reply_text(f"📧 তোমার মেইল:\n{email}\n\nএখন কোড আসলে ইনবক্সে দেখতে পাবা", reply_markup=KEYBOARD)
    except:
        await update.message.reply_text("আবার চেষ্টা করো", reply_markup=KEYBOARD)

async def inbox(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in user_mails:
        await update.message.reply_text("আগে 🔑 Mail Code চাপ দাও", reply_markup=KEYBOARD)
        return
    token = user_mails[uid]['token']
    headers = {"Authorization": f"Bearer {token}"}
    try:
        msgs = requests.get("https://api.mail.tm/messages", headers=headers, timeout=10).json()
        members = msgs.get('hydra:member', [])
        if not members:
            await update.message.reply_text("এখনো কোড আসে নাই, ১০ সেকেন্ড পর আবার চাপ দাও", reply_markup=KEYBOARD)
            return
        txt = "📩 কোড আসছে:\n\n"
        for m in members[:3]:
            detail = requests.get(f"https://api.mail.tm/messages/{m['id']}", headers=headers, timeout=10).json()
            txt += f"From: {m['from']['address']}\nSub: {m['subject']}\n\n{detail.get('text','')[:600]}\n---\n"
        await update.message.reply_text(txt, reply_markup=KEYBOARD)
    except:
        await update.message.reply_text("ইনবক্স লোড হচ্ছে না", reply_markup=KEYBOARD)

async def send_2fa(update, key):
    try:
        totp = pyotp.TOTP(key.replace(" ", ""))
        code = totp.now()
        remain = 30 - (int(time.time()) % 30)
        await update.message.reply_text(f"👨‍💻 Code : {code} 🛡️\n⏳ আরও {remain} সেকেন্ড পর পরিবর্তন হবে।", reply_markup=KEYBOARD)
    except:
        await update.message.reply_text("KEY ভুল!", reply_markup=KEYBOARD)

async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    uid = update.effective_user.id
    if user_waiting.get(uid):
        user_waiting[uid] = False
        await send_2fa(update, text)
        return
    if text == "🔮 2FA Code":
        user_waiting[uid] = True
        await update.message.reply_text("⚙️ আপনার 2FA KEY টি দিন:", reply_markup=KEYBOARD)
    elif text == "🔑 Mail Code":
        await hotmail(update, context)
    elif text == "🛒 Buy Now":
        await update.message.reply_text("🛒 Buy করতে 🦄 Support এ মেসেজ দাও", reply_markup=KEYBOARD)
    elif text == "💸 Deposit":
        await update.message.reply_text("💸 Deposit এর জন্য Admin এর সাথে যোগাযোগ করো", reply_markup=KEYBOARD)
    elif text == "🎯 Dashboard":
        await update.message.reply_text("🎯 Dashboard\nমেইল: " + (user_mails.get(uid, {}).get('email','এখনো বানাও নাই')), reply_markup=KEYBOARD)
    elif text == "🦄 Support":
        await update.message.reply_text("🦄 Support: Admin কে মেসেজ দাও", reply_markup=KEYBOARD)

web = Flask(__name__)
@web.route('/')
def home():
    return "Bot চলতেছে ✅ /admin এ যাও"
@web.route('/admin', methods=['GET','POST'])
def web_admin():
    if request.method == 'POST':
        if request.form.get('password') == ADMIN_PASSWORD:
            return f"<h2>👑 Admin Panel</h2><p>Total Mail: {len(user_mails)}</p><p>Bot চালু ✅</p>"
        return "পাসওয়ার্ড ভুল!"
    return "<h2>Admin Login</h2><form method='post'><input type='password' name='password'><button>Login</button></form>"
def run_web():
    web.run(host='0.0.0.0', port=8080)
threading.Thread(target=run_web).start()

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("hotmail", hotmail))
app.add_handler(CommandHandler("inbox", inbox))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_buttons))
print("Bot চালু ✅")
app.run_polling()

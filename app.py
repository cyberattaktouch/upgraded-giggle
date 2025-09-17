import telebot, re
from telebot.types import Message, CallbackQuery
from openai import OpenAI
from config import API_TOKEN, OPENAI_API_KEY, ADMINS, SADMIN
from keyboard import get_language_keyboard

bot = telebot.TeleBot(API_TOKEN, parse_mode='HTML')
client = OpenAI(api_key=OPENAI_API_KEY)
# User sozlamalari
user_settings = {}
fast_mode_users = set()

@bot.message_handler(commands=["add"])
def add_admin_handler(message: Message):
    if message.from_user.id not in SADMIN:
        return

    try:
        args = message.text.split()
        if len(args) != 2 or not args[1].isdigit():
            bot.reply_to(message, "❌ To‘g‘ri format: /add USER_ID")
            return

        new_admin_id = int(args[1])

        if new_admin_id in ADMINS:
            bot.reply_to(message, "⚠️ Bu user allaqachon admin.")
            return

        # ADMINS ro‘yxatini yangilash
        ADMINS.append(new_admin_id)

        # config.py faylini yangilash
        with open("config.py", "r", encoding="utf-8") as f:
            content = f.read()

        # Mavjud ADMINS ro‘yxatini yangilash (regex bilan)
        new_content = re.sub(
            r"ADMINS\s*=\s*\[.*?\]",
            f"ADMINS = {ADMINS}",
            content,
            flags=re.DOTALL
        )

        with open("config.py", "w", encoding="utf-8") as f:
            f.write(new_content)

        bot.reply_to(message, f"✅ {new_admin_id} admin sifatida qo‘shildi va config.py yangilandi.")

    except Exception as e:
        bot.reply_to(message, f"Xato: {e}")


@bot.callback_query_handler(func=lambda call: call.data == "toggle_emoji")
def toggle_emoji_handler(call: CallbackQuery):
    user_id = call.from_user.id
    if user_id not in ADMINS:
        return
    if user_id not in user_settings:
        bot.answer_callback_query(call.id, "Avval matn yuboring.")
        return
    # Toggle emoji setting
    current_emoji = user_settings[user_id].get("emoji", False)
    user_settings[user_id]["emoji"] = not current_emoji
    # Yangilangan klaviatura
    new_keyboard = get_language_keyboard(user_settings[user_id]["emoji"])
    try:
        bot.edit_message_reply_markup(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=new_keyboard
        )
    except Exception:
        # Fallback: yuborilgan xabarni o'chirib, yangisini yuborish
        bot.send_message(
            call.message.chat.id,
            "Qaysi tilga tarjima qilishim kerak?",
            reply_markup=new_keyboard
        )
    bot.answer_callback_query(call.id, "Emoji sozlamasi o'zgartirildi.")



# 🌐 Tarjima funksiyasi
def translate_text(text, target_lang, with_emoji=False):
    try:
        prompt = f"Translate the text into {target_lang}. If text is already in {target_lang}, keep it unchanged."
        if with_emoji:
            prompt += " Add 2 relevant emojis."

        resp = client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": text}
            ]
        )
        result = resp.choices[0].message.content.strip()
        return result
    except Exception as e:
        return f"Xato: {e}"

# 🌍 Tilni aniqlash
def detect_language(text):
    try:
        prompt = "Detect the language of this text. Answer ONLY ISO code like: uz, ru, en, es, pt, fr, de, kz, kg, tj."
        resp = client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": text}
            ]
        )
        lang_code = resp.choices[0].message.content.strip().lower()
        return lang_code
    except Exception:
        return "unknown"

# 🚀 /start
@bot.message_handler(commands=["start"])
def start_handler(message: Message):
    if message.from_user.id not in ADMINS:
        return
    bot.send_message(message.chat.id, "Marhamat, matningizni yuboring!")

# ⚡ /fast
@bot.message_handler(commands=["fast"])
def fast_handler(message: Message):
    if message.from_user.id not in ADMINS:
        return
    fast_mode_users.add(message.from_user.id)
    bot.send_message(message.chat.id, "✅ Fast rejim yoqildi. Har doim Uzbek tiliga tarjima qilinadi.")

# ✉️ Text qabul qilish
@bot.message_handler(content_types=["text"])
def text_handler(message: Message):
    if message.from_user.id not in ADMINS:
        return
    user_id = message.from_user.id

    # FAST rejim tekshirish
    if user_id in fast_mode_users:
        detected_lang = detect_language(message.text)

        if detected_lang == "uz":
            # Oddiy rejim
            user_settings[user_id] = {"emoji": False, "text": message.text}
            bot.send_message(
                message.chat.id,
                "Qaysi tilga tarjima qilishim kerak?",
                reply_markup=get_language_keyboard(False)
            )
        else:
            # Avtomatik Uzbek tiliga tarjima
            tarjima = translate_text(message.text, "uz", with_emoji=False)
            src_flag = flags.get(detected_lang, "🌍")
            result = f"{src_flag} -> 🇺🇿:\n<code>{tarjima}</code>"
            bot.send_message(message.chat.id, result)

    else:
        # Odatdagi rejim
        user_settings[user_id] = {"emoji": False, "text": message.text}
        bot.send_message(
            message.chat.id,
            "Qaysi tilga tarjima qilishim kerak?",
            reply_markup=get_language_keyboard(False)
        )

# 🌐 Inline tugmalar
@bot.callback_query_handler(func=lambda call: call.data.startswith("lang_"))
def lang_handler(call: CallbackQuery):
    user_id = call.from_user.id
    if user_id not in ADMINS:
        return

    if user_id not in user_settings:
        bot.answer_callback_query(call.id, "Avval matn yuboring.")
        return

    lang_map = {
        "uz": "Uzbek",
        "ru": "Russian",
        "en": "English",
        "es": "Spanish",
        "pt": "Portuguese",
        "fr": "French",
        "de": "German",
        "kz": "Kazakh",
        "kg": "Kyrgyz",
        "tj": "Tajik"
    }

    target_code = call.data.replace("lang_", "")
    target_lang = lang_map.get(target_code, target_code)
    source_text = user_settings[user_id]["text"]
    with_emoji = user_settings[user_id]["emoji"]

    # Tarjima
    translated = translate_text(source_text, target_lang, with_emoji)

    # Bayroqlar mapping
    src_lang = detect_language(source_text)
    src_flag = flags.get(src_lang, "🌍")
    tgt_flag = flags.get(target_code, "🌍")

    result = f"{src_flag} -> {tgt_flag}:\n<code>{translated}</code>"
    bot.send_message(call.message.chat.id, result)

# 🌍 Bayroqlar
flags = {
    "uz": "🇺🇿",
    "ru": "🇷🇺",
    "en": "🇬🇧",
    "es": "🇪🇸",
    "pt": "🇵🇹",
    "fr": "🇫🇷",
    "de": "🇩🇪",
    "kz": "🇰🇿",
    "kg": "🇰🇬",
    "tj": "🇹🇯"
}


if __name__ == "__main__":
    print("Bot ishga tushdi...")
    bot.infinity_polling()
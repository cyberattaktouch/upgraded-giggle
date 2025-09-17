from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_language_keyboard(emoji_mode=False):
    markup = InlineKeyboardMarkup(row_width=3)

    # Emoji toggle tugma
    markup.add(
        InlineKeyboardButton(
            f"Emojilar bilan: {'ON ✅' if emoji_mode else 'OFF ❌'}",
            callback_data="toggle_emoji"
        )
    )

    # Asosiy tillar
    langs = {
        "uz": "O‘zbek",
        "ru": "Русский",
        "en": "English",
        "es": "Español",
        "pt": "Português",
        "fr": "Français",
        "de": "Deutsch",
        "kz": "Қазақ",
        "kg": "Қырғыз",
        "tj": "Тоҷикӣ"
    }

    buttons = [InlineKeyboardButton(name, callback_data=f"lang_{code}") for code, name in langs.items()]
    markup.add(*buttons)

    return markup
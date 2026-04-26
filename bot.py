import telebot
from config import *
from logic import *
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=['start'])
def handle_start(message):
    bot.send_message(message.chat.id, "Привет! Я бот, который может показывать города на карте. Напиши /help для списка команд.")

@bot.message_handler(commands=['help'])
def handle_help(message):
    help_text = """
Доступные команды:

/show_city <название_города> - показать город на карте

/remember_city <название_города> - сохранить город в список

/show_my_cities - показать все сохраненные города на карте

/set_color <цвет> - установить цвет по умолчанию для новых городов

/set_city_color <город> <цвет> - изменить цвет конкретного города

/colors - показать доступные цвета

/get_city_color <город> - узнать цвет сохраненного города

/clear_cities - очистить список сохраненных городов

Доступные цвета: red, green, blue, yellow, purple, orange, cyan, magenta
    """
    bot.send_message(message.chat.id, help_text)

@bot.message_handler(commands=['colors'])
def show_colors(message):
    colors = manager.get_available_colors()
    colors_text = "Доступные цвета:\n"
    for color_code, color_name in colors.items():
        colors_text += f"{color_name} - {color_code}\n"
    bot.send_message(message.chat.id, colors_text)

@bot.message_handler(commands=['show_city'])
def handle_show_city(message):
    try:
        city_name = message.text.split()[1]
        default_color = manager.get_default_color(message.chat.id)
        manager.create_grapf(city_name + ".png", [(city_name, default_color)])
        with open(city_name + ".png", "rb") as photo:
            bot.send_photo(message.chat.id, photo)
    except IndexError:
        bot.send_message(message.chat.id, "Пожалуйста, укажите название города. Пример: /show_city Moscow")

@bot.message_handler(commands=['remember_city'])
def handle_remember_city(message):
    try:
        user_id = message.chat.id
        city_name = message.text.split()[1]
        default_color = manager.get_default_color(user_id)
        
        if manager.add_city(user_id, city_name, default_color):
            bot.send_message(message.chat.id, f'Город {city_name} успешно сохранен с цветом {default_color}!')
        else:
            bot.send_message(message.chat.id, 'Такого города я не знаю. Убедись, что он написан на английском!')
    except IndexError:
        bot.send_message(message.chat.id, "Пожалуйста, укажите название города. Пример: /remember_city Moscow")

@bot.message_handler(commands=['show_my_cities'])
def handle_show_visited_cities(message):
    cities_with_colors = manager.select_cities_with_colors(message.chat.id)
    
    if not cities_with_colors:
        bot.send_message(message.chat.id, "У вас пока нет сохраненных городов. Используйте команду /remember_city <город>")
        return
    
    manager.create_grapf(f"user_{message.chat.id}_cities.png", cities_with_colors)
    with open(f"user_{message.chat.id}_cities.png", "rb") as photo:
        bot.send_photo(message.chat.id, photo)
    
    cities_list = "\n".join([f"• {city} ({color})" for city, color in cities_with_colors])
    bot.send_message(message.chat.id, f"Ваши города:\n{cities_list}")

@bot.message_handler(commands=['set_color'])
def set_default_color(message):
    try:
        color = message.text.split()[1].lower()
        available_colors = manager.get_available_colors()
        
        if color in available_colors:
            manager.set_default_color(message.chat.id, color)
            bot.send_message(message.chat.id, f"Цвет по умолчанию для новых городов установлен на {available_colors[color]}!")
        else:
            bot.send_message(message.chat.id, f"Недопустимый цвет. Доступные цвета: {', '.join(available_colors.keys())}")
    except IndexError:
        bot.send_message(message.chat.id, "Пожалуйста, укажите цвет. Пример: /set_color red")

@bot.message_handler(commands=['set_city_color'])
def set_city_color(message):
    try:
        parts = message.text.split()
        if len(parts) < 3:
            bot.send_message(message.chat.id, "Использование: /set_city_color <город> <цвет>")
            return
        
        city_name = parts[1]
        color = parts[2].lower()
        available_colors = manager.get_available_colors()
        
        if color not in available_colors:
            bot.send_message(message.chat.id, f"Недопустимый цвет. Доступные цвета: {', '.join(available_colors.keys())}")
            return

        user_cities = manager.select_cities(message.chat.id)
        if city_name not in user_cities:
            bot.send_message(message.chat.id, f"Город {city_name} не найден в вашем списке. Сначала добавьте его через /remember_city")
            return
        
        if manager.update_city_color(message.chat.id, city_name, color):
            bot.send_message(message.chat.id, f"Цвет города {city_name} изменен на {available_colors[color]}!")
            handle_show_visited_cities(message)
        else:
            bot.send_message(message.chat.id, "Не удалось изменить цвет города")
    except Exception as e:
        bot.send_message(message.chat.id, f"Ошибка: {str(e)}")

@bot.message_handler(commands=['get_city_color'])
def get_city_color(message):
    try:
        city_name = message.text.split()[1]
        color = manager.get_city_color(message.chat.id, city_name)
        available_colors = manager.get_available_colors()
        
        if color:
            bot.send_message(message.chat.id, f"Город {city_name} отображается цветом {available_colors.get(color, color)}")
        else:
            bot.send_message(message.chat.id, f"Город {city_name} не найден в вашем списке")
    except IndexError:
        bot.send_message(message.chat.id, "Пожалуйста, укажите город. Пример: /get_city_color Moscow")

@bot.message_handler(commands=['clear_cities'])
def clear_cities(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("Да", callback_data="clear_yes"),
               InlineKeyboardButton("Нет", callback_data="clear_no"))
    bot.send_message(message.chat.id, "Вы уверены, что хотите удалить все сохраненные города?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    if call.data == "clear_yes":
        conn = sqlite3.connect(DATABASE)
        with conn:
            conn.execute('DELETE FROM users_cities WHERE user_id = ?', (call.message.chat.id,))
            conn.commit()
        bot.send_message(call.message.chat.id, "Все города удалены из вашего списка!")
    elif call.data == "clear_no":
        bot.send_message(call.message.chat.id, "Операция отменена")

@bot.message_handler(commands=['interactive_city'])
def interactive_city(message):
    """Интерактивное добавление города с выбором цвета"""
    markup = ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    buttons = [KeyboardButton(f"/remember_city {city}") for city in ['Moscow', 'London', 'Paris', 'New York', 'Tokyo', 'Beijing']]
    markup.add(*buttons)
    bot.send_message(message.chat.id, "Выберите город или введите свой:", reply_markup=markup)
    

if __name__=="__main__":
    manager = DB_Map(DATABASE)
    bot.polling()

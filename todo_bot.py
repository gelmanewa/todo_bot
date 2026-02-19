import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from datetime import datetime
import json
import os

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен от BotFather
TOKEN = "8562856593:AAFYQ8HxkzALaO3NmsiiV5zFqPURrXTFXR8"

# Файл для хранения задач
DATA_FILE = "tasks.json"

# Эмодзи для приоритетов
PRIORITY_EMOJI = {
    'high': '🔴',
    'medium': '🟡',
    'low': '🔵'
}

def load_tasks():
    """Загружает задачи из файла"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_tasks(tasks):
    """Сохраняет задачи в файл"""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)

def get_main_keyboard():
    """Главное инлайн-меню (кнопки в сообщении)"""
    keyboard = [
        [InlineKeyboardButton("📋 Активные задачи", callback_data='list_active')],
        [InlineKeyboardButton("✅ Выполненные", callback_data='list_done')],
        [InlineKeyboardButton("❓ Помощь", callback_data='help')]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_reply_keyboard():
    """Постоянная клавиатура внизу"""
    keyboard = [
        ["📋 Мои задачи", "➕ Добавить"],
        ["❓ Помощь"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    user = update.effective_user
    
    # Отправляем приветствие и показываем клавиатуру внизу
    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        "📋 **Todo-бот поможет не забыть о важных делах**\n\n"
        "Используй кнопки внизу 👇",
        reply_markup=get_reply_keyboard(),
        parse_mode='Markdown'
    )

async def show_active_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: str, tasks: dict):
    """Показывает активные задачи"""
    if user_id in tasks and tasks[user_id]:
        active_tasks = [t for t in tasks[user_id] if not t.get('done', False)]
        
        if active_tasks:
            # Сортируем по дате (сначала срочные)
            active_tasks.sort(key=lambda x: x.get('deadline', '9999-99-99'))
            
            text = "📋 **Активные задачи:**\n\n"
            keyboard = []
            
            for i, task in enumerate(active_tasks, 1):
                # Добавляем эмодзи приоритета
                priority = task.get('priority', 'medium')
                priority_emoji = PRIORITY_EMOJI.get(priority, '⚪')
                
                # Дедлайн
                deadline = task.get('deadline', 'Без срока')
                
                # Проверяем, просрочена ли задача
                status = ""
                if deadline != 'Без срока':
                    try:
                        deadline_date = datetime.strptime(deadline, '%d.%m.%Y')
                        if deadline_date < datetime.now():
                            status = " ⚠️ ПРОСРОЧЕНО!"
                    except:
                        pass
                
                text += f"{i}. {priority_emoji} **{task['title']}**\n"
                text += f"   📅 Дедлайн: {deadline}{status}\n"
                
                # Кнопки для каждой задачи
                keyboard.append([
                    InlineKeyboardButton(
                        f"✅ Выполнить: {task['title'][:20]}", 
                        callback_data=f"done_{i-1}"
                    )
                ])
            
            keyboard.append([InlineKeyboardButton("🏠 Главное меню", callback_data='main')])
            
            # Проверяем, откуда пришёл вызов (из сообщения или из callback)
            if hasattr(update, 'message') and update.message:
                await update.message.reply_text(
                    text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='Markdown'
                )
            else:
                await update.callback_query.edit_message_text(
                    text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='Markdown'
                )
        else:
            msg = "🎉 У тебя нет активных задач!"
            if hasattr(update, 'message') and update.message:
                await update.message.reply_text(msg)
            else:
                await update.callback_query.edit_message_text(msg)
    else:
        msg = "📭 У тебя пока нет задач. Нажми «➕ Добавить»!"
        if hasattr(update, 'message') and update.message:
            await update.message.reply_text(msg)
        else:
            await update.callback_query.edit_message_text(msg)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатия на инлайн-кнопки"""
    query = update.callback_query
    await query.answer()
    
    user_id = str(update.effective_user.id)
    tasks = load_tasks()
    
    if query.data == 'list_active':
        await show_active_tasks(update, context, user_id, tasks)
    
    elif query.data == 'list_done':
        # Показываем выполненные задачи
        if user_id in tasks and tasks[user_id]:
            done_tasks = [t for t in tasks[user_id] if t.get('done', False)]
            
            if done_tasks:
                text = "✅ **Выполненные задачи:**\n\n"
                for i, task in enumerate(done_tasks, 1):
                    completed_date = task.get('completed_date', '')
                    text += f"{i}. ~~{task['title']}~~ _{completed_date}_\n"
                
                keyboard = [[InlineKeyboardButton("🗑 Очистить выполненные", callback_data='clear_done')],
                           [InlineKeyboardButton("🏠 Главное меню", callback_data='main')]]
                
                await query.edit_message_text(
                    text,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='Markdown'
                )
            else:
                await query.edit_message_text("Пока нет выполненных задач")
        else:
            await query.edit_message_text("Пока нет выполненных задач")
    
    elif query.data == 'help':
        help_text = (
            "❓ **Как пользоваться ботом:**\n\n"
            "➕ **Добавить задачу** — нажми кнопку внизу\n"
            "   • Сначала введи название\n"
            "   • Потом дедлайн (можно пропустить)\n"
            "   • Выбери приоритет\n\n"
            "📋 **Мои задачи** — все невыполненные\n"
            "   • Просроченные помечаются ⚠️\n"
            "   • Можно отметить выполненное\n\n"
            "💡 **Совет:** Добавляй дедлайны, чтобы ничего не забыть!"
        )
        await query.edit_message_text(
            help_text,
            parse_mode='Markdown'
        )
    
    elif query.data == 'main':
        await query.edit_message_text(
            "Главное меню:",
            reply_markup=get_main_keyboard()
        )
    
    elif query.data.startswith('done_'):
        # Отмечаем задачу как выполненную
        task_index = int(query.data.split('_')[1])
        
        if user_id in tasks:
            # Находим активные задачи
            active_tasks = [t for t in tasks[user_id] if not t.get('done', False)]
            if task_index < len(active_tasks):
                # Отмечаем задачу
                task_to_complete = active_tasks[task_index]
                for t in tasks[user_id]:
                    if t['title'] == task_to_complete['title'] and not t.get('done', False):
                        t['done'] = True
                        t['completed_date'] = datetime.now().strftime("%d.%m.%Y")
                        break
                
                save_tasks(tasks)
                await query.edit_message_text(
                    f"✅ Задача «{task_to_complete['title']}» выполнена!"
                )
    
    elif query.data == 'clear_done':
        # Очищаем выполненные задачи
        if user_id in tasks:
            tasks[user_id] = [t for t in tasks[user_id] if not t.get('done', False)]
            save_tasks(tasks)
        
        await query.edit_message_text("🗑 История выполненных задач очищена")
    
    elif query.data.startswith('priority_'):
        # Выбор приоритета при добавлении задачи
        priority = query.data.split('_')[1]
        
        if 'adding_task' in context.user_data:
            context.user_data['adding_task']['priority'] = priority
            
            # Сохраняем задачу
            user_id = str(update.effective_user.id)
            tasks = load_tasks()
            
            if user_id not in tasks:
                tasks[user_id] = []
            
            new_task = {
                'title': context.user_data['adding_task']['title'],
                'deadline': context.user_data['adding_task'].get('deadline', 'Без срока'),
                'priority': priority,
                'done': False,
                'created_date': datetime.now().strftime("%d.%m.%Y")
            }
            
            tasks[user_id].append(new_task)
            save_tasks(tasks)
            
            # Очищаем состояние
            del context.user_data['adding_task']
            
            # Подтверждение
            priority_text = {
                'high': '🔴 Высокий',
                'medium': '🟡 Средний',
                'low': '🔵 Низкий'
            }.get(priority, 'Средний')
            
            await query.edit_message_text(
                f"✅ **Задача добавлена!**\n\n"
                f"📌 {new_task['title']}\n"
                f"📅 Дедлайн: {new_task['deadline']}\n"
                f"⚡ Приоритет: {priority_text}\n\n"
                f"Что дальше?",
                reply_markup=get_main_keyboard(),
                parse_mode='Markdown'
            )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает текстовые сообщения"""
    text = update.message.text
    user_id = str(update.effective_user.id)
    
    # Обработка кнопок из постоянного меню
    if text == "📋 Мои задачи":
        tasks = load_tasks()
        await show_active_tasks(update, context, user_id, tasks)
        return
    
    elif text == "➕ Добавить":
        context.user_data['adding_task'] = {'step': 'title'}
        await update.message.reply_text(
            "✏️ **Добавление новой задачи**\n\n"
            "Напиши название задачи:",
            parse_mode='Markdown'
        )
        return
    
    elif text == "❓ Помощь":
        await update.message.reply_text(
            "❓ **Как пользоваться ботом:**\n\n"
            "• Нажми «➕ Добавить» и введи задачу\n"
            "• Потом укажи дедлайн (или пропусти)\n"
            "• Выбери приоритет\n"
            "• Готово!\n\n"
            "Все задачи сохраняются и не пропадают после перезапуска.",
            parse_mode='Markdown'
        )
        return
    
    # Проверяем, в процессе ли добавления задачи
    if 'adding_task' in context.user_data:
        step = context.user_data['adding_task'].get('step')
        
        if step == 'title':
            # Сохраняем название задачи
            context.user_data['adding_task']['title'] = text
            context.user_data['adding_task']['step'] = 'deadline'
            
            await update.message.reply_text(
                "📅 Теперь укажи дедлайн (в формате ДД.ММ.ГГГГ)\n"
                "Или отправь «пропустить», если срока нет:"
            )
        
        elif step == 'deadline':
            # Сохраняем дедлайн
            if text.lower() == 'пропустить':
                context.user_data['adding_task']['deadline'] = 'Без срока'
            else:
                try:
                    # Проверяем формат даты
                    datetime.strptime(text, '%d.%m.%Y')
                    context.user_data['adding_task']['deadline'] = text
                except ValueError:
                    await update.message.reply_text(
                        "❌ Неправильный формат даты!\n"
                        "Используй формат ДД.ММ.ГГГГ, например: 25.12.2024\n"
                        "Или отправь «пропустить»:"
                    )
                    return
            
            # Спрашиваем приоритет
            priority_keyboard = [
                [InlineKeyboardButton("🔴 Высокий", callback_data='priority_high')],
                [InlineKeyboardButton("🟡 Средний", callback_data='priority_medium')],
                [InlineKeyboardButton("🔵 Низкий", callback_data='priority_low')]
            ]
            
            await update.message.reply_text(
                "⚡ Выбери приоритет задачи:",
                reply_markup=InlineKeyboardMarkup(priority_keyboard)
            )

def main():
    """Запуск бота"""
    # Создаем приложение
    application = Application.builder().token(TOKEN).build()
    
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Запускаем бота
    print("🤖 Todo-бот запущен и готов к работе!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
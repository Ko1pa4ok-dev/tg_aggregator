import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from dotenv import load_dotenv
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.types import BufferedInputFile
from aiogram.types import MessageReactionUpdated

# Импорты модулей базы данных
from database.connection import init_db
from database.requests import add_user, add_message, get_messages_by_period, add_reaction

# Настраиваем формат вывода логов в консоль
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Загрузка переменных окружения
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", 0))
PROXY_URL = os.getenv("PROXY_URL")

# Инициализация бота с прокси и диспетчера
session = AiohttpSession(proxy=PROXY_URL) if PROXY_URL else None
bot = Bot(token=TOKEN, session=session)
dp = Dispatcher()

# Обработчик команды /start
@dp.message(Command("start"))
async def start_command(message: types.Message):
    add_user(message.from_user.id, message.from_user.username)
    await message.answer("Привет! Я готов сохранять ваши сообщения, медиафайлы и метаданные в базу данных.")

@dp.message(Command("export"))
async def export_handler(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав администратора.")
        return

    # Разбираем аргументы команды, например: /export 7 -100123456
    args = message.text.split()
    days = 7
    target_chat_id = None

    if len(args) > 1:
        try:
            days = int(args[1])
        except ValueError:
            pass
            
    if len(args) > 2:
        try:
            target_chat_id = int(args[2])
        except ValueError:
            pass

    messages = get_messages_by_period(days=days, chat_id=target_chat_id)
    if not messages:
        await message.answer(f"За выбранный период ({days} дн.) сообщений не найдено.")
        return

    # Формируем текст файла отчета с метаданными
    report_lines = [f"=== ОТЧЕТ ЗА {days} ДНЕЙ (Чат: {target_chat_id if target_chat_id else 'Все чаты'}) ===\n\n"]
    for msg in messages:
        chat_name = getattr(msg, 'chat_title', 'Неизвестный чат')
        media_info = f" [Медиа: {msg.media_type}]" if msg.media_type else ""
        text_content = msg.text or ""
        line = f"[{msg.created_at}] Чат: {chat_name} (ID: {msg.chat_id}) | User ID: {msg.user_id}{media_info}: {text_content}\n"
        report_lines.append(line)
    
    report_text = "".join(report_lines)
    file_bytes = report_text.encode("utf-8")
    document_file = BufferedInputFile(file_bytes, filename="messages_report.txt")
    
    await message.answer_document(
        document=document_file,
        caption=f"📁 Выгрузка успешно сформирована (дней: {days})"
    )

# Универсальный обработчик текста, фото и документов
@dp.message(F.text | F.photo | F.document)
async def aggregate_messages(message: types.Message):
    try:
        # 1. Фиксируем пользователя и получаем его объект из базы (для получения внутреннего id под ForeignKey)
        db_user = add_user(message.from_user.id, message.from_user.username)
        if not db_user:
            raise Exception("Не удалось зарегистрировать пользователя в базе данных.")
        
        # 2. Извлекаем текст или подпись к медиа
        text = message.text or message.caption or ""
        
        # 3. Определяем тип медиа
        media_type = None
        media_file_id = None
        if message.photo:
            media_type = "photo"
            media_file_id = message.photo[-1].file_id  # Самое качественное фото
        elif message.document:
            media_type = "document"
            media_file_id = message.document.file_id

        # 4. Метаданные чата
        chat_id = message.chat.id
        chat_title = message.chat.title or f"Private: {message.from_user.username}"
        
        # 5. Сохраняем в базу с реальным временем сообщения (message.date) и внешним ключом пользователя
        add_message(
            user_id=db_user.id,
            chat_id=chat_id,
            chat_title=chat_title,
            text=text,
            message_date=message.date,
            media_type=media_type,
            media_file_id=media_file_id,
            message_id=message.message_id
        )
        
        logging.info(f"Сообщение от пользователя {message.from_user.username} успешно сохранено.")
        await message.answer("Сообщение и метаданные успешно записаны в PostgreSQL!")

    except Exception as e:
        # Логируем полный стек ошибки через logger.exception (как просил наставник)
        logging.exception("Ошибка при сохранении сообщения в базу данных:")
        # Пользователю говорим об ошибке, а не об успехе
        await message.answer("Произошла ошибка при сохранении сообщения в базу данных.")

# Обработчик изменения реакций на сообщения
@dp.message_reaction()
async def on_message_reaction(reaction: MessageReactionUpdated):
    try:
        message_id = reaction.message_id
        # Проверяем, появились ли новые реакции
        if reaction.new_reaction:
            # Берем эмодзи первой новой реакции
            emoji = reaction.new_reaction[0].emoji
            # Вызываем функцию сохранения в базу данных
            add_reaction(message_id=message_id, reaction_emoji=emoji)
            logging.info(f"Реакция '{emoji}' для сообщения {message_id} успешно сохранена.")
    except Exception as e:
        logging.error(f"Ошибка при обработке реакции: {e}")
# Главная функция запуска
async def main():
    init_db()  # Создает таблицы при запуске
    logging.info("Бот запущен и подключен к базе данных!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Бот выключен")
from database.connection import SessionLocal
from database.models import User, Message
from datetime import datetime, timedelta
import logging

def get_messages_by_period(days=7, chat_id=None):
    session = SessionLocal()
    try:
        # Выбираем сообщения, созданные за последние N дней
        time_threshold = datetime.now() - timedelta(days=days)
        query = session.query(Message).filter(Message.created_at >= time_threshold)
        
        # Если передан конкретный chat_id, фильтруем дополнительно по нему
        if chat_id is not None:
            query = query.filter(Message.chat_id == chat_id)
            
        messages = query.all()
        return messages
    except Exception as e:
        logging.error(f"Ошибка при получении сообщений: {e}")
        return []
    finally:
        session.close()  # Гарантированное закрытие соединения
    
# Функция для сохранения пользователя
def add_user(telegram_id, username):
    session = SessionLocal()
    try:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            user = User(telegram_id=telegram_id, username=username)
            session.add(user)
            session.commit()
            
        session.expunge(user)
        return user
    except Exception as e:
        session.rollback()
        logging.error(f"Ошибка при добавлении пользователя: {e}")
        return None
    finally:
        session.close()  # Гарантированное закрытие соединения

# Функция для сохранения сообщения
def add_message(user_id, chat_id, chat_title, text, message_date, media_type=None, media_file_id=None, message_id=None):
    session = SessionLocal()
    try:
        new_message = Message(
            user_id=user_id,
            chat_id=chat_id,
            chat_title=chat_title,
            text=text,
            media_type=media_type,
            media_file_id=media_file_id,
            created_at=message_date,
            message_id=message_id  # <--- сохраняем сюда
        )
        session.add(new_message)
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Ошибка при сохранении сообщения: {e}")
        raise e
    finally:
        session.close()
        # Функция для сохранения или обновления реакции на сообщение
def add_reaction(message_id, reaction_emoji):
    session = SessionLocal()
    try:
        # Ищем сообщение в базе по его ID в Telegram (или по вашему первичному ключу)
        # Предполагается, что в модели Message есть поле message_id (айди сообщения в чате) и reactions
        message = session.query(Message).filter_by(message_id=message_id).first()
        
        if message:
            message.reactions = reaction_emoji  # Сохраняем/обновляем реакцию
            session.commit()
            logging.info(f"Реакция '{reaction_emoji}' для сообщения {message_id} успешно сохранена.")
        else:
            logging.warning(f"Сообщение с id {message_id} не найдено в базе для сохранения реакции.")
    except Exception as e:
        session.rollback()
        logging.error(f"Ошибка при сохранении реакции в базу данных: {e}")
        raise e
    finally:
        session.close()
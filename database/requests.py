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
        return user
    except Exception as e:
        session.rollback()
        logging.error(f"Ошибка при добавлении пользователя: {e}")
        return None
    finally:
        session.close()  # Гарантированное закрытие соединения

# Функция для сохранения сообщения
def add_message(user_id, chat_id, chat_title, text, message_date, media_type=None, media_file_id=None):
    session = SessionLocal()
    try:
        new_message = Message(
            user_id=user_id,              # Внутренний id пользователя (связь ForeignKey)
            chat_id=chat_id,
            chat_title=chat_title,
            text=text,
            media_type=media_type,
            media_file_id=media_file_id,
            created_at=message_date       # Реальное время из Telegram (message.date)
        )
        session.add(new_message)
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Ошибка при сохранении сообщения в базу данных: {e}")
        raise e  # Пробрасываем ошибку дальше, чтобы main.py мог корректно ее поймать через logger.exception
    finally:
        session.close()
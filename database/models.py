from sqlalchemy import Column, Integer, String, DateTime, Text, BigInteger, ForeignKey
from sqlalchemy.orm import relationship
from database.connection import Base

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, index=True)
    username = Column(String, nullable=True)

    # Связь с сообщениями для SQLAlchemy
    messages = relationship("Message", back_populates="user")

class Message(Base):
    __tablename__ = 'messages'

    id = Column(Integer, primary_key=True, index=True)
    # Делаем user_id внешним ключом, ссылающимся на id таблицы users
    user_id = Column(Integer, ForeignKey('users.id'), index=True)
    
    chat_id = Column(BigInteger, index=True)         # ID чата/группы
    chat_title = Column(String, nullable=True)       # Название чата
    text = Column(Text, nullable=True)               # Текст сообщения
    media_type = Column(String, nullable=True)       # Тип медиа
    media_file_id = Column(String, nullable=True)    # Telegram file_id
    created_at = Column(DateTime)                    # Реальное время из Telegram (message.date)
    reactions = Column(String, nullable=True)        # Реакции на сообщение
    message_id = Column(Integer, unique=True, index=True)

    # Обратная связь
    user = relationship("User", back_populates="messages")
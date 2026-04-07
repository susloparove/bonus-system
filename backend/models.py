from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    phone = Column(String, unique=True, index=True)
    name = Column(String)  # ? мнбне онке
    password = Column(String)
    role = Column(String)

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True)
    phone = Column(String, unique=True, index=True)
    name = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    bonuses = relationship("Bonus", back_populates="client")

class Bonus(Base):
    __tablename__ = "bonuses"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    balance = Column(Integer, default=0)

    client = relationship("Client", back_populates="bonuses")

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    type = Column(String)
    amount = Column(Integer)
    bonus_amount = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

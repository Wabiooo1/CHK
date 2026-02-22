from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Integer, String, Float
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String, nullable=True)
    is_vip = Column(Boolean, default=False)
    vip_until = Column(DateTime, nullable=True)
    credits = Column(Integer, default=25)
    free_credits_expire_at = Column(DateTime, nullable=True)   # L. Expiración créditos gratuitos
    cooldown_seconds = Column(Integer, default=3)
    total_checks = Column(Integer, default=0)
    live_checks = Column(Integer, default=0)
    dead_checks = Column(Integer, default=0)
    joined_at = Column(DateTime, default=datetime.utcnow)
    last_check = Column(DateTime, nullable=True)
    last_command_at = Column(DateTime, nullable=True)
    is_banned = Column(Boolean, default=False)                 # M. Ban de usuarios
    referred_by = Column(BigInteger, nullable=True)            # K. Sistema de referidos
    nick = Column(String, default="¿?")
    rank = Column(String, default="user")                      # user, seller, admin
    membership = Column(String, default="free user")           # free user, Premium
    antispam_limit = Column(Integer, default=60)
    referral_count = Column(Integer, default=0)


class Key(Base):
    __tablename__ = "keys"

    id = Column(Integer, primary_key=True)
    key_string = Column(String, unique=True, nullable=False)
    duration_days = Column(Integer, nullable=False)
    credits_amount = Column(Integer, nullable=True)            # J. Planes con créditos
    key_type = Column(String, default="vip")                   # "vip" | "credits" | "plan"
    plan_name = Column(String, nullable=True)                  # "PLAN-100", "PLAN-500", etc.
    is_used = Column(Boolean, default=False)
    used_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Bin(Base):
    __tablename__ = "bins"

    id = Column(Integer, primary_key=True)
    bin_number = Column(String(6), unique=True, nullable=False)
    brand = Column(String)
    type = Column(String)
    level = Column(String)
    bank = Column(String)
    country = Column(String)
    country_flag = Column(String)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger)
    amount = Column(Integer)
    type = Column(String)
    description = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)


class Chat(Base):
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True)
    chat_id = Column(BigInteger, unique=True, nullable=False)
    chat_type = Column(String(32), nullable=False)
    title = Column(String, nullable=True)
    last_seen_at = Column(DateTime, default=datetime.utcnow)


class CheckLog(Base):
    """Registro de cada chequeo realizado."""
    __tablename__ = "check_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False)
    gate = Column(String(32), nullable=False)
    cc_bin = Column(String(6), nullable=True)
    status = Column(String(32), nullable=False)  # LIVE, DEAD, ERROR, 3DS, etc.
    response = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

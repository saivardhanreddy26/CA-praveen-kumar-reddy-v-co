import enum

from sqlalchemy import Column, Integer, String
from app.database.base import Base
from app.models._enum_utils import pg_enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"      # firm owner / partner
    STAFF = "staff"      # CA / articled staff working engagements
    CLIENT = "client"    # client-portal login (optional)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)
    role = Column(pg_enum(UserRole, "user_role"), nullable=False, default=UserRole.STAFF)

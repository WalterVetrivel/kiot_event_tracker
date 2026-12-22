from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str]
    name: Mapped[str]
    hod_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", use_alter=True))

    hod: Mapped["User | None"] = relationship(foreign_keys=[hod_user_id], post_update=True)
    people: Mapped[list["User"]] = relationship(
        back_populates="department", foreign_keys="User.department_id"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str]
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    active: Mapped[bool] = mapped_column(default=True)
    ai_mode: Mapped[str] = mapped_column(default="groq")
    local_model: Mapped[str | None]

    department: Mapped[Department] = relationship(
        back_populates="people", foreign_keys=[department_id]
    )


class LoginSession(Base):
    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[str]

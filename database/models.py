"""Database models for audio file metadata."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


class AudioFile(Base):
    """Audio file metadata model."""

    __tablename__ = "audio_files"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    text_pattern: Mapped[str] = mapped_column(String(500), index=True, comment="Text pattern for matching")
    language: Mapped[str] = mapped_column(String(10), comment="Language code")
    file_path: Mapped[str] = mapped_column(String(500), comment="Path to audio file")
    description: Mapped[Optional[str]] = mapped_column(String(200), comment="Human-readable description")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, comment="Creation timestamp")

    def __repr__(self) -> str:
        return f"<AudioFile(id={self.id}, pattern='{self.text_pattern}', lang='{self.language}')>"


def init_database(database_url: str = "sqlite:///database/audio_files.db") -> None:
    """
    Initialize database and create tables.

    Args:
        database_url: SQLAlchemy database URL
    """
    engine = create_engine(database_url, echo=False)
    Base.metadata.create_all(engine)


def get_session(database_url: str = "sqlite:///database/audio_files.db") -> Session:
    """
    Get database session.

    Args:
        database_url: SQLAlchemy database URL

    Returns:
        SQLAlchemy session
    """
    engine = create_engine(database_url, echo=False)
    return Session(engine)

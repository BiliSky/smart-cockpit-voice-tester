"""Repository for audio file database operations."""

from typing import Optional
from pathlib import Path
from sqlalchemy import create_engine, or_
from sqlalchemy.orm import Session
from .models import Base, AudioFile


class AudioRepository:
    """Repository for managing audio file metadata."""

    def __init__(self, database_url: str = "sqlite:///database/audio_files.db"):
        """
        Initialize audio repository.

        Args:
            database_url: SQLAlchemy database URL
        """
        self.database_url = database_url

        # Ensure database directory exists
        if database_url.startswith("sqlite:///"):
            db_path = database_url.replace("sqlite:///", "")
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(database_url, echo=False)

        # Create tables if they don't exist
        Base.metadata.create_all(self.engine)

    def _get_session(self) -> Session:
        """Get database session."""
        return Session(self.engine)

    def create(
        self,
        text_pattern: str,
        language: str,
        file_path: str,
        description: Optional[str] = None
    ) -> AudioFile:
        """
        Add new audio file to database.

        Args:
            text_pattern: Text pattern for matching
            language: Language code
            file_path: Path to audio file
            description: Optional description

        Returns:
            Created AudioFile object
        """
        with self._get_session() as session:
            audio = AudioFile(
                text_pattern=text_pattern,
                language=language,
                file_path=file_path,
                description=description
            )
            session.add(audio)
            session.commit()
            session.refresh(audio)
            return audio

    def find_by_text(self, text: str, language: str, limit: int = 10) -> list[AudioFile]:
        """
        Find audio files matching text pattern.

        Uses fuzzy matching (LIKE query) to find relevant audio files.

        Args:
            text: Text to match
            language: Language code
            limit: Maximum number of results

        Returns:
            List of matching AudioFile objects
        """
        with self._get_session() as session:
            # Clean text for matching
            text_clean = text.strip().lower()

            # Build query with multiple matching strategies
            query = session.query(AudioFile).filter(
                AudioFile.language == language
            )

            # Try exact match first
            results = query.filter(
                AudioFile.text_pattern == text_clean
            ).limit(limit).all()

            if results:
                return results

            # Try partial match (LIKE)
            results = query.filter(
                or_(
                    AudioFile.text_pattern.like(f"%{text_clean}%"),
                    AudioFile.description.like(f"%{text_clean}%")
                )
            ).limit(limit).all()

            return results

    def find_by_id(self, audio_id: int) -> Optional[AudioFile]:
        """
        Find audio file by ID.

        Args:
            audio_id: Audio file ID

        Returns:
            AudioFile object or None if not found
        """
        with self._get_session() as session:
            return session.query(AudioFile).filter(
                AudioFile.id == audio_id
            ).first()

    def find_all(self, language: Optional[str] = None, limit: int = 100) -> list[AudioFile]:
        """
        Get all audio files, optionally filtered by language.

        Args:
            language: Optional language filter
            limit: Maximum number of results

        Returns:
            List of AudioFile objects
        """
        with self._get_session() as session:
            query = session.query(AudioFile)

            if language:
                query = query.filter(AudioFile.language == language)

            return query.limit(limit).all()

    def update(
        self,
        audio_id: int,
        text_pattern: Optional[str] = None,
        file_path: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[AudioFile]:
        """
        Update audio file metadata.

        Args:
            audio_id: Audio file ID
            text_pattern: New text pattern (optional)
            file_path: New file path (optional)
            description: New description (optional)

        Returns:
            Updated AudioFile object or None if not found
        """
        with self._get_session() as session:
            audio = session.query(AudioFile).filter(
                AudioFile.id == audio_id
            ).first()

            if not audio:
                return None

            if text_pattern is not None:
                audio.text_pattern = text_pattern
            if file_path is not None:
                audio.file_path = file_path
            if description is not None:
                audio.description = description

            session.commit()
            session.refresh(audio)
            return audio

    def delete(self, audio_id: int) -> bool:
        """
        Delete audio file from database.

        Args:
            audio_id: Audio file ID

        Returns:
            True if deleted, False if not found
        """
        with self._get_session() as session:
            audio = session.query(AudioFile).filter(
                AudioFile.id == audio_id
            ).first()

            if not audio:
                return False

            session.delete(audio)
            session.commit()
            return True

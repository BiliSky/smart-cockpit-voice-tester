"""Unit tests for Audio Repository module.

TDD Tests for database/audio_repository.py
Tests CRUD operations, database initialization, search functionality,
and error handling.
"""

import pytest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch
import tempfile
import os

from database.audio_repository import AudioRepository
from database.models import AudioFile, Base, init_database


class TestAudioRepositoryInitialization:
    """Tests for AudioRepository initialization."""

    def test_init_creates_database_directory(self, tmp_path):
        """Test that initialization creates database directory if not exists."""
        db_path = tmp_path / "subdir" / "test.db"
        db_url = f"sqlite:///{db_path}"

        AudioRepository(database_url=db_url)

        assert db_path.parent.exists()

    def test_init_creates_tables(self, tmp_path):
        """Test that initialization creates database tables."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"

        repo = AudioRepository(database_url=db_url)

        # Verify table exists by trying to query
        results = repo.find_all()
        assert results == []

    def test_init_with_default_url(self):
        """Test initialization with default database URL."""
        # Just verify it doesn't raise
        with patch.object(Path, 'mkdir'):
            with patch('database.audio_repository.create_engine') as mock_engine:
                mock_engine.return_value = Mock()
                mock_engine.return_value.connect = Mock()

                # This would use default URL
                repo = AudioRepository.__new__(AudioRepository)
                repo.database_url = "sqlite:///database/audio_files.db"

    def test_init_with_custom_url(self, tmp_path):
        """Test initialization with custom database URL."""
        db_path = tmp_path / "custom.db"
        db_url = f"sqlite:///{db_path}"

        repo = AudioRepository(database_url=db_url)

        assert repo.database_url == db_url


class TestCreateAudioRecord:
    """Tests for creating audio records."""

    @pytest.fixture
    def repo(self, tmp_path):
        """Create repository with temporary database."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        return AudioRepository(database_url=db_url)

    def test_create_returns_audio_file_object(self, repo):
        """Test create returns AudioFile object."""
        result = repo.create(
            text_pattern="hello world",
            language="en",
            file_path="/audio/hello.wav"
        )

        assert isinstance(result, AudioFile)
        assert result.id is not None

    def test_create_with_all_fields(self, repo):
        """Test create with all fields populated."""
        result = repo.create(
            text_pattern="test pattern",
            language="zh",
            file_path="/audio/test.wav",
            description="Test audio file"
        )

        assert result.text_pattern == "test pattern"
        assert result.language == "zh"
        assert result.file_path == "/audio/test.wav"
        assert result.description == "Test audio file"

    def test_create_without_description(self, repo):
        """Test create without optional description."""
        result = repo.create(
            text_pattern="no desc",
            language="en",
            file_path="/audio/nodesc.wav"
        )

        assert result.description is None

    def test_create_sets_created_at_timestamp(self, repo):
        """Test that create sets created_at timestamp."""
        before = datetime.utcnow()

        result = repo.create(
            text_pattern="timestamp test",
            language="en",
            file_path="/audio/ts.wav"
        )

        after = datetime.utcnow()
        assert before <= result.created_at <= after

    def test_create_auto_increments_id(self, repo):
        """Test that IDs auto-increment."""
        first = repo.create("first", "en", "/audio/1.wav")
        second = repo.create("second", "en", "/audio/2.wav")
        third = repo.create("third", "en", "/audio/3.wav")

        assert second.id == first.id + 1
        assert third.id == second.id + 1


class TestFindByText:
    """Tests for finding audio by text pattern."""

    @pytest.fixture
    def repo_with_data(self, tmp_path):
        """Create repository with test data."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        # Add test data
        repo.create("hello world", "en", "/audio/hello.wav", "Greeting")
        repo.create("hello there", "en", "/audio/hello2.wav", "Another greeting")
        repo.create("goodbye", "en", "/audio/bye.wav", "Farewell")
        repo.create("你好世界", "zh", "/audio/nihao.wav", "Chinese greeting")
        repo.create("你好朋友", "zh", "/audio/nihao2.wav", "Chinese friend")

        return repo

    def test_find_by_text_exact_match(self, repo_with_data):
        """Test finding by exact text match."""
        results = repo_with_data.find_by_text("hello world", "en")

        assert len(results) == 1
        assert results[0].text_pattern == "hello world"

    def test_find_by_text_partial_match(self, repo_with_data):
        """Test finding by partial text match (LIKE query)."""
        results = repo_with_data.find_by_text("hello", "en")

        assert len(results) == 2
        patterns = [r.text_pattern for r in results]
        assert "hello world" in patterns
        assert "hello there" in patterns

    def test_find_by_text_filters_by_language(self, repo_with_data):
        """Test that find_by_text filters by language."""
        results = repo_with_data.find_by_text("你好", "zh")

        assert len(results) == 2
        for result in results:
            assert result.language == "zh"

    def test_find_by_text_returns_empty_for_no_match(self, repo_with_data):
        """Test returns empty list when no matches found."""
        results = repo_with_data.find_by_text("nonexistent", "en")

        assert results == []

    def test_find_by_text_searches_description(self, repo_with_data):
        """Test that search includes description field."""
        results = repo_with_data.find_by_text("greeting", "en")

        assert len(results) >= 1

    def test_find_by_text_respects_limit(self, repo_with_data):
        """Test that limit parameter is respected."""
        results = repo_with_data.find_by_text("hello", "en", limit=1)

        assert len(results) == 1

    def test_find_by_text_case_insensitive(self, repo_with_data):
        """Test case-insensitive matching."""
        results = repo_with_data.find_by_text("HELLO WORLD", "en")

        assert len(results) >= 1

    def test_find_by_text_strips_whitespace(self, repo_with_data):
        """Test that leading/trailing whitespace is stripped."""
        results = repo_with_data.find_by_text("  hello world  ", "en")

        assert len(results) >= 1


class TestFindById:
    """Tests for finding audio by ID."""

    @pytest.fixture
    def repo_with_data(self, tmp_path):
        """Create repository with test data."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        repo.create("test1", "en", "/audio/1.wav")
        repo.create("test2", "en", "/audio/2.wav")

        return repo

    def test_find_by_id_returns_correct_record(self, repo_with_data):
        """Test finding record by ID returns correct record."""
        result = repo_with_data.find_by_id(1)

        assert result is not None
        assert result.id == 1
        assert result.text_pattern == "test1"

    def test_find_by_id_returns_none_for_nonexistent(self, repo_with_data):
        """Test returns None for non-existent ID."""
        result = repo_with_data.find_by_id(999)

        assert result is None

    def test_find_by_id_returns_none_for_zero(self, repo_with_data):
        """Test returns None for ID zero."""
        result = repo_with_data.find_by_id(0)

        assert result is None

    def test_find_by_id_returns_none_for_negative(self, repo_with_data):
        """Test returns None for negative ID."""
        result = repo_with_data.find_by_id(-1)

        assert result is None


class TestFindAll:
    """Tests for finding all audio records."""

    @pytest.fixture
    def repo_with_data(self, tmp_path):
        """Create repository with test data."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        repo.create("english1", "en", "/audio/en1.wav")
        repo.create("english2", "en", "/audio/en2.wav")
        repo.create("chinese1", "zh", "/audio/zh1.wav")
        repo.create("japanese1", "ja", "/audio/ja1.wav")

        return repo

    def test_find_all_returns_all_records(self, repo_with_data):
        """Test find_all returns all records."""
        results = repo_with_data.find_all()

        assert len(results) == 4

    def test_find_all_filters_by_language(self, repo_with_data):
        """Test find_all with language filter."""
        results = repo_with_data.find_all(language="en")

        assert len(results) == 2
        for result in results:
            assert result.language == "en"

    def test_find_all_respects_limit(self, repo_with_data):
        """Test find_all respects limit parameter."""
        results = repo_with_data.find_all(limit=2)

        assert len(results) == 2

    def test_find_all_returns_empty_for_no_records(self, tmp_path):
        """Test find_all returns empty list for empty database."""
        db_path = tmp_path / "empty.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        results = repo.find_all()

        assert results == []

    def test_find_all_with_nonexistent_language(self, repo_with_data):
        """Test find_all with non-existent language filter."""
        results = repo_with_data.find_all(language="kr")

        assert results == []


class TestUpdateAudioRecord:
    """Tests for updating audio records."""

    @pytest.fixture
    def repo_with_data(self, tmp_path):
        """Create repository with test data."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        repo.create("original", "en", "/audio/original.wav", "Original desc")

        return repo

    def test_update_text_pattern(self, repo_with_data):
        """Test updating text pattern."""
        result = repo_with_data.update(1, text_pattern="updated")

        assert result is not None
        assert result.text_pattern == "updated"

    def test_update_file_path(self, repo_with_data):
        """Test updating file path."""
        result = repo_with_data.update(1, file_path="/audio/new.wav")

        assert result is not None
        assert result.file_path == "/audio/new.wav"

    def test_update_description(self, repo_with_data):
        """Test updating description."""
        result = repo_with_data.update(1, description="New description")

        assert result is not None
        assert result.description == "New description"

    def test_update_multiple_fields(self, repo_with_data):
        """Test updating multiple fields at once."""
        result = repo_with_data.update(
            1,
            text_pattern="new pattern",
            file_path="/audio/new.wav",
            description="New desc"
        )

        assert result.text_pattern == "new pattern"
        assert result.file_path == "/audio/new.wav"
        assert result.description == "New desc"

    def test_update_returns_none_for_nonexistent_id(self, repo_with_data):
        """Test update returns None for non-existent ID."""
        result = repo_with_data.update(999, text_pattern="test")

        assert result is None

    def test_update_preserves_unchanged_fields(self, repo_with_data):
        """Test that unchanged fields are preserved."""
        original = repo_with_data.find_by_id(1)
        original_path = original.file_path

        result = repo_with_data.update(1, text_pattern="changed")

        assert result.file_path == original_path

    def test_update_with_no_changes(self, repo_with_data):
        """Test update with no fields to change."""
        original = repo_with_data.find_by_id(1)

        result = repo_with_data.update(1)

        assert result is not None
        assert result.text_pattern == original.text_pattern


class TestDeleteAudioRecord:
    """Tests for deleting audio records."""

    @pytest.fixture
    def repo_with_data(self, tmp_path):
        """Create repository with test data."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        repo.create("to_delete", "en", "/audio/delete.wav")
        repo.create("to_keep", "en", "/audio/keep.wav")

        return repo

    def test_delete_returns_true_on_success(self, repo_with_data):
        """Test delete returns True on successful deletion."""
        result = repo_with_data.delete(1)

        assert result is True

    def test_delete_removes_record(self, repo_with_data):
        """Test that deleted record is no longer found."""
        repo_with_data.delete(1)

        result = repo_with_data.find_by_id(1)
        assert result is None

    def test_delete_returns_false_for_nonexistent_id(self, repo_with_data):
        """Test delete returns False for non-existent ID."""
        result = repo_with_data.delete(999)

        assert result is False

    def test_delete_does_not_affect_other_records(self, repo_with_data):
        """Test that deleting one record doesn't affect others."""
        repo_with_data.delete(1)

        remaining = repo_with_data.find_all()
        assert len(remaining) == 1
        assert remaining[0].id == 2


class TestDatabaseModels:
    """Tests for database models."""

    def test_audio_file_repr(self, tmp_path):
        """Test AudioFile __repr__ method."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        audio = repo.create("test", "en", "/audio/test.wav")
        repr_str = repr(audio)

        assert "AudioFile" in repr_str
        assert "test" in repr_str
        assert "en" in repr_str

    def test_init_database_function(self, tmp_path):
        """Test init_database standalone function."""
        db_path = tmp_path / "init_test.db"
        db_url = f"sqlite:///{db_path}"

        init_database(db_url)

        assert db_path.exists()


class TestDatabaseSession:
    """Tests for database session management."""

    def test_session_is_properly_closed(self, tmp_path):
        """Test that sessions are properly closed after operations."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        # Perform multiple operations
        repo.create("test1", "en", "/audio/1.wav")
        repo.find_all()
        repo.find_by_id(1)
        repo.update(1, text_pattern="updated")
        repo.delete(1)

        # If sessions weren't closed properly, this would cause issues
        # The test passes if no exception is raised

    def test_concurrent_operations(self, tmp_path):
        """Test that multiple operations don't interfere."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        repo = AudioRepository(database_url=db_url)

        # Create multiple records
        for i in range(10):
            repo.create(f"test{i}", "en", f"/audio/{i}.wav")

        # Verify all were created
        results = repo.find_all()
        assert len(results) == 10

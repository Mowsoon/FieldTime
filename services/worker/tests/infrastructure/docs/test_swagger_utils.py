from unittest.mock import MagicMock, patch, mock_open

from src.infrastructure.docs.swagger_utils import swagger_from_file


def test_swagger_from_file_not_found():
    with patch("src.infrastructure.docs.swagger_utils.DOCS_DIR") as mock_dir:
        mock_dir.rglob.return_value = []

        @swagger_from_file("nonexistent.yaml")
        def dummy():
            pass

        assert "Documentation missing for nonexistent.yaml" in dummy.__doc__


def test_swagger_from_file_success():
    with patch("src.infrastructure.docs.swagger_utils.DOCS_DIR") as mock_dir:
        mock_dir.rglob.return_value = [MagicMock()]
        with patch("builtins.open", mock_open(read_data="---\nsummary: Test")):

            @swagger_from_file("test.yaml")
            def dummy():
                pass

            assert "---\nsummary: Test" in dummy.__doc__


def test_swagger_from_file_read_error():
    with patch("src.infrastructure.docs.swagger_utils.DOCS_DIR") as mock_dir:
        mock_dir.rglob.return_value = [MagicMock()]
        with patch("builtins.open", side_effect=IOError("disk error")):

            @swagger_from_file("broken.yaml")
            def dummy():
                pass

            assert "Error reading broken.yaml" in dummy.__doc__

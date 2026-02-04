import unittest
from unittest.mock import patch, MagicMock
from chunker import Chunker

class TestChunker(unittest.TestCase):

    @classmethod
    def setUpClass(self):
        self.chunker = Chunker()

    def test_clean_text_removes_references(self):
        input_text = """References
        1.1 Some book
        2.2 Another paper"""
        expected_output = "Some book Another paper"
        actual_output = self.chunker._clean_text(input_text)
        assert actual_output == expected_output, f'Expected: {expected_output}, returned {actual_output} '

    def test_clean_text_removes_numbers(self):
        input_text = "This is 2024 and 3.14 is pi. Also 1234."
        cleaned = self.chunker._clean_text(input_text)
        # Should not have any numbers
        assert not any(char.isdigit() for char in cleaned)

    def test_find_references(self):
        text = "See Figure 1 and fig. 2. Also check Table 3 and tbl. 4."
        refs = self.chunker._find_references(text)
        # Should find F1, F2, T3, T4
        assert set(refs) == {"F1", "F2", "T3", "T4"}

    @patch("chunker.DocumentDatabase")
    @patch("chunker.SemanticChunker")
    def test_chunk_text_calls_db_insert(self, mock_semantic_chunker, mock_db_class):
        # Mock chunks returned by semantic chunker
        mock_chunker_instance = MagicMock()
        mock_chunker_instance.split_text.return_value = ["chunk1", "chunk2"]
        mock_semantic_chunker.return_value = mock_chunker_instance

        # Mock db
        mock_db_instance = MagicMock()
        mock_db_class.return_value = mock_db_instance

        # Input data
        data = [
            {"DocumentID": 1, "PlainTextContent": "This is some text. Figure 1 shows this."}
        ]

        self.chunker._chunk_text(data)

        # Assert chunks inserted
        mock_db_instance.insert_chunks.assert_called_once_with(1, ["chunk1", "chunk2"])

        # Assert semantic chunker was called
        mock_chunker_instance.split_text.assert_called()


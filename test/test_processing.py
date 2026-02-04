import unittest
from unittest.mock import patch, MagicMock
from PIL import Image
from src.parser import DocumentProcessor

class TestDocumentProcessor(unittest.TestCase):
    
    @patch('psutil.virtual_memory')
    @patch('src.processing.gc.collect')
    @patch('src.processing.torch')
    def test_monitor_memory_high_usage(self, mock_synchronize, mock_empty_cache, mock_gc, mock_virtual_memory):
        mock_virtual_memory.return_value.percent = 91  # Simulate high memory usage
        processor = DocumentProcessor()
        processor._monitor_memory()
        
        # Assert that gc.collect and torch.cuda.empty_cache were called
        mock_gc.assert_called_once()
        mock_empty_cache.assert_called_once()
    
    @patch('src.processing.DocumentProcessor.Blip2Processor')
    @patch('src.processing.DocumentProcessor.Blip2ForConditionalGeneration')
    @patch('src.processing.DocumentProcessor.log_cuda_memory')
    def test_initialize_models_success(self, mock_log_cuda_memory, mock_blip_model, mock_blip_processor):
        mock_blip_processor.return_value = MagicMock()
        mock_blip_model.return_value = MagicMock()
        
        processor = DocumentProcessor()
        
        mock_blip_processor.assert_called_once_with("Salesforce/blip2-opt-2.7b", torch_dtype="float32")
        mock_blip_model.assert_called_once_with("Salesforce/blip2-opt-2.7b", torch_dtype="float32", device_map="auto")
    
    @patch('src.processing.DocumentProcessor.Image.open')
    @patch('src.processing.DocumentProcessor.base64.b64encode')
    @patch('src.processing.DocumentProcessor.Image.save')
    def test_encode_image(self, mock_save, mock_b64encode, mock_image_open):
        # Create a mock image
        mock_image = MagicMock(spec=Image.Image)
        mock_image.mode = "RGB"
        mock_image.size = (100, 100)
        
        # Mock image saving process
        mock_save.return_value = None
        mock_b64encode.return_value = b'encoded_string'
        
        processor = DocumentProcessor()
        result = processor.encode_image(mock_image)
        
        self.assertTrue(result.startswith("data:image/jpeg;base64,"))
        mock_b64encode.assert_called_once()
    
    @patch('src.processing.DocumentProcessor.Image.open')
    def test_decode_image(self, mock_image_open):
        mock_image = MagicMock(spec=Image.Image)
        mock_image_open.return_value = mock_image
        
        processor = DocumentProcessor()
        encoded_string = "data:image/jpeg;base64,encoded_string"
        result = processor.decode_image(encoded_string)
        
        mock_image_open.assert_called_once()
        self.assertEqual(result, mock_image)
    
    @patch('src.processing.DocumentProcessor.DocumentConverter')
    @patch('src.processing.DocumentProcessor.PdfPipelineOptions')
    @patch('src.processing.DocumentProcessor.log_cuda_memory')
    def test_process_pdf(self, mock_log_cuda_memory, mock_pdf_pipeline_options, mock_convert):
        mock_convert.return_value = MagicMock()
        
        processor = DocumentProcessor()
        file_path = "/path/to/file.pdf"
        result = processor.process_pdf(file_path)
        
        mock_convert.assert_called_once_with(file_path)
        self.assertIsInstance(result, dict)
    
    @patch('src.processing.DocumentProcessor.DocumentDatabase')
    @patch('src.processing.DocumentProcessor.Blip2Processor.from_pretrained')
    @patch('src.processing.DocumentProcessor.Blip2ForConditionalGeneration.from_pretrained')
    @patch('src.processing.DocumentProcessor.log_cuda_memory')
    def test_process_document(self, mock_log_cuda_memory, mock_blip_model, mock_blip_processor, mock_db):
        mock_blip_processor.return_value = MagicMock()
        mock_blip_model.return_value = MagicMock()
        mock_db_instance = MagicMock()
        mock_db.return_value = mock_db_instance
        
        processor = DocumentProcessor()
        file_path = "/path/to/document.pdf"
        
        # Mock the methods called in process_document
        mock_db_instance.insert_parsed_text_in_db.return_value = 123
        mock_db_instance.insert_image_in_db.return_value = None
        mock_db_instance.insert_table_in_db.return_value = None
        
        result = processor.process_document(file_path)
        
        self.assertIsInstance(result, dict)
        mock_db_instance.insert_parsed_text_in_db.assert_called_once()
        mock_db_instance.insert_image_in_db.assert_called_once()
    
    @patch('src.processing.DocumentProcessor.Image.open')
    @patch('src.processing.DocumentProcessor.Pd.DataFrame')
    def test_render_table_to_image(self, mock_dataframe, mock_image_open):
        mock_table = MagicMock()
        mock_dataframe.return_value = mock_table
        
        processor = DocumentProcessor()
        table_data = mock_table
        result = processor.render_table_to_image(table_data)
        
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()

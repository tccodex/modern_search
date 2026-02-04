# Document Processing and Search System

A comprehensive system for processing, indexing, and searching through documents with support for text, images, and tables. The system uses advanced AI models for content understanding and retrieval.

## Features

- **Document Processing**
  - PDF document parsing
  - Text chunking and semantic segmentation
  - Content generation (summaries and QA pairs)
  - Image extraction and captioning
  - Table extraction and description
  - Multi-modal content understanding

- **Search and Retrieval**
  - Vector-based semantic search
  - Cross-modal retrieval (text-to-image, text-to-table)
  - Re-ranking with MonoQwen for improved relevance
  - Support for text, image, and table queries

- **AI Models Integration**
  - LLaMA for text understanding and QA generation
  - LLaVA for image and table captioning
  - MonoQwen for re-ranking search results
  - BGE for text embeddings
  - CLIP for image embeddings

## Architecture

### Components

1. **Document Processor**
   - Handles PDF parsing and content extraction
   - Processes images and tables
   - Manages memory and resources efficiently

2. **Content Generator**
   - Generates summaries from text chunks
   - Creates QA pairs for enhanced search
   - Manages LLM interactions
   - Handles content transformation

3. **Text Chunker**
   - Implements semantic chunking
   - Identifies figure and table references
   - Optimizes text segmentation
   - Maintains context and coherence

4. **Vector Database (Qdrant)**
   - Stores embeddings for text, images, and tables
   - Enables efficient similarity search
   - Supports multiple vector types
   - Optimized for high-dimensional data

5. **Search System**
   - Multi-modal query processing
   - Re-ranking with MonoQwen
   - Memory-optimized batch processing
   - Error handling and fallbacks

### Data Flow

1. Document → Processing → Chunks/Images/Tables
2. Text → Chunking → Semantic Segments
3. Content → Content Generator → Summaries/QA Pairs
4. Content → AI Models → Embeddings/Descriptions
5. Embeddings → Qdrant → Indexed Content
6. Query → Search → Re-ranking → Results

## Setup

### Prerequisites

- Python 3.8+
- CUDA-capable GPU (recommended)
- Docker (for Qdrant)
- Sufficient RAM (16GB+ recommended)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd <project-directory>
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up Qdrant:
```bash
docker run -p 6333:6333 qdrant/qdrant
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

### Configuration

- Update `config.py` with:
  - Model paths and parameters
  - Database settings
  - Memory management settings
  - Batch processing parameters

## Usage

### Document Processing

```python
from processing import DocumentProcessor
from content_generator import LlamaClient
from chunking import Chunker

# Initialize components
processor = DocumentProcessor()
llama_client = LlamaClient()
chunker = Chunker(parsed_data)

# Process document
result = processor.process_document("path/to/document.pdf")
chunks = chunker.chunk_text()
summaries = llama_client.combine_and_summarize_chunks(chunks)
```

### Search

```python
from qdrant import QdrantManager

qdrant = QdrantManager()
results = qdrant.search("your query", top_k=5)
```

## Memory Management

The system includes several memory optimization features:

- Batch processing for images and tables
- Automatic CUDA memory cleanup
- Efficient payload handling
- Resource monitoring and management
- Optimized LLM interactions

## Performance Considerations

- Adjust batch sizes based on available memory
- Monitor GPU usage during processing
- Use appropriate model sizes for your hardware
- Consider using smaller models for development
- Optimize chunk sizes for content generation

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

[Your License Here]

## Acknowledgments

- Qdrant for vector database
- Hugging Face for model hosting
- LLaMA, LLaVA, and MonoQwen teams
- CLIP and BGE model developers 
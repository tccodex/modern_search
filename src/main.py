# Description: This is the main file that will be used to run the entire project.
import os
from document_database import DocumentDatabase
from parser import PDFParser
from chunker import Chunker
from embedding import Embedder
from content_generator import ContentGenerator
from utils.load_config import load_config, get_config_value
from qdrant import QdrantManager

# Instantiate clients



def main():
    GROUP_SIZE = 4 # Define how many chunks to summarize together

    config = load_config()
    corpus_directory = get_config_value(config,'paths', 'data')
    if not os.path.exists(corpus_directory):
        return

    document_files = [os.path.join("corpus",f) for f in os.listdir(corpus_directory) if f.lower().endswith(('.pdf', '.doc', '.docx', '.txt'))]

    def parse_files(document_files):
        parser = PDFParser()
        for file in document_files:
            parser.process_pdf(file)
    
    def chunk_files():
        chunker = Chunker()
        chunker.chunk_documents_from_db()

    def generate_content():
        db = DocumentDatabase()
        tables = db.get_chunk_table()
        #content_generator = ContentGenerator(chunk for chunk in [row['Chunk'] for row in tables])
        #content_generator.get_derivatives_chunks()
    def generate_embeddings():
        embedder = Embedder()
        embedder.process_incomplete_chunks()
    
    def upsert_qdrant():
        qdrant_manager = QdrantManager(initialize=True)

    #parse_files(document_files)
    #chunk_files()
    #generate_content()
    #generate_embeddings()
    upsert_qdrant()


if __name__ == "__main__":
    main()
from airflow.decorators import dag, task
import pendulum
from loguru import logger
import os
import sys
from utils.load_config import load_config
from parser import PDFParser
from chunker import Chunker
from content_generator import ContentGenerator
from document_database import DocumentDatabase
logger.remove()
logger.add(sys.stdout)

@dag(
    schedule=None,
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    tags=['tax_rag']
)
def task_flow_tax_rag():
    config = load_config()
    corpus_directory = config['paths']['data']
    @task
    def get_documents():
        document_files = []
        logger.info("------ Airflow [Task 1: Retrieving] Retrieving documents ------")
        if not os.path.exists(corpus_directory):
            logger.info(f"❌ Folder {corpus_directory} does not exist.")
            logger.debug(f'Folder {corpus_directory} could not be found. Expected to be loaded from config.yaml')
            return

        document_files = [os.path.join("corpus",f) for f in os.listdir(corpus_directory) if f.lower().endswith(('.pdf', '.doc', '.docx', '.txt'))]

        if not document_files:
            logger.info(f"📂 No documents found in {corpus_directory}.")
            return
        logger.info(f"------ Airflow [Task 1: Retrieval] {len(document_files)} Documents retreived ------ ")
        return document_files

    @task
    def process_documents(document_files):
        logger.info("------ Airflow [Task 2: Parsing] Starting parsing documents ------")
        parser = PDFParser()
        for doc_file in document_files:
            parser.process_pdf(doc_file)
        logger.info("Airflow [Task 2: Parsing] Completed parsing documents")
    
    @task
    def chunk_documents():
        logger.info("------ Airflow [Task 3: Chunking] Chunking documents ------")
        chunker = Chunker()
        chunker.chunk_documents_from_db()
        logger.info("------ Airflow [Task 3: Chunking] Completed chunking documents")
    
    @task
    def get_chunks_from_db():
        db  = DocumentDatabase()
        chunks = db.get_chunk_table()

    @task
    def generate_derivative_chunks():
        logger.info("------ Airflow [Task 4: Generation – Derivative Chunks] Generating derivative chunks ------")
        content_generator = ContentGenerator()
        content_generator.get_derivatives_chunks
        logger.info("------ Airflow [Task 4: Generation – Derivative Chunks] Completed generation of derivative chunks ------")

    @task()
    def generate_qa_pairs():
        logger.info("------ Airflow [Task 5: Generation – QA Pairs ] Generating QA pairs ------")
        logger.info("------ Airflow [Task 5: Generation – QA Pairs] Completed generation of QA pairs ------")

    @task()
    def generate_summaries():
        logger.info("------ Airflow [Task 6: Generation – Summaries ] Generating summaries ------")
        logger.info("------ Airflow [Task 6: Generation – Summaries] Completed generation of summaries ------")
    
    a= process_documents([])
    b= chunk_documents()
    c= generate_derivative_chunks()
    d = generate_qa_pairs()
    e = generate_summaries()
dag_instance = task_flow_tax_rag()

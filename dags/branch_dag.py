from airflow.decorators import dag, task
import pendulum
from loguru import logger
import os
import sys
import random

logger.remove()
logger.add(sys.stdout)

@dag(
    schedule=None,
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    tags=['tax_rag']
)
def task_flow_branch_dag():
    @task
    def get_documents():
        document_files = []
        logger.info("------ Airflow [Task 1: Retrieving] Retrieving documents ------")
        # if not os.path.exists("corpus"):
        #     logger.info(f"❌ Folder {"corpus"} does not exist.")
        #     return

        # document_files = [os.path.join("corpus",f) for f in os.listdir("corpus") if f.lower().endswith(('.pdf', '.doc', '.docx', '.txt'))]

        # if not document_files:
        #     logger.info(f"📂 No documents found in {"corpus"}.")
        #     return
        logger.info("------ Airflow [Task 1: Retrieval] Documents retreived ------ ")
        return document_files

    @task
    def process_documents(document_files):
        logger.info("------ Airflow [Task 2: Parsing] Starting parsing documents ------")
        #parser = PDFParser()
        #for doc_file in document_files:
        #    parser.process_pdf(doc_file)
        logger.info("Airflow [Task 2: Parsing] Completed parsing documents")
    
    @task
    def chunk_documents():
        logger.info("------ Airflow [Task 3: Chunking] Chunking documents ------")
        #chunker = Chunker()
        #chunker.chunk_documents_from_db()
        logger.info("------ Airflow [Task 3: Chunking] Completed chunking documents")
        return random.choice(["generate_derivative_chunks","generate_qa_pairs", "generate_summaries"])
    
    @task
    def generate_derivative_chunks():
        logger.info("------ Airflow [Task 4: Generation – Derivative Chunks] Generating derivative chunks ------")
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
    b.set_downstream([c,d])
    c.set_downstream(e)
    d.set_downstream(e)
    a >> b
task_flow_branch_dag()

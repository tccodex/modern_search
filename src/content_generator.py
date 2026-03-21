from loguru import logger
from langchain_community.llms import Ollama
import requests
import json
from typing import List, Any
from utils.load_config import load_config
from prompts.system_prompts import *
from loguru import logger
from document_database import DocumentDatabase

# OLLAMA_HOST=0.0.0.0:11435 ollama serve


class ContentGenerator:
    def __init__(self):
        self.config = load_config()
        self.url = self.config['urls']['ollama-host']
        self.model = self.config['models']['ollama']
    
    def generate_response(self, response_key, params: dict[str, Any]):
        response = requests.post(url=self.url, json=params)
        response_text = json.loads(self.combine_streams(response))
        if response_key:
            return response_text.get(response_key, "")
        else:
            return response_text
        
    def get_derivatives_chunks(self, chunk: str):
        try:
            params = {
                "model": self.model,
                "system": DERIVATIVE_PROMPT,
                "format": "json",
                "prompt": chunk,
                "temperature": 0.85,
                "top-p": 0.9,
                "do_sample": True
            }
            derivative_chunks = self.generate_response("key-points", params)

            if len(derivative_chunks) == 0:
                logger.warning("Did not generate derivative chunks for given chunk")
                return []

            return derivative_chunks
        except Exception as e:
            logger.error(f'{e}: {e.with_traceback}')

    def get_qa_pairs(self, text: str):
        try:
            params = {
                "model": self.model,
                "system": QA_PROMPTS,
                "format": "json",
                "prompt": text,
                "temperature": 0.34,
                "top-p": 0.9,
                "do_sample": True
            }

            qa_pairs = self.generate_response("questions_and_answers", params)
            
            if not qa_pairs:
                logger.warning("Did not generate qa pairs for given text")
                return []

            #Debugging
            i = 1
            for point in qa_pairs:
                print(f'{i} {point}')
                i+=1
            return qa_pairs
        except Exception as e:
            logger.error(f'{e}: {e.with_traceback}')


    def combine_streams(self, tokens):
        """
        Combine streaming responses into a single string.
        """
        try:
            response_parts = []

            for line in tokens.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to decode JSON line: {line}. Error: {e}")
                        raise ValueError("Malformed JSON in stream.") from e

                    response_parts.append(data.get('response', ''))

                    if data.get("done", False):
                        break

            return ''.join(response_parts)

        except Exception as e:
            logger.error(f"An error occurred while combining streams: {e}")
            raise


    def get_chunk_response(self, query, chunks: List[str]) -> str:
        input_data= [f'<question> /t {query} /t/n </question>']
        for c in chunks:
            input_data.append(f'<chunk>/n/t{c}/n</chunk>')
        try:
            params = {
                "model": self.model,
                "system": RESPONSE_PROMPT,
                "format": "json",
                "prompt": '/n'.join(input_data),
                "temperature": 0.85,
                "do_sample": True
            }
            response = self.generate_response("answer", params)

            return {"text_response":response}
        except Exception as e:
            logger.error(f'{e}: {e.with_traceback}')
            return {"text_response": "An error occurred while generating the response."}

# cg = ContentGenerator()
# db = DocumentDatabase(initialize_tables = False)
# chunks = ''
# for i in range(100,120):
#     chunks += db.get_chunk_by_id(i).get("ChunkText")
# result = cg.get_qa_pairs(chunks)


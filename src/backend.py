from content_generator import ContentGenerator
from fastapi import FastAPI
from pydantic import BaseModel
from qdrant import QdrantManager
from document_database import DocumentDatabase

# Initialize FastAPI app
app = FastAPI()
db = DocumentDatabase(initialize_tables=False)
qdrant_manager = QdrantManager(initialize=False)  # Don't initialize collections on startup
content_generator = ContentGenerator()
# Request model for API
class QueryRequest(BaseModel):
    query: str

@app.post("/search")
def search_documents(request: QueryRequest):
    query_text = request.query  # Get the query text from the request

    # Print message in the terminal (for debugging)
    print(f"🔍 Received search query: {query_text}")

    # Get results from Qdrant
    qdrant_results = qdrant_manager.query_qdrant(query_text)
    if qdrant_results:
        qdrant_results = qdrant_results[:20]
        document_ids = set()
        chunks = []
        for res in qdrant_results:
            document_ids.add(res.get("DocumentId"))
            chunks.append(res.get("ChunkText"))
        response = content_generator.get_chunk_response(query_text, chunks)
        query_documents = db.get_document_by_id(document_ids)
        response["query_documents"] = query_documents
        return {"response": response}
    return "Results not found for the query."



# Run server using: uvicorn src.backend:app --reload

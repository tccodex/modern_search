import os
import sys
import tempfile
import pytest
import numpy as np

# Ensure src/ is in the Python path for import
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from document_database import DocumentDatabase

@pytest.fixture(scope="function")
def temp_db():
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    db = DocumentDatabase(db_name=db_path)
    yield db
    os.remove(db_path)

def test_create_tables(temp_db):
    temp_db.create_tables()

def test_insert_and_get_document(temp_db):
    doc_id = temp_db.insert_document_into_db("test.pdf", "PDF", "Sample content")
    assert isinstance(doc_id, int) and doc_id > 0
    docs = temp_db.get_document_text()
    assert any(d["DocumentID"] == doc_id for d in docs)

def test_is_file_processed(temp_db):
    temp_db.insert_document_into_db("file1.pdf", "PDF", "abc")
    assert temp_db.is_file_processed("file1.pdf")
    assert not temp_db.is_file_processed("file2.pdf")

def test_insert_and_get_chunks(temp_db):
    doc_id = temp_db.insert_document_into_db("chunked.pdf", "PDF", "Chunky")
    chunks = ["chunk1", "chunk2"]
    chunk_ids = temp_db.insert_chunks(doc_id, chunks)
    assert len(chunk_ids) == 2
    chunk_table = temp_db.get_chunk_table()
    assert any(row[1] == doc_id for row in chunk_table)

def test_insert_and_get_images(temp_db):
    doc_id = temp_db.insert_document_into_db("img.pdf", "PDF", "img")
    images = [{
        "document_id": doc_id,
        "filename": "img.pdf",
        "image_type": "PNG",
        "image_id": 1,
        "encoded_image": "base64string",
        "metadata": {"alt_text": "desc"}
    }]
    temp_db.insert_image_in_db(images)
    image_rows = temp_db.get_image_table()
    assert any(row[1] == doc_id for row in image_rows)

def test_insert_and_get_tables(temp_db):
    doc_id = temp_db.insert_document_into_db("table.pdf", "PDF", "table")
    tables = [{
        "document_id": doc_id,
        "filename": "table.pdf",
        "table_id": 1,
        "encoded_table": "base64table",
        "markdown": "|a|b|",
        "metadata": {"alt_text": "tabledesc"}
    }]
    temp_db.insert_table_in_db(tables)
    table_rows = temp_db.get_extracted_table()
    assert any(row[1] == doc_id for row in table_rows)

def test_get_chunks_from_sqlite(temp_db):
    doc_id = temp_db.insert_document_into_db("cfsql.pdf", "PDF", "cf")
    chunk_ids = temp_db.insert_chunks(doc_id, ["chunkA"])
    result = temp_db.get_chunks_from_sqlite(chunk_ids[0], doc_id)
    assert result and result[0][0] == "chunkA"

def test_get_images_from_sqlite(temp_db):
    doc_id = temp_db.insert_document_into_db("imgsql.pdf", "PDF", "img")
    images = [{
        "document_id": doc_id,
        "filename": "imgsql.pdf",
        "image_type": "PNG",
        "image_id": 2,
        "encoded_image": "b64img",
        "metadata": {"alt_text": "desc2"}
    }]
    temp_db.insert_image_in_db(images)
    result = temp_db.get_images_from_sqlite(2, doc_id)
    assert result and result[0] == "b64img"

def test_get_tables_from_sqlite(temp_db):
    doc_id = temp_db.insert_document_into_db("tblsql.pdf", "PDF", "tbl")
    tables = [{
        "document_id": doc_id,
        "filename": "tblsql.pdf",
        "table_id": 3,
        "encoded_table": "b64tbl",
        "markdown": "|x|y|",
        "metadata": {"alt_text": "desc3"}
    }]
    temp_db.insert_table_in_db(tables)
    result = temp_db.get_tables_from_sqlite(3, doc_id)
    assert result and result[0][0] == "b64tbl"

def test_metadata(temp_db):
    doc_id = temp_db.insert_document_into_db("meta.pdf", "PDF", "meta")
    with temp_db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Metadata (DocumentID, Key, Value) VALUES (?, ?, ?)", (doc_id, "author", "test"))
        conn.commit()
    meta = temp_db.get_metadata(doc_id)
    assert meta and meta[0][2] == "author"

def test_get_embeddings(temp_db):
    doc_id = temp_db.insert_document_into_db("emb.pdf", "PDF", "emb")
    with temp_db.get_connection() as conn:
        cursor = conn.cursor()
        emb = np.array([1.0, 2.0, 3.0]).tolist()
        cursor.execute("INSERT INTO Chunk (DocumentID, ChunkText, Embedding, Status) VALUES (?, ?, ?, ?)",
                       (doc_id, "embchunk", str(emb), "NOT_STARTED"))
        conn.commit()
    arr = temp_db.get_embeddings()
    assert arr.shape[1] == 3

def test_get_image_embedding(temp_db):
    doc_id = temp_db.insert_document_into_db("imgemb.pdf", "PDF", "imgemb")
    with temp_db.get_connection() as conn:
        cursor = conn.cursor()
        arr = np.array([1.0, 2.0, 3.0], dtype=np.float32)
        cursor.execute("INSERT INTO Image (DocumentID, DocumentName, ImageType, ImageNumber, ImageData, EmbeddingVector, Metadata, AltText, Status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (doc_id, "imgemb.pdf", "PNG", 1, "imgdata", arr.tobytes(), '{}', '', "NOT_STARTED"))
        conn.commit()
    emb = temp_db.get_image_embedding(1)
    assert np.allclose(emb, np.array([1.0, 2.0, 3.0], dtype=np.float32))

def test_cleanup_old_data(temp_db):
    temp_db._cleanup_old_data()

def test_edge_cases(temp_db):
    assert temp_db.insert_image_in_db([]) == []
    assert temp_db.insert_table_in_db([]) == []

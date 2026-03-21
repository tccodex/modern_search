import sqlite3
import json
from typing import List, Dict, Any, Optional
from loguru import logger

from contracts import (
    Status,
    DocumentModel,
    ChunkModel,
    ImageModel,
    TableDataModel,
    FormModel,
    MetadataModel,
)


class DocumentDatabase:
    """SQLite-backed document store.

    Manages persistence for documents, chunks, images, tables, forms, and
    metadata.  Processing state is tracked via :class:`contracts.Status`.

    Example:
        db = DocumentDatabase()
        doc_id = db.insert_document({"filename": "report", "document_type": "PDF", "document": doc})
        chunks = db.get_chunks()  # List[ChunkModel]
    """


    def __init__(self, db_name='document_database.db', initialize_tables = True):
        self.db_name = db_name
        if initialize_tables:
            self.create_tables()

    def get_connection(self):
        """Get a database connection with optimized settings"""
        conn = sqlite3.connect(self.db_name)
        return conn

    def create_tables(self):
        """Create tables with optimized indexes"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                #TODO Refactor FileName to DocumentName
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS Document (
                        DocumentId INTEGER PRIMARY KEY,
                        FileName TEXT NOT NULL,
                        DocumentType TEXT NOT NULL,
                        PlainTextContent TEXT,
                        BlobStorageURI TEXT,
                        CreatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        UpdatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        Status TEXT CHECK (Status IN ('NOT_STARTED', 'IN_PROGRESS', 'CHUNKING_COMPLETED', 'EMBEDDING_COMPLETED', 'PROCESSING_COMPLETED'))
                    )
                ''')


                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS Chunk (
                        ChunkId INTEGER PRIMARY KEY,
                        DocumentId INTEGER NOT NULL,
                        ChunkText TEXT NOT NULL,
                        FigureRefs TEXT,
                        Embedding BLOB,
                        CreatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        UpdatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        Status TEXT CHECK (Status IN ('NOT_STARTED', 'IN_PROGRESS', 'CHUNKING_COMPLETED', 'EMBEDDING_COMPLETED', 'PROCESSING_COMPLETED')),
                        FOREIGN KEY (DocumentID) REFERENCES Document(DocumentID)
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS Image (
                        ImageId INTEGER PRIMARY KEY AUTOINCREMENT,
                        ImageRef INTEGER NOT NULL,
                        Base64Encoding BLOB NOT NULL,
                        DocumentId INTEGER NOT NULL,
                        MimeType TEXT NOT NULL,
                        Height INTEGER NOT NULL,
                        Width INTEGER NOT NULL,
                        Dpi INTEGER NOT NULL,
                        PageNo INTEGER,
                        AltText TEXT,
                        BoundingBox TEXT,
                        CreatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        UpdatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        Status TEXT CHECK (Status IN ('NOT_STARTED', 'IN_PROGRESS', 'CHUNKING_COMPLETED', 'EMBEDDING_COMPLETED', 'PROCESSING_COMPLETED')),
                        FOREIGN KEY (DocumentID) REFERENCES Document(DocumentID)
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS TableData (
                        TableId INTEGER PRIMARY KEY AUTOINCREMENT,
                        TableRef INTEGER,
                        Base64Encoding BLOB NOT NULL,
                        Dataframe BLOB NOT NULL,
                        DocumentId INTEGER NOT NULL,
                        NumRows INTEGER NOT NULL,
                        NumColumns INTEGER NOT NULL,
                        BoundingBox TEXT,
                        PageNo Integer,
                        AltText TEXT,
                        CreatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        UpdatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        Status TEXT CHECK (Status IN ('NOT_STARTED', 'IN_PROGRESS', 'CHUNKING_COMPLETED', 'EMBEDDING_COMPLETED', 'PROCESSING_COMPLETED')),
                        FOREIGN KEY (DocumentID) REFERENCES Document(DocumentID)
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS Form (
                        FormId INTEGER PRIMARY KEY AUTOINCREMENT,
                        Base64Encoding BLOB NOT NULL,
                        FormText BLOB NOT NULL,
                        FormTitle TEXT,
                        DocumentId INTEGER NOT NULL,
                        PageNo Integer,
                        CreatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        UpdatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        Status TEXT CHECK (Status IN ('NOT_STARTED', 'IN_PROGRESS', 'CHUNKING_COMPLETED', 'EMBEDDING_COMPLETED', 'PROCESSING_COMPLETED')),
                        FOREIGN KEY (DocumentID) REFERENCES Document(DocumentID)
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS Metadata (
                        MetadataId INTEGER PRIMARY KEY,
                        DocumentId INTEGER NOT NULL,
                        Key TEXT NOT NULL,
                        Value TEXT NOT NULL,
                        CreatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        UpdatedAt TIMESTAMP DEFAULT (STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime')),
                        FOREIGN KEY (DocumentID) REFERENCES Document(DocumentID)
                    )
                ''')

                conn.commit()
                logger.info("Tables and indexes created successfully")

        except sqlite3.Error as e:
            logger.error(f"Error creating tables: {e}")
            raise

    def is_file_processed(self, filename):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM Document WHERE FileName = ?
            ''', (filename,))
            return cursor.fetchone() is not None

    def insert_document(self, document: Dict[str, Any]) -> int:
        """
        Insert document
        """
        if not document:
            return -1
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO Document (FileName, DocumentType, PlainTextContent, Status)
                    VALUES (?, ?, ?, ?)
                ''', (
                    document['filename'],
                    document['document_type'],
                    document['document'].export_to_markdown(),
                    Status.NOT_STARTED.value
                ))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.Error as row_e:
                logger.error(f"Failed to insert document {document}: {row_e}")
        return -1

    def insert_chunks(self, chunks: List[Dict[str, Any]]) -> List[int]:
        """
        Insert chunks one by one, logger errors for failed rows.
        """
        if not chunks:
            return []
        inserted_ids = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for chunk in chunks:
                    try:
                        cursor.execute('''
                            INSERT INTO Chunk (DocumentId, ChunkText, FigureRefs, Embedding ,Status)
                            VALUES (?, ?, ?, ?, ?)
                        ''', (
                            chunk['DocumentId'],
                            chunk['ChunkText'],
                            chunk.get('FigureRefs', None),
                            chunk.get('Embedding', None),
                            Status.NOT_STARTED.value
                        ))
                        conn.commit()
                        inserted_ids.append(cursor.lastrowid)
                    except sqlite3.Error as row_e:
                        logger.error(f"Failed to insert chunk {chunk}: {row_e}")
        except sqlite3.Error as e:
            logger.error(f"Error inserting chunks: {e}")
        return inserted_ids

    def insert_images(self, document_id: int, images: List[Dict[str, Any]]) -> List[int]:
        """
        Insert images one by one, logger errors for failed rows.
        """
        if not images:
            return []
        inserted_ids = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for img in images:
                    try:
                        cursor.execute('''
                            INSERT INTO Image (ImageRef, Base64Encoding, DocumentId, MimeType, Height, Width, Dpi, PageNo, AltText, Status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            img['ref'],
                            img['base64'],
                            document_id,
                            img['mime_type'],
                            img['height'],
                            img['width'],
                            img['dpi'],
                            img.get('page_no', None),
                            img.get('alt_text', None),
                            Status.NOT_STARTED.value
                        ))

                        conn.commit()
                        inserted_ids.append(cursor.lastrowid)
                    except sqlite3.Error as row_e:
                        logger.error(f"Failed to insert image {img}: {row_e}")
        except sqlite3.Error as e:
            logger.error(f"Error inserting images: {e}")
        return inserted_ids

    def insert_table_data(self, document_id: int, tables: List[Dict[str, Any]]) -> List[int]:
        """
        Insert table data one by one, logger errors for failed rows.
        """
        if not tables:
            return []
        inserted_ids = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for tbl in tables:
                    try:
                        cursor.execute('''
                            INSERT INTO TableData (TableRef, Base64Encoding, Dataframe, DocumentId, NumRows, NumColumns, BoundingBox, PageNo, AltText, Status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            tbl.get('ref', None),
                            tbl['base64'],
                            tbl['dataframe'],
                            document_id,
                            tbl['num_rows'],
                            tbl['num_cols'],
                            json.dumps(tbl.get('bbox', {})),
                            tbl.get('page_no', None),
                            tbl.get('alt_text', None),
                            Status.NOT_STARTED.value
                        ))

                        conn.commit()
                        inserted_ids.append(cursor.lastrowid)
                    except sqlite3.Error as row_e:
                        logger.error(f"Failed to insert table data {tbl}: {row_e}")
        except sqlite3.Error as e:
            logger.error(f"Error inserting table data: {e}")
        return inserted_ids
    
    def insert_form_data(self, document_id: int, forms: List[Dict[str, Any]]) -> List[int]:
        """
        Insert form data one by one, logger errors for failed rows.
        """
        if not forms:
            return []
        inserted_ids = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for frm in forms:
                    try:
                        cursor.execute('''
                            INSERT INTO Form (Base64Encoding, FormText, FormTitle, DocumentId, PageNo, Status)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (
                            frm['page_base64'],
                            frm['form_text_full'],
                            frm.get('form_title', None),
                            document_id,
                            frm.get('page_no', None),
                            Status.NOT_STARTED.value
                        ))

                        conn.commit()
                        inserted_ids.append(cursor.lastrowid)
                    except sqlite3.Error as row_e:
                        logger.error(f"Failed to insert form data {frm}: {row_e}")
        except sqlite3.Error as e:
            logger.error(f"Error inserting form data: {e}")
        return inserted_ids

    def insert_metadata(self, metadata: List[Dict[str, Any]]) -> List[int]:
        """
        Insert metadata one by one, logger errors for failed rows.
        """
        if not metadata:
            return []
        inserted_ids = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for meta in metadata:
                    try:
                        cursor.execute('''
                            INSERT INTO Metadata (DocumentId, Key, Value)
                            VALUES (?, ?, ?)
                        ''', (
                            meta['DocumentId'],
                            meta['Key'],
                            meta['Value']
                        ))
                        conn.commit()
                        inserted_ids.append(cursor.lastrowid)
                    except sqlite3.Error as row_e:
                        logger.error(f"Failed to insert metadata {meta}: {row_e}")
        except sqlite3.Error as e:
            logger.error(f"Error inserting metadata: {e}")
        return inserted_ids

    def get_documents(self) -> List[DocumentModel]:
        """
        Retrieve all documents as a list of DocumentModel instances.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM Document WHERE Status != ?",
                    (Status.PROCESSING_COMPLETED.value,),
                )
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [DocumentModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving documents: {e}")
            return []

    def get_images_not_completed(self) -> List[ImageModel]:
        """
        Retrieve all images whose Status is not EMBEDDING_COMPLETED.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM Image WHERE Status != ?",
                    (Status.EMBEDDING_COMPLETED.value,),
                )
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [ImageModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving non-completed images: {e}")
            return []

    def get_tables_not_completed(self) -> List[TableDataModel]:
        """
        Retrieve all tables whose Status is not EMBEDDING_COMPLETED.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM TableData WHERE Status != ?",
                    (Status.EMBEDDING_COMPLETED.value,),
                )
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [TableDataModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving non-completed tables: {e}")
            return []

    def get_forms_not_completed(self) -> List[FormModel]:
        """
        Retrieve all forms whose Status is not EMBEDDING_COMPLETED.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM Form WHERE Status != ?",
                    (Status.EMBEDDING_COMPLETED.value,),
                )
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [FormModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving non-completed forms: {e}")
            return []

    def get_document_by_id(self, document_ids: List[int]) -> Dict[int, Optional[DocumentModel]]:
        """
        Retrieve documents by their IDs, keyed by document ID.
        """
        document_data: Dict[int, Optional[DocumentModel]] = {}
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for document_id in document_ids:
                    cursor.execute('SELECT * FROM Document WHERE DocumentId = ?', (document_id,))
                    row = cursor.fetchone()
                    if row:
                        columns = [description[0] for description in cursor.description]
                        document_data[document_id] = DocumentModel(**dict(zip(columns, row)))
                    else:
                        document_data[document_id] = None
                return document_data
        except sqlite3.Error as e:
            logger.error(f"Error retrieving document by id: {e}")
        return document_data

    def get_chunks(self, status: Status = Status.NOT_STARTED) -> List[ChunkModel]:
        """
        Retrieve all chunks with the given status.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Chunk WHERE STATUS = ?', (status.value,))
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [ChunkModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving chunks: {e}")
            return []

    def get_images(self, status: Status = Status.NOT_STARTED) -> List[ImageModel]:
        """
        Retrieve all images with the given status.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Image WHERE STATUS = ?', (status.value,))
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [ImageModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving images: {e}")
            return []

    def get_forms(self, status: Status = Status.NOT_STARTED) -> List[FormModel]:
        """
        Retrieve all forms with the given status.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Form WHERE STATUS = ?', (status.value,))
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [FormModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving forms: {e}")
            return []
        
    def get_forms_by_document_id(self, document_ids: List[int]) -> List[FormModel]:
        """
        Retrieve all forms associated with a specific document ID.
        """
        try:
            with self.get_connection() as conn:
                forms = []
                for document_id in document_ids:
                    cursor = conn.cursor()
                    cursor.execute('SELECT * FROM Form WHERE DocumentId = ?', (document_id,))
                    columns = [description[0] for description in cursor.description]
                    rows = cursor.fetchall()
                    forms.extend(([FormModel(**dict(zip(columns, row))) for row in rows]) if rows else [])
                return forms
        except sqlite3.Error as e:
            logger.error(f"Error retrieving forms: {e}")
            return []

    def get_tables(self, status: Status = Status.NOT_STARTED) -> List[TableDataModel]:
        """
        Retrieve all tables with the given status.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM TableData WHERE STATUS = ?', (status.value,))
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [TableDataModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving tables: {e}")
            return []

    def get_chunk_by_id(self, chunk_id: int) -> Optional[ChunkModel]:
        """
        Retrieve a single chunk by its ID.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Chunk WHERE ChunkId = ?', (chunk_id,))
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return ChunkModel(**dict(zip(columns, row)))
        except sqlite3.Error as e:
            logger.error(f"Error retrieving chunk by id: {e}")
        return None

    def get_image_by_id(self, image_id: int) -> Optional[ImageModel]:
        """
        Retrieve a single image by its ID.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Image WHERE ImageId = ?', (image_id,))
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return ImageModel(**dict(zip(columns, row)))
        except sqlite3.Error as e:
            logger.error(f"Error retrieving image by id: {e}")
        return None

    def get_table_by_id(self, table_id: int) -> Optional[TableDataModel]:
        """
        Retrieve a single table by its ID.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM TableData WHERE TableId = ?', (table_id,))
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return TableDataModel(**dict(zip(columns, row)))
        except sqlite3.Error as e:
            logger.error(f"Error retrieving table by id: {e}")
        return None

    def get_form_by_id(self, form_id: int) -> Optional[FormModel]:
        """
        Retrieve a single form by its ID.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Form WHERE FormId = ?', (form_id,))
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return FormModel(**dict(zip(columns, row)))
        except sqlite3.Error as e:
            logger.error(f"Error retrieving form by id: {e}")
        return None

    def get_metadata(self) -> List[MetadataModel]:
        """
        Retrieve all metadata as a list of MetadataModel instances.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Metadata')
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [MetadataModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving metadata: {e}")
            return []

    def get_metadata_by_document_id(self, document_id: int) -> List[MetadataModel]:
        """
        Retrieve all metadata for a given document ID.
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM Metadata WHERE DocumentId = ?', (document_id,))
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return [MetadataModel(**dict(zip(columns, row))) for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Error retrieving metadata by document id: {e}")
            return []
    
    def insert_embedding_by_chunk_id(self, chunk_ids: List[int], embeddings: List[Any]) -> List[int]:
        """
        Insert embedding by chunk Id
        """
        cids = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for cid, embedding in zip(chunk_ids, embeddings):
                    cursor.execute('Update Chunk '
                                    'SET Embedding = ?,'
                                    'Status = ? '
                                    'WHERE ChunkId = ?', (embedding, Status.EMBEDDING_COMPLETED.value, cid))
                    conn.commit()
                    cids.append(cursor.lastrowid)
        except sqlite3.Error as e:
            logger.error(f"Error retrieving metadata by document id: {e}")
            return []
        return cids

    # TODO: Add additional update_chunk_status, update_form_status, update_table_data
    def update_document_status(self, document_ids: List[int], status: Status = Status.PROCESSING_COMPLETED) -> List[int]:
        """
        Updates the status of the specified document
        """
        try:
            with self.get_connection() as conn:
                updated_ids = []
                cursor = conn.cursor()
                for document_id in document_ids:
                    cursor.execute(
                        "UPDATE Document "
                        "SET Status = ?, UpdatedAt = STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime') "
                        "WHERE DocumentId = ?",
                        (status.value, document_id),
                    )
                    conn.commit()
                    updated_ids.append(document_id)
                return updated_ids
        except sqlite3.Error as e:
            logger.error(f"Error updating documents: {e}")
            return []

    def update_chunk_status(self, chunk_ids: List[int], status: Status = Status.CHUNKING_COMPLETED) -> List[int]:
        """
        Updates the status of the specified chunk
        """
        processed_ids: List[int] = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for id in chunk_ids:
                    cursor.execute(
                        "UPDATE Chunk "
                        "SET Status = ?, UpdatedAt = STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime') "
                        "WHERE ChunkId = ?",
                        (status.value, id),
                    )
                    processed_ids.append(id)
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error retrieving documents: {e}")
            return []
        return processed_ids

    def update_form_status(self, form_ids: List[int], status: Status = Status.EMBEDDING_COMPLETED) -> List[int]:
        """
        Updates the status of the specified forms (by FormId)
        """
        processed_ids: List[int] = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for id in form_ids:
                    cursor.execute(
                        "UPDATE Form "
                        "SET Status = ?, UpdatedAt = STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime') "
                        "WHERE FormId = ?",
                        (status.value, id),
                    )
                    processed_ids.append(id)
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error updating form status: {e}")
            return []
        return processed_ids

    def update_image_status(self, image_ids: List[int], status: Status = Status.EMBEDDING_COMPLETED) -> List[int]:
        """
        Updates the status of the specified images (by ImageId)
        """
        processed_ids: List[int] = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for id in image_ids:
                    cursor.execute(
                        "UPDATE Image "
                        "SET Status = ?, UpdatedAt = STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime') "
                        "WHERE ImageId = ?",
                        (status.value, id),
                    )
                    processed_ids.append(id)
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error updating image status: {e}")
            return []
        return processed_ids

    def update_table_status(self, table_ids: List[int], status: Status = Status.EMBEDDING_COMPLETED) -> List[int]:
        """
        Updates the status of the specified tables (by TableId in TableData)
        """
        processed_ids: List[int] = []
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for id in table_ids:
                    cursor.execute(
                        "UPDATE TableData "
                        "SET Status = ?, UpdatedAt = STRFTIME('%Y-%m-%d %H:%M:%f', 'NOW', 'localtime') "
                        "WHERE TableId = ?",
                        (status.value, id),
                    )
                    processed_ids.append(id)
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error updating table status: {e}")
            return []
        return processed_ids
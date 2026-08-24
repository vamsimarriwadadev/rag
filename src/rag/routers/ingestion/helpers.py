import re
import uuid
import shutil
from pathlib import Path
from fastapi import UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from qdrant_client import models
from langfuse import observe
from rag.core.langfuse_handler import langfuse
from rag.core.qdrant_config import client
from rag.config.configuration import config

def save_file(file: UploadFile, file_path: Path):
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

def clean_text(text: str) -> str:
    # 1. Standardize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    
    # 2. Replace tabs with spaces
    text = text.replace("\t", " ")
    
    # 3. Protect paragraph breaks (double newlines) using a temporary marker
    text = re.sub(r"\n\s*\n", " __PARAGRAPH__ ", text)
    
    # 4. Convert all single newlines to spaces (joins words and sentences)
    text = text.replace("\n", " ")
    
    # 5. Restore protected paragraph breaks
    text = text.replace("__PARAGRAPH__", "\n\n")
    
    # 6. Clean up spaces around contractions (e.g., "GRANDMA ' S" -> "GRANDMA'S")
    text = re.sub(r"\s*'\s*(s|t|d|re|ve|m|ll)\b", r"'\1", text, flags=re.IGNORECASE)
    
    # 7. Collapse multiple spaces into a single space
    text = re.sub(r" +", " ", text)
    
    return text.strip()

@observe(name="load-pdf")
def loader(file_path: Path):
    loader = PyPDFLoader(str(file_path))
    documents = loader.load()
    
    # Clean the extracted text of each page
    for doc in documents:
        doc.page_content = clean_text(doc.page_content)
        
    try:
        langfuse.update_current_span(
            input={"file_path": str(file_path)},
            output={"page_count": len(documents)},
            metadata={"file_path": str(file_path), "page_count": len(documents)}
        )
    except Exception:
        pass

    return documents

@observe(name="chunk-document")
def chunk_splitter(documents):
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = text_splitter.split_documents(documents)
    
    try:
        langfuse.update_current_span(
            input={"input_document_count": len(documents)},
            output={"chunk_count": len(chunks)},
            metadata={"chunk_size": 1000, "chunk_overlap": 200, "chunk_count": len(chunks)}
        )
    except Exception:
        pass

    return chunks

@observe(name="upsert-vectors")
def generate_embeddings(chunks):
    collection_name = "pdf_chunks"
    model_name = config.embedding_model
    
    # 1. Create collection if it doesn't exist
    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(
                size=client.get_embedding_size(model_name),
                distance=models.Distance.COSINE
            )
        )
        
    points = [
        models.PointStruct(
            id=str(uuid.uuid4()),
            vector=models.Document(text=chunk.page_content, model=model_name),
            payload={
                "page_content": chunk.page_content,
                **chunk.metadata
            }
        )
        for chunk in chunks
    ]
    
    print(f"Upserting {len(points)} points into Qdrant collection '{collection_name}'...")
    client.upsert(
        collection_name=collection_name,
        points=points
    )

    try:
        langfuse.update_current_span(
            input={"chunk_count": len(chunks)},
            output={"upserted_points": len(points)},
            metadata={"collection_name": collection_name, "embedding_model": model_name, "point_count": len(points)}
        )
    except Exception:
        pass

@observe(name="ingest-document")
def pipeline(file_path: Path):
    try:
        documents = loader(file_path)
        chunks = chunk_splitter(documents)
        
        generate_embeddings(chunks)
        
        try:
            langfuse.update_current_span(
                input={"file_path": str(file_path)},
                output={"chunks_ingested": len(chunks)},
                metadata={"file_path": str(file_path), "chunks_ingested": len(chunks)}
            )
        except Exception:
            pass

        return chunks
        
    except Exception as e:
        raise e
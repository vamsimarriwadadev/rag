import re
import shutil
from pathlib import Path
from fastapi import UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from qdrant_client import models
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

def loader(file_path: Path):
    loader = PyPDFLoader(str(file_path))
    documents = loader.load()
    
    # Clean the extracted text of each page
    for doc in documents:
        doc.page_content = clean_text(doc.page_content)
        
    return documents

def chunk_splitter(documents):
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = text_splitter.split_documents(documents)
    return chunks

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
        
    # 2. Format documents for auto-embedding (this tells Qdrant client to run embeddings locally)
    docs = [
        models.Document(
            text=chunk.page_content,
            model=model_name
        )
        for chunk in chunks
    ]
    
    # 3. Format payloads (keeping the metadata and cleaned page contents)
    payloads = [
        {
            "page_content": chunk.page_content,
            "metadata": chunk.metadata
        }
        for chunk in chunks
    ]
    
    # 4. Upload to Qdrant
    client.upload_collection(
        collection_name=collection_name,
        vectors=docs,
        payload=payloads,
    )
    
def pipeline(file_path: Path):
    try:
        documents = loader(file_path)
        chunks = chunk_splitter(documents)
        
        generate_embeddings(chunks)
        
        return chunks
        
    except Exception as e:
        raise e
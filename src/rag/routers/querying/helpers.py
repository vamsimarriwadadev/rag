from qdrant_client import models
from langfuse import observe
from rag.core.langfuse_handler import langfuse
from rag.core.qdrant_config import client as qdrant_client
from rag.config.configuration import config

model_name = config.embedding_model
collection_name = "pdf_chunks"

@observe(name="retrieve-context", as_type="retriever")
def retrieve_documents(query: str):
    retrieved_docs = qdrant_client.query_points(
        collection_name=collection_name,
        query=models.Document(text=query, model=model_name),
        limit=3
    ).points
    
    context_text = "\n\n".join([doc.payload.get('page_content', '') for doc in retrieved_docs if doc.payload])
    
    try:
        langfuse.update_current_span(
            input={"query": query},
            output={"document_count": len(retrieved_docs), "context_length": len(context_text)},
            metadata={
                "collection_name": collection_name,
                "embedding_model": model_name,
                "document_count": len(retrieved_docs)
            }
        )
    except Exception:
        pass
        
    return retrieved_docs, context_text

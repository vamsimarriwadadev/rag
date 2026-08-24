from qdrant_client import QdrantClient, models
from rag.config.configuration import config

client = QdrantClient(url=config.qdrant_url)

def init_qdrant():
    collection_name = "pdf_chunks"
    model_name = config.embedding_model
    try:
        if not client.collection_exists(collection_name):
            client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=client.get_embedding_size(model_name),
                    distance=models.Distance.COSINE
                )
            )
            print(f"Qdrant collection '{collection_name}' initialized successfully.")
    except Exception as e:
        print(f"Warning: Could not initialize Qdrant collection '{collection_name}': {e}")
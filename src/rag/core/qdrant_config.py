from qdrant_client import QdrantClient, models
from rag.config.configuration import config

client = QdrantClient(url=config.qdrant_url)
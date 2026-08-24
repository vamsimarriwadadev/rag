import os
from langfuse import get_client
from langfuse.langchain import CallbackHandler
from rag.config.configuration import config

# Synchronize config values into os.environ so Langfuse SDK components inherit credentials and settings
if config.langfuse_public_key and "LANGFUSE_PUBLIC_KEY" not in os.environ:
    os.environ["LANGFUSE_PUBLIC_KEY"] = config.langfuse_public_key
if config.langfuse_secret_key and "LANGFUSE_SECRET_KEY" not in os.environ:
    os.environ["LANGFUSE_SECRET_KEY"] = config.langfuse_secret_key
if config.langfuse_base_url and "LANGFUSE_HOST" not in os.environ and "LANGFUSE_BASE_URL" not in os.environ:
    os.environ["LANGFUSE_HOST"] = config.langfuse_base_url

# Initialize Langfuse client
langfuse = get_client()

# Default Langfuse CallbackHandler for LangChain tracing
langfuse_handler = CallbackHandler()

def get_langfuse_handler() -> CallbackHandler:
    """Returns a new Langfuse CallbackHandler for LangChain integration."""
    return CallbackHandler()

def flush_langfuse():
    """Flushes all pending traces to the Langfuse backend."""
    try:
        if langfuse:
            langfuse.flush()
    except Exception as e:
        print(f"Warning: Failed to flush Langfuse client: {e}")
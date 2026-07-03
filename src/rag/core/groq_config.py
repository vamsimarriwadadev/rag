from langchain_groq import ChatGroq
from rag.config.configuration import config

llm = ChatGroq(
    model=config.llm_model,
    temperature=0,
    max_tokens=None,
    timeout=None,
    max_retries=2,
    api_key=config.groq_api_key
)
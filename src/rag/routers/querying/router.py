from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from langchain_core.messages import HumanMessage, SystemMessage
from langfuse import observe, propagate_attributes
from rag.core.groq_config import llm
from rag.config.configuration import config
from rag.config.prompts import system_prompt
from rag.core.langfuse_handler import langfuse, get_langfuse_handler
from rag.routers.querying.helpers import retrieve_documents

router = APIRouter()
model_name = config.embedding_model
collection_name = "pdf_chunks"


@observe(name="rag-query-stream")
async def process_stream_query(websocket: WebSocket, query: str):
    with propagate_attributes(
        tags=["querying", "rag", "stream"],
        environment=config.environment
    ):
        retrieved_docs, context = retrieve_documents(query)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Context: {context}\n\nQuestion: {query}\n\nAnswer:")
        ]
        
        handler = get_langfuse_handler()
        full_response = []
        
        async for chunk in llm.astream(messages, config={"callbacks": [handler]}):
            if chunk.content:
                full_response.append(chunk.content)
                await websocket.send_text(chunk.content)
                
        await websocket.send_text("[DONE]")
        
        answer_text = "".join(full_response)
        try:
            langfuse.update_current_span(
                input={"query": query},
                output={"answer": answer_text},
                metadata={"retrieved_doc_count": len(retrieved_docs), "llm_model": config.llm_model}
            )
        except Exception:
            pass


@router.websocket('/search_stream')
async def search_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            query = await websocket.receive_text()
            await process_stream_query(websocket, query)
            
    except WebSocketDisconnect:
        print("WebSocket client disconnected.")
    except Exception as e:
        print("WebSocket error:", e)
        try:
            await websocket.send_text(f"Error: {str(e)}")
        except Exception:
            pass
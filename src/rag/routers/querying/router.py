from qdrant_client import models
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from langchain_core.messages import HumanMessage, SystemMessage
from rag.utils.models import StandardResponse
from rag.core.qdrant_config import client as qdrant_client
from rag.core.groq_config import llm
from rag.config.configuration import config
from rag.config.prompts import system_prompt

router = APIRouter()
model_name = config.embedding_model
collection_name = "pdf_chunks"

@router.get('/search')
def search(query: str):
    try:
        search_result = qdrant_client.query_points(
            collection_name=collection_name,
            query=models.Document(text=query, model=model_name)
        ).points
        
        return StandardResponse(
            status="success",
            response="Data searched successfully",
            data={
                "search_result": search_result
            }
        )
    except Exception as e:
        return StandardResponse(status="error", response=str(e), data=None)


@router.websocket('/search_stream')
async def search_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            query = await websocket.receive_text()
            
            # Retrieve your documents
            retrieved_docs = qdrant_client.query_points(
                collection_name=collection_name,
                query=models.Document(text=query, model=model_name)
            ).points
            context = "\n\n".join([doc.payload['page_content'] for doc in retrieved_docs])
            
            # Prepare messages using LangChain message objects
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Context: {context}\n\nQuestion: {query}\n\nAnswer:")
            ]
            
            # Stream directly using astream
            async for chunk in llm.astream(messages):
                if chunk.content:
                    await websocket.send_text(chunk.content)
            
            await websocket.send_text("[DONE]")
            
    except WebSocketDisconnect:
        print("WebSocket client disconnected.")
    except Exception as e:
        print("WebSocket error:", e)
        try:
            await websocket.send_text(f"Error: {str(e)}")
        except Exception:
            pass
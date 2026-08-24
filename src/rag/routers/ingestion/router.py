import asyncio
from pathlib import Path
from fastapi import APIRouter, File, UploadFile
from langfuse import propagate_attributes
from rag.utils.models import StandardResponse
from rag.config.configuration import config
from rag.routers.ingestion.helpers import save_file, pipeline

router = APIRouter()

@router.post('/upload-data', response_model=StandardResponse)
async def upload_data(file: UploadFile = File(...)):
    try:
        upload_directory = Path(config.upload_path)
        upload_directory.mkdir(parents=True, exist_ok=True)

        file_path = upload_directory / file.filename

        await asyncio.to_thread(save_file, file=file, file_path=file_path)
        
        # Run pipeline to chunk, embed, and store vectors in Qdrant with trace attributes
        with propagate_attributes(
            tags=["ingestion", "pdf"],
            environment=config.environment,
            metadata={"filename": file.filename, "file_path": str(file_path)}
        ):
            chunks = await asyncio.to_thread(pipeline, file_path)
            
        return StandardResponse(
            status="success",
            response="Data uploaded and ingested successfully",
            data={
                "filename": file.filename,
                "file_path": str(file_path),
                "chunks_ingested": len(chunks)
            }
        )
    except Exception as e:
        return StandardResponse(status="error", response=str(e), data=None)


@router.post("/run_pipeline", response_model=StandardResponse)
async def run_pipeline(file_path: Path):
    try:
        # Run the synchronous pipeline helper in a background thread
        with propagate_attributes(
            tags=["ingestion", "pdf"],
            environment=config.environment,
            metadata={"file_path": str(file_path)}
        ):
            chunks = await asyncio.to_thread(pipeline, file_path)

        # Convert LangChain Document objects to JSON-serializable dicts
        serialized_chunks = [
            {
                "page_content": chunk.page_content,
                "metadata": chunk.metadata
            }
            for chunk in chunks
        ]

        return StandardResponse(
            status="success",
            response="Data processed successfully",
            data={
                "chunks": serialized_chunks
            }
        )
    except Exception as e:
        return StandardResponse(status="error", response=str(e), data=None)

from fastapi import FastAPI
from contextlib import asynccontextmanager
from rag.routers.ingestion.router import router as ingestion_router
from rag.routers.querying.router import router as querying_router
from rag.utils.models import StandardResponse


@asynccontextmanager
async def lifespan(app: FastAPI):

    yield

app = FastAPI(lifespan=lifespan)

# Include routers
app.include_router(ingestion_router, prefix="/ingestion", tags=["ingestion"])
app.include_router(querying_router, prefix="/querying", tags=["querying"])

@app.get('/health')
def health():
    return StandardResponse(
        status="success",
        response="Service is running",
        data=None
    )

# app/main.py
from typing import List

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models import IngestResponse, RecommendRequest, SpecialIssue
from app.ingestion import ingestion_job
from app.retrieval import recommend_special_issues


app = FastAPI(
    title="Journal Suggestion API",
    description="Ingest & retrieval for journal special issues using Qdrant + Gemini",
    version="1.0.0",
)

# CORS – allow all for now; tighten in production (set specific origins)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {"status": "OK", "message": "Journal Suggestion API is running"}


@app.post("/ingest", response_model=IngestResponse)
def trigger_ingestion(background_tasks: BackgroundTasks):
    """
    Trigger ingestion in the background.
    For now it reads from CSV; later it will fetch from your PostgreSQL layer.
    """
    background_tasks.add_task(ingestion_job)
    return IngestResponse(
        status="started",
        details="Ingestion has been started in the background.",
    )


@app.post("/recommend", response_model=List[SpecialIssue])
def recommend_endpoint(req: RecommendRequest):
    """
    Recommend top-N special issues for a given paper title.
    """
    try:
        results = recommend_special_issues(req.title, req.top_k)
        return [SpecialIssue(**r) for r in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from . import routes_api, routes_ai

app = FastAPI(title="Gate A Workflow Engine - AI Agentic Workflow (US Defense & Military)", version="1.0.0",
              description="The backend never calls an LLM. Cursor AI Agent workers claim jobs from /ai/jobs/claim and "
                          "post JSON results, which are validated against strict contracts. The Operator Workbench "
                          "uses /api with the frontend key.")
app.add_middleware(CORSMiddleware,
                   allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")],
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(routes_api.router)
app.include_router(routes_ai.router)


@app.get("/health", tags=["ops"])
def health():
    return {"ok": True}

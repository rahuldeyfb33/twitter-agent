"""
main.py — FastAPI backend server
Run with: uvicorn main:app --reload --port 8000
"""

import os
import logging
import traceback
from pathlib import Path
import yaml

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .agent import run_digest

# Set up logging for debugging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Load config
# ---------------------------------------------------------------------------

CONFIG_PATH = Path(__file__).parent.parent / "config" / "config.yaml"

def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(title="Twitter Digest Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DigestResponse(BaseModel):
    digest: str
    generated_at: str
    status: str = "success"


class ConfigResponse(BaseModel):
    llm_provider: str
    llm_model: str
    twitter_method: str
    tweets_to_fetch: int
    topics_of_interest: list[str]
    topics_to_ignore: list[str]


@app.get("/")
def root():
    return {"message": "Twitter Digest Agent API is running"}


@app.get("/api/config", response_model=ConfigResponse)
def get_config():
    """Return non-sensitive config info to the frontend."""
    cfg = load_config()
    prefs = cfg.get("preferences", {})
    return ConfigResponse(
        llm_provider=cfg.get("llm_provider", "openai"),
        llm_model=cfg.get("llm_model", "gpt-4o-mini"),
        twitter_method=cfg.get("twitter_method", "twikit"),
        tweets_to_fetch=cfg.get("tweets_to_fetch", 200),
        topics_of_interest=prefs.get("topics_of_interest", []),
        topics_to_ignore=prefs.get("topics_to_ignore", []),
    )


@app.post("/api/run-digest", response_model=DigestResponse)
def run_digest_endpoint():
    """Trigger the agent to fetch tweets and generate a digest."""
    try:
        cfg = load_config()
        result = run_digest(cfg)
        return DigestResponse(**result)
    except Exception as e:
        error_msg = traceback.format_exc()
        logger.error(f"Error in run_digest: {error_msg}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
def health():
    return {"status": "ok"}

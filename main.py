from pathlib import Path
from typing import List, Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from classifier import classify_email
from prompts import (
    CATEGORIES,
    DEFAULT_FEW_SHOT_EMAIL,
    DEFAULT_FEW_SHOT_EXAMPLES,
    DEFAULT_ZERO_SHOT_EMAIL,
    PRESET_SCENARIOS,
    TECHNIQUE_NOTES,
)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Prompting Techniques Maquette")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ExampleItem(BaseModel):
    email: str = Field(..., min_length=1)
    category: Literal["Work", "Personal", "Spam"]


class ClassifyRequest(BaseModel):
    email: str = Field(..., min_length=1)
    technique: Literal["zero-shot", "few-shot"] = "zero-shot"
    mode: Literal["mock", "llm"] = "mock"
    examples: Optional[List[ExampleItem]] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    model: Optional[str] = None


class CompareRequest(BaseModel):
    email: str = Field(..., min_length=1)
    mode: Literal["mock", "llm"] = "mock"
    examples: Optional[List[ExampleItem]] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    model: Optional[str] = None


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/presets")
def get_presets() -> dict:
    return {
        "categories": list(CATEGORIES),
        "default_zero_shot_email": DEFAULT_ZERO_SHOT_EMAIL,
        "default_few_shot_email": DEFAULT_FEW_SHOT_EMAIL,
        "default_few_shot_examples": DEFAULT_FEW_SHOT_EXAMPLES,
        "scenarios": PRESET_SCENARIOS,
        "notes": TECHNIQUE_NOTES,
    }


@app.post("/api/classify")
def run_classify(payload: ClassifyRequest) -> dict:
    examples = (
        [item.model_dump() for item in payload.examples]
        if payload.examples is not None
        else None
    )
    try:
        return classify_email(
            email=payload.email,
            technique=payload.technique,
            mode=payload.mode,
            examples=examples,
            base_url=payload.base_url,
            api_key=payload.api_key,
            model=payload.model,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/compare")
def run_compare(payload: CompareRequest) -> dict:
    examples = (
        [item.model_dump() for item in payload.examples]
        if payload.examples is not None
        else None
    )
    try:
        zero_shot = classify_email(
            email=payload.email,
            technique="zero-shot",
            mode=payload.mode,
            base_url=payload.base_url,
            api_key=payload.api_key,
            model=payload.model,
        )
        few_shot = classify_email(
            email=payload.email,
            technique="few-shot",
            mode=payload.mode,
            examples=examples,
            base_url=payload.base_url,
            api_key=payload.api_key,
            model=payload.model,
        )
        return {
            "email": payload.email,
            "zero_shot": zero_shot,
            "few_shot": few_shot,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Literal
from .engine import replay
from .fixtures import load_fixtures, validate_fixtures

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Parallax", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

class RunRequest(BaseModel):
    candidate: Literal["fixed", "stock-bug", "budget-bug", "schema-bug", "error"]
    fixtures: list[dict] | None = None

@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/api/fixtures")
def fixtures():
    return load_fixtures()

@app.post("/api/replay")
def run(request: RunRequest):
    try:
        records = load_fixtures() if request.fixtures is None else validate_fixtures(request.fixtures)
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return replay(records, request.candidate)

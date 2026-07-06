"""
Naive vs Advanced RAG 비교 웹 서버
=================================
실행: uvicorn main:app --reload --port 8000  (webapp/ 폴더 안에서)
접속: http://localhost:8000
"""

import sys
import time
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import requests
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from retrieval import retrieve
from chat import build_context, SYSTEM_PROMPT, OPENROUTER_URL, OPENROUTER_API_KEY

app = FastAPI(title="계약사무규칙 RAG 비교")


class CompareRequest(BaseModel):
    query: str
    model: str = "anthropic/claude-sonnet-5"
    match_count: int = 5


def call_openrouter(model: str, query: str, context: str) -> dict:
    resp = requests.post(
        OPENROUTER_URL,
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"[참고 조문]\n{context}\n\n[질문]\n{query}"},
            ],
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()


def run_pipeline(query: str, table_key: str, use_rerank: bool, model: str, match_count: int) -> dict:
    t0 = time.time()
    passages = retrieve(query, table_key=table_key, use_rerank=use_rerank, top_n=20, top_k=match_count)
    t1 = time.time()

    context = build_context(passages)
    data = call_openrouter(model, query, context)
    t2 = time.time()

    usage = data.get("usage", {})
    sources = []
    for p in passages:
        meta = p.get("metadata", p)
        sources.append({
            "label": meta.get("source_path") or meta.get("article_no") or "출처 미상",
            "score": p.get("rerank_score", p.get("similarity")),
        })

    return {
        "table": table_key,
        "sources": sources,
        "answer": data["choices"][0]["message"]["content"],
        "retrieval_ms": round((t1 - t0) * 1000, 1),
        "generation_ms": round((t2 - t1) * 1000, 1),
        "total_ms": round((t2 - t0) * 1000, 1),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
    }


@app.post("/api/compare")
def compare(req: CompareRequest):
    naive = run_pipeline(req.query, "naive", False, req.model, req.match_count)
    advanced = run_pipeline(req.query, "advanced", True, req.model, req.match_count)
    return {"query": req.query, "model": req.model, "naive": naive, "advanced": advanced}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")

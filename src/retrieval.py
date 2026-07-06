"""
Supabase 벡터 검색 + Cohere Rerank
=================================
Naive/Advanced 두 테이블 모두에 대해 검색이 가능하도록 table_key로 분기합니다.
"""

import os
import cohere
from openai import OpenAI
from supabase import create_client

OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]
COHERE_API_KEY = os.environ["COHERE_API_KEY"]

EMBED_MODEL = "text-embedding-3-small"
RERANK_MODEL = "rerank-v3.5"  # 다국어 지원, 한국어 OK. 필요시 rerank-v4.0-fast/pro 사용 가능

TABLES = {
    "naive": "kwonyh_gyeyak_naive_chunks",
    "advanced": "kwonyh_gyeyak_advanced_chunks",
}

_openai = OpenAI(api_key=OPENAI_API_KEY)
_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
_cohere = cohere.Client(COHERE_API_KEY)


def embed_query(query: str) -> list[float]:
    resp = _openai.embeddings.create(model=EMBED_MODEL, input=[query])
    return resp.data[0].embedding


def vector_search(query: str, table_key: str, top_n: int = 20) -> list[dict]:
    """1단계: Supabase에서 코사인 유사도 기준 top_n 후보 검색"""
    table_name = TABLES[table_key]
    q_emb = embed_query(query)
    res = _supabase.rpc(
        f"match_{table_name}",
        {"query_embedding": q_emb, "match_count": top_n},
    ).execute()
    return res.data


def rerank(query: str, candidates: list[dict], top_k: int = 5) -> list[dict]:
    """2단계: Cohere Rerank로 top_n 후보를 재정렬하고 top_k만 반환"""
    if not candidates:
        return []
    texts = [c["content"] for c in candidates]
    result = _cohere.rerank(
        model=RERANK_MODEL,
        query=query,
        documents=texts,
        top_n=min(top_k, len(texts)),
    )
    reranked = []
    for r in result.results:
        item = dict(candidates[r.index])
        item["rerank_score"] = r.relevance_score
        reranked.append(item)
    return reranked


def retrieve(query: str, table_key: str, use_rerank: bool, top_n: int = 20, top_k: int = 5) -> list[dict]:
    """
    Naive RAG:    use_rerank=False → vector_search만 하고 top_k로 자름
    Advanced RAG: use_rerank=True  → vector_search(top_n) 후 Cohere Rerank(top_k)
    """
    candidates = vector_search(query, table_key, top_n=top_n)
    if use_rerank:
        return rerank(query, candidates, top_k=top_k)
    return candidates[:top_k]

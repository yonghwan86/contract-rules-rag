"""
Naive RAG vs Advanced RAG 비교
=============================
같은 질문을 두 파이프라인에 동시에 넣어 검색 결과와 답변을 나란히 비교합니다.

실행:
    python rag_compare.py "수의계약을 할 수 있는 경우는?"
"""

import sys
from retrieval import retrieve
from chat import answer


def run_naive(query: str) -> dict:
    passages = retrieve(query, table_key="naive", use_rerank=False, top_k=5)
    return {"passages": passages, "answer": answer(query, passages)}


def run_advanced(query: str) -> dict:
    passages = retrieve(query, table_key="advanced", use_rerank=True, top_n=20, top_k=5)
    return {"passages": passages, "answer": answer(query, passages)}


def compare(query: str) -> dict:
    return {
        "query": query,
        "naive": run_naive(query),
        "advanced": run_advanced(query),
    }


def print_result(label: str, result: dict):
    print(f"\n{'=' * 60}\n[{label}]\n{'=' * 60}")
    print("검색된 출처:")
    for p in result["passages"]:
        meta = p.get("metadata", p)
        source = meta.get("source_path", "?")
        score = p.get("rerank_score", p.get("similarity"))
        print(f"  - {source}  (score={score:.3f})" if score is not None else f"  - {source}")
    print("\n답변:")
    print(result["answer"])


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "수의계약을 할 수 있는 경우는?"
    result = compare(query)
    print_result("Naive RAG (고정 길이 청킹, Rerank 없음)", result["naive"])
    print_result("Advanced RAG (조문 단위 청킹 + Cohere Rerank)", result["advanced"])

"""
OpenRouter Chat Model 연동
=========================
"""

import os
import requests

OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# 필요에 맞게 교체 (OpenRouter 모델 목록 참고: https://openrouter.ai/models)
CHAT_MODEL = "anthropic/claude-sonnet-5"

SYSTEM_PROMPT = (
    "당신은 공공기관 계약 담당자를 돕는 법령 Q&A 어시스턴트입니다. "
    "아래 제공된 [참고 조문]만 근거로 답변하고, 답변 끝에 근거로 삼은 조문 번호를 표시하세요. "
    "참고 조문에 없는 내용은 추측하지 말고 '해당 자료에서 확인할 수 없습니다'라고 답하세요."
)


def build_context(passages: list[dict]) -> str:
    blocks = []
    for p in passages:
        meta = p.get("metadata", p)
        source = meta.get("source_path") or meta.get("article_no") or "출처 미상"
        blocks.append(f"[{source}]\n{p['content']}")
    return "\n\n---\n\n".join(blocks)


def answer(query: str, passages: list[dict]) -> str:
    context = build_context(passages)
    user_prompt = f"[참고 조문]\n{context}\n\n[질문]\n{query}"

    resp = requests.post(
        OPENROUTER_URL,
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
        json={
            "model": CHAT_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]

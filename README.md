# 공기업ㆍ준정부기관 계약사무규칙 RAG 질의응답 시스템

한국석유관리원(K-Petro) AI전환팀 권용환 — RAG 기반 문서 검색·답변 시스템 구현 과제

## 1. 문서

- **대상 문서**: 「공기업ㆍ준정부기관 계약사무규칙」(재정경제부령 제28호, 2026. 4. 20. 일부개정)
- **선정 이유**: K-Petro는 공기업으로서 계약사무규칙의 직접 적용 대상이며, 공공 조달·계약 업무 자동화와 맞닿아 있음
- **원본**: `data/source_document.md` (HWPX → Markdown 변환본, 전문 20개조 + 부칙 3개조)
- **참고**: 제4조ㆍ제15조가 참조하는 별표 1~4(국제입찰 대상 기준, 부정당업자 제재금액표)는 원본 HWPX에서 표 개체로 되어 있어 이번 변환본에는 텍스트로 포함되어 있지 않음

## 2. 청킹 전략

| | Naive RAG | Advanced RAG |
|---|---|---|
| 방식 | 고정 길이 분할 (fixed-size, overlap) | 조문(제N조) 단위 계층형 청킹 |
| 구조 인식 | 없음 | 조문 번호/제목/부칙 여부를 메타데이터로 보존 |
| 산출물 | `data/chunks_naive.json` | `data/chunks_advanced.json` |

이 문서는 원 실습 대상이던 민원처리법과 달리 장ㆍ절 구분이 없고 조문 헤더도 볼드 마크다운이 아닌 평문이라, 청킹 스크립트를 문서 구조에 맞게 새로 작성함 (`notebooks/01_chunking_advanced.ipynb` 참고). 부칙의 조번호(제1~3조)가 본칙과 중복되므로 `chapter` 필드로 본칙/부칙을 구분함.

## 3. Vector DB (Supabase)

- `sql/schema.sql`: 테이블 2개(`kwonyh_gyeyak_naive_chunks`, `kwonyh_gyeyak_advanced_chunks`) + 코사인 유사도 검색 함수 2개
- 테이블/함수명에 계정 접두어(`kwonyh_gyeyak_`)를 붙여 다른 참가자와 이름 충돌 방지
- 임베딩 모델: OpenAI `text-embedding-3-small` (1536차원)
- 적재: `notebooks/02_supabase_load.ipynb`

## 4. Chat Model

- OpenRouter API 경유 (`src/chat.py`)

## 5. Re-Rank

- Cohere Rerank API (`rerank-v3.5`) 사용
- 흐름: Supabase에서 top-N 후보 검색 → Cohere Rerank로 재정렬 → 상위 k개만 프롬프트에 삽입 (`src/retrieval.py`)

## 6. Naive vs Advanced RAG 비교

`src/rag_compare.py`에서 동일 질의를 두 파이프라인에 동시에 넣어 비교:

| | Naive | Advanced |
|---|---|---|
| 청킹 | 고정 길이 | 조문 단위 |
| 검색 | top-k 코사인 유사도 | top-k 유사도 + Cohere Rerank |
| 출처 표시 | 없음 | 조문 번호/제목 |

비교 결과 예시는 `docs/comparison_results.md` 참고.

## 7. 웹 UI (Naive vs Advanced 비교)

`webapp/`에 질문 입력 → 두 파이프라인 동시 실행 → 결과 나란히 비교하는 화면이 있습니다.

```bash
cd webapp
uvicorn main:app --reload --port 8000
```

브라우저에서 http://localhost:8000 접속 후 질문 입력하고 "비교 실행" 클릭.
- 왼쪽(Naive): 고정 길이 청킹, Rerank 없음
- 오른쪽(Advanced): 조문 단위 청킹 + Cohere Rerank
- 상단 막대: 두 파이프라인의 응답 속도(총 소요 ms) 비교

## 8. 실행 방법 (전체)

```bash
pip install -r requirements.txt
cp .env.example .env   # 키 입력 후 저장
jupyter notebook notebooks/    # 청킹 / 적재 노트북
cd webapp && uvicorn main:app --reload --port 8000   # 웹 UI
```

## 9. 폴더 구조

```
.
├── README.md
├── requirements.txt
├── .env.example
├── data/
│   ├── source_document.md       # HWPX 변환 원본
│   ├── chunks_advanced.json      # 계층형(조문 단위) 청크
│   └── chunks_naive.json         # 고정 길이 청크
├── notebooks/
│   ├── 01_chunking_advanced.ipynb
│   ├── 02_supabase_load.ipynb
│   └── 03_naive_chunking.ipynb
├── sql/
│   └── schema.sql
├── src/
│   ├── retrieval.py   # Supabase 검색 + Cohere Rerank
│   ├── chat.py        # OpenRouter 연동
│   └── rag_compare.py # Naive vs Advanced 비교 (CLI)
├── webapp/
│   ├── main.py         # FastAPI 서버 (src/의 retrieval.py, chat.py 재사용)
│   └── static/
│       ├── index.html
│       ├── style.css
│       └── app.js
└── docs/
    └── comparison_results.md
```

-- ============================================================
-- RAG 과제: 공기업ㆍ준정부기관 계약사무규칙
-- 테이블/함수명은 계정 접두어(kwonyh_gyeyak_)로 충돌 방지
-- ============================================================

create extension if not exists vector;

-- 1) Naive RAG용 (고정 길이 청킹)
create table if not exists kwonyh_gyeyak_naive_chunks (
  id bigserial primary key,
  content text,
  metadata jsonb,
  embedding vector(1536)
);

-- 2) Advanced RAG용 (조문 단위 계층형 청킹)
create table if not exists kwonyh_gyeyak_advanced_chunks (
  id bigserial primary key,
  content text,
  metadata jsonb,
  embedding vector(1536)
);

-- 3) 검색 함수 (코사인 유사도 기준 top-N)
create or replace function match_kwonyh_gyeyak_naive_chunks(
  query_embedding vector(1536),
  match_count int default 10
)
returns table (id bigint, content text, metadata jsonb, similarity float)
language sql stable as $$
  select id, content, metadata,
         1 - (embedding <=> query_embedding) as similarity
  from kwonyh_gyeyak_naive_chunks
  order by embedding <=> query_embedding
  limit match_count;
$$;

create or replace function match_kwonyh_gyeyak_advanced_chunks(
  query_embedding vector(1536),
  match_count int default 10
)
returns table (id bigint, content text, metadata jsonb, similarity float)
language sql stable as $$
  select id, content, metadata,
         1 - (embedding <=> query_embedding) as similarity
  from kwonyh_gyeyak_advanced_chunks
  order by embedding <=> query_embedding
  limit match_count;
$$;

-- 참고: 재실행 시 중복 방지하려면 적재 전에 아래로 초기화
-- delete from kwonyh_gyeyak_naive_chunks;
-- delete from kwonyh_gyeyak_advanced_chunks;

const form = document.getElementById("query-form");
const submitBtn = document.getElementById("submit-btn");
const statusEl = document.getElementById("status");
const resultsEl = document.getElementById("results");
const speedEl = document.getElementById("speed-compare");
const barNaive = document.getElementById("bar-naive");
const barAdvanced = document.getElementById("bar-advanced");
const modelSelect = document.getElementById("model-select");
const modelInput = document.getElementById("model-input");

modelSelect.addEventListener("change", () => {
  if (modelSelect.value === "__custom__") {
    modelInput.hidden = false;
    modelInput.value = "";
    modelInput.focus();
  } else {
    modelInput.hidden = true;
    modelInput.value = modelSelect.value;
  }
});

function getSelectedModel() {
  return modelSelect.value === "__custom__" ? modelInput.value.trim() : modelSelect.value;
}

function metricChips(result) {
  const chips = [
    ["검색", `${result.retrieval_ms} ms`],
    ["생성", `${result.generation_ms} ms`],
    ["합계", `${result.total_ms} ms`],
  ];
  if (result.total_tokens != null) {
    chips.push(["토큰", `${result.total_tokens} (p${result.prompt_tokens}/c${result.completion_tokens})`]);
  }
  return chips
    .map(([label, value]) => `<span class="metric-chip">${label} <strong>${value}</strong></span>`)
    .join("");
}

function sourceChips(sources) {
  return sources
    .map((s) => {
      const score = typeof s.score === "number" ? s.score.toFixed(3) : "-";
      return `<div class="source-chip"><span>${s.label}</span><span class="source-chip__score">${score}</span></div>`;
    })
    .join("");
}

function renderPanel(prefix, result) {
  document.getElementById(`metrics-${prefix}`).innerHTML = metricChips(result);
  document.getElementById(`sources-${prefix}`).innerHTML = sourceChips(result.sources);
  document.getElementById(`answer-${prefix}`).textContent = result.answer;
}

function renderSpeedBar(naiveMs, advancedMs) {
  const max = Math.max(naiveMs, advancedMs, 1);
  speedEl.hidden = false;
  requestAnimationFrame(() => {
    barNaive.style.width = `${(naiveMs / max) * 100}%`;
    barAdvanced.style.width = `${(advancedMs / max) * 100}%`;
  });
}

function setStatus(text, isError = false) {
  statusEl.hidden = !text;
  statusEl.textContent = text;
  statusEl.classList.toggle("status--error", isError);
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const query = document.getElementById("query-input").value.trim();
  const model = getSelectedModel();
  const matchCount = parseInt(document.getElementById("match-count-input").value, 10) || 5;
  if (!query) return;

  submitBtn.disabled = true;
  submitBtn.textContent = "실행 중...";
  setStatus("Naive / Advanced 파이프라인 동시 실행 중 — 임베딩 → 검색 → (Advanced만) Rerank → 답변 생성");
  resultsEl.hidden = true;
  speedEl.hidden = true;

  try {
    const res = await fetch("/api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, model, match_count: matchCount }),
    });

    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.detail || `요청 실패 (${res.status})`);
    }

    const data = await res.json();
    renderPanel("naive", data.naive);
    renderPanel("advanced", data.advanced);
    renderSpeedBar(data.naive.total_ms, data.advanced.total_ms);
    resultsEl.hidden = false;
    setStatus("");
  } catch (err) {
    setStatus(`오류: ${err.message}`, true);
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "비교 실행";
  }
});

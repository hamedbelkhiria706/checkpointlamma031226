const state = {
  scenarios: [],
  defaultExamples: [],
  examples: [],
  expected: null,
};

const els = {
  executionMode: document.getElementById("executionMode"),
  llmConfig: document.getElementById("llmConfig"),
  baseUrl: document.getElementById("baseUrl"),
  modelName: document.getElementById("modelName"),
  apiKey: document.getElementById("apiKey"),
  presetBar: document.getElementById("presetBar"),
  emailInput: document.getElementById("emailInput"),
  expectedBanner: document.getElementById("expectedBanner"),
  expectedValue: document.getElementById("expectedValue"),
  examplesList: document.getElementById("examplesList"),
  btnZeroShot: document.getElementById("btnZeroShot"),
  btnFewShot: document.getElementById("btnFewShot"),
  btnCompare: document.getElementById("btnCompare"),
  btnResetExamples: document.getElementById("btnResetExamples"),
  btnAddExample: document.getElementById("btnAddExample"),
  zeroShotCategory: document.getElementById("zeroShotCategory"),
  zeroShotMeta: document.getElementById("zeroShotMeta"),
  zeroShotPrompt: document.getElementById("zeroShotPrompt"),
  fewShotCategory: document.getElementById("fewShotCategory"),
  fewShotMeta: document.getElementById("fewShotMeta"),
  fewShotPrompt: document.getElementById("fewShotPrompt"),
};

function buildZeroShotPreview(email) {
  const cleaned = email.trim().replace(/^"+|"+$/g, "");
  return `Classify the following email as Work, Personal, or Spam:\n\n"${cleaned}"`;
}

function buildFewShotPreview(email, examples) {
  const lines = [
    "Classify each email into one of the following categories: Work, Personal, or Spam.",
    "",
  ];
  for (const ex of examples) {
    if (!ex.email.trim()) continue;
    const cleanedEx = ex.email.trim().replace(/^"+|"+$/g, "");
    lines.push(`Email: "${cleanedEx}"`);
    lines.push(`Category: ${ex.category}`);
    lines.push("");
  }
  const cleanedTarget = email.trim().replace(/^"+|"+$/g, "");
  lines.push(`Email: "${cleanedTarget}"`);
  lines.push("Category:");
  return lines.join("\n");
}

function updatePromptPreviews() {
  const email = els.emailInput.value;
  els.zeroShotPrompt.textContent = buildZeroShotPreview(email);
  els.fewShotPrompt.textContent = buildFewShotPreview(email, state.examples);
}

function setBadge(element, category) {
  element.textContent = category || "—";
  element.className = "result-badge";
  if (category === "Work") element.classList.add("badge-work");
  else if (category === "Personal") element.classList.add("badge-personal");
  else if (category === "Spam") element.classList.add("badge-spam");
  else element.classList.add("neutral");
}

function renderExamples() {
  els.examplesList.innerHTML = "";
  state.examples.forEach((item, index) => {
    const row = document.createElement("div");
    row.className = "example-row";

    const input = document.createElement("input");
    input.type = "text";
    input.value = item.email;
    input.placeholder = "Example email text";
    input.addEventListener("input", (e) => {
      state.examples[index].email = e.target.value;
      updatePromptPreviews();
    });

    const select = document.createElement("select");
    ["Work", "Personal", "Spam"].forEach((cat) => {
      const opt = document.createElement("option");
      opt.value = cat;
      opt.textContent = cat;
      if (item.category === cat) opt.selected = true;
      select.appendChild(opt);
    });
    select.addEventListener("change", (e) => {
      state.examples[index].category = e.target.value;
      updatePromptPreviews();
    });

    const removeBtn = document.createElement("button");
    removeBtn.className = "btn-remove";
    removeBtn.type = "button";
    removeBtn.textContent = "×";
    removeBtn.addEventListener("click", () => {
      state.examples.splice(index, 1);
      renderExamples();
      updatePromptPreviews();
    });

    row.appendChild(input);
    row.appendChild(select);
    row.appendChild(removeBtn);
    els.examplesList.appendChild(row);
  });
}

function renderPresets() {
  els.presetBar.innerHTML = "";
  state.scenarios.forEach((scenario, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "preset-btn" + (idx === 0 ? " active" : "");
    btn.textContent = scenario.title;
    btn.addEventListener("click", () => {
      document
        .querySelectorAll(".preset-btn")
        .forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      applyScenario(scenario);
    });
    els.presetBar.appendChild(btn);
  });
}

function applyScenario(scenario) {
  els.emailInput.value = scenario.email;
  state.expected = scenario.expected || null;
  if (state.expected) {
    els.expectedBanner.classList.remove("hidden");
    els.expectedValue.textContent = state.expected;
  } else {
    els.expectedBanner.classList.add("hidden");
  }
  updatePromptPreviews();
}

function buildRequestPayload(extra = {}) {
  const mode = els.executionMode.value;
  const payload = {
    email: els.emailInput.value.trim(),
    mode,
    examples: state.examples.filter((ex) => ex.email.trim().length > 0),
    ...extra,
  };
  if (mode === "llm") {
    payload.base_url = els.baseUrl.value.trim();
    payload.model = els.modelName.value.trim();
    payload.api_key = els.apiKey.value.trim();
  }
  return payload;
}

function renderResult(target, data) {
  const categoryEl =
    target === "zero-shot" ? els.zeroShotCategory : els.fewShotCategory;
  const metaEl = target === "zero-shot" ? els.zeroShotMeta : els.fewShotMeta;
  const promptEl =
    target === "zero-shot" ? els.zeroShotPrompt : els.fewShotPrompt;

  setBadge(categoryEl, data.category);
  promptEl.textContent = data.prompt;

  const parts = [`Provider: ${data.provider}`];
  if (data.confidence !== null && data.confidence !== undefined) {
    parts.push(`Confidence: ${Math.round(data.confidence * 100)}%`);
  }
  if (state.expected) {
    const matchText =
      data.category === state.expected ? "Matches expected" : `Expected ${state.expected}`;
    parts.push(matchText);
  }
  metaEl.textContent = parts.join(" · ");
}

async function runSingle(technique) {
  const email = els.emailInput.value.trim();
  if (!email) return;

  const metaEl = technique === "zero-shot" ? els.zeroShotMeta : els.fewShotMeta;
  metaEl.textContent = "Running classification...";

  try {
    const res = await fetch("/api/classify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildRequestPayload({ technique })),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Classification failed");
    renderResult(technique, data);
  } catch (err) {
    metaEl.textContent = `Error: ${err.message}`;
  }
}

async function runCompare() {
  const email = els.emailInput.value.trim();
  if (!email) return;

  els.zeroShotMeta.textContent = "Running classification...";
  els.fewShotMeta.textContent = "Running classification...";

  try {
    const res = await fetch("/api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildRequestPayload()),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Comparison failed");
    renderResult("zero-shot", data.zero_shot);
    renderResult("few-shot", data.few_shot);
  } catch (err) {
    els.zeroShotMeta.textContent = `Error: ${err.message}`;
    els.fewShotMeta.textContent = `Error: ${err.message}`;
  }
}

async function init() {
  const res = await fetch("/api/presets");
  const data = await res.json();
  state.scenarios = data.scenarios;
  state.defaultExamples = data.default_few_shot_examples;
  state.examples = structuredClone(data.default_few_shot_examples);

  renderPresets();
  renderExamples();
  if (state.scenarios.length > 0) {
    applyScenario(state.scenarios[0]);
  }
  await runCompare();
}

els.executionMode.addEventListener("change", () => {
  const isLlm = els.executionMode.value === "llm";
  els.llmConfig.classList.toggle("hidden", !isLlm);
});

els.emailInput.addEventListener("input", () => {
  state.expected = null;
  els.expectedBanner.classList.add("hidden");
  updatePromptPreviews();
});

els.btnZeroShot.addEventListener("click", () => runSingle("zero-shot"));
els.btnFewShot.addEventListener("click", () => runSingle("few-shot"));
els.btnCompare.addEventListener("click", runCompare);

els.btnResetExamples.addEventListener("click", () => {
  state.examples = structuredClone(state.defaultExamples);
  renderExamples();
  updatePromptPreviews();
});

els.btnAddExample.addEventListener("click", () => {
  state.examples.push({ email: "", category: "Work" });
  renderExamples();
  updatePromptPreviews();
});

document.querySelectorAll(".btn-copy").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const target = document.getElementById(btn.dataset.target);
    if (!target) return;
    await navigator.clipboard.writeText(target.textContent);
    const oldText = btn.textContent;
    btn.textContent = "Copied";
    setTimeout(() => {
      btn.textContent = oldText;
    }, 1200);
  });
});

init();

const API = "http://localhost:5000/api";

function showLoader(msg = "Processing...") {
  document.getElementById("loader-text").textContent = msg;
  document.getElementById("loader").classList.remove("hidden");
}
function hideLoader() {
  document.getElementById("loader").classList.add("hidden");
}
function showToast(msg = "Copied! 🍃") {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  setTimeout(() => t.classList.add("hidden"), 2000);
}
async function callAPI(endpoint, body) {
  const res = await fetch(`${API}/${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok || data.error) throw new Error(data.error || "API error");
  return data;
}

// Tab switching
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`panel-${tab}`).classList.add("active");
  });
});

// Pill group
document.querySelectorAll(".pill-group").forEach((group) => {
  group.querySelectorAll(".pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      group.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
    });
  });
});

// Language chips
document.querySelectorAll(".lang-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.getElementById("tr-lang").value = chip.dataset.lang;
  });
});

// SUMMARIZE
document.getElementById("sum-run").addEventListener("click", async () => {
  const text = document.getElementById("sum-input").value.trim();
  if (!text) return alert("Please enter some text to summarize.");
  const length = document.querySelector("#sum-length .pill.active")?.dataset.val || "medium";
  const resultBox = document.getElementById("sum-result");
  const copyBtn = document.getElementById("sum-copy");
  showLoader("Summarizing your text... 🍃");
  resultBox.innerHTML = "";
  copyBtn.classList.add("hidden");
  try {
    const data = await callAPI("summarize", { text, length });
    resultBox.textContent = data.result;
    copyBtn.classList.remove("hidden");
    copyBtn.onclick = () => { navigator.clipboard.writeText(data.result); showToast("Copied! 🍃"); };
  } catch (err) {
    resultBox.innerHTML = `<span style="color:#c62828">Error: ${err.message}</span>`;
  } finally {
    hideLoader();
  }
});

// TRANSLATE
document.getElementById("tr-run").addEventListener("click", async () => {
  const text = document.getElementById("tr-input").value.trim();
  const lang = document.getElementById("tr-lang").value.trim() || "Spanish";
  if (!text) return alert("Please enter some text to translate.");
  const resultBox = document.getElementById("tr-result");
  const copyBtn = document.getElementById("tr-copy");
  showLoader(`Translating to ${lang}... 🌸`);
  resultBox.innerHTML = "";
  copyBtn.classList.add("hidden");
  try {
    const data = await callAPI("translate", { text, lang });
    resultBox.textContent = data.result;
    copyBtn.classList.remove("hidden");
    copyBtn.onclick = () => { navigator.clipboard.writeText(data.result); showToast("Copied! 🌸"); };
  } catch (err) {
    resultBox.innerHTML = `<span style="color:#c62828">Error: ${err.message}</span>`;
  } finally {
    hideLoader();
  }
});

// SENTIMENT
document.getElementById("se-run").addEventListener("click", async () => {
  const text = document.getElementById("se-input").value.trim();
  const detailed = document.getElementById("se-detailed").checked;
  if (!text) return alert("Please enter some text to analyse.");
  const resultBox = document.getElementById("se-result");
  showLoader("Reading the mood... 🦋");
  resultBox.innerHTML = "";
  try {
    const data = await callAPI("sentiment", { text, detailed });
    if (data.detailed) {
      const { label, score, emotions, reasoning } = data.result;
      const barWidth = Math.round(score * 120);
      resultBox.innerHTML = `
        <div class="sentiment-label label-${label.toLowerCase()}">${label}</div>
        <div class="sentiment-detail">
          <div class="detail-row">
            <span class="detail-key">Confidence</span>
            <span class="detail-val">
              <span class="confidence-bar" style="width:${barWidth}px"></span>
              ${Math.round(score * 100)}%
            </span>
          </div>
          <div class="detail-row">
            <span class="detail-key">Emotions</span>
            <span class="detail-val">
              ${emotions?.length ? emotions.map(e => `<span class="emotion-tag">${e}</span>`).join("") : "None detected"}
            </span>
          </div>
          <div class="detail-row" style="flex-direction:column;gap:6px;margin-top:8px">
            <span class="detail-key">Reasoning</span>
            <span class="detail-val" style="font-size:13px;line-height:1.8">${reasoning}</span>
          </div>
        </div>`;
    } else {
      const label = data.result;
      resultBox.innerHTML = `<div class="sentiment-label label-${label.toLowerCase()}">${label}</div>`;
    }
  } catch (err) {
    resultBox.innerHTML = `<span style="color:#c62828">Error: ${err.message}</span>`;
  } finally {
    hideLoader();
  }
});
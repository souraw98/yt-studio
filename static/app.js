const state = {
  niches: [],
  activeNiche: null,
  formulas: [],
  lastPlanMarkdown: "",
  scenes: [],
  seo: null,
  renderedProject: null,
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function switchTab(tabId) {
  $$(".step-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabId));
  $$(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabId}`));
}

$$(".step-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

async function api(path, method = "GET", body = null) {
  const opts = { method, headers: { "Content-Type": "application/json" } };
  if (body !== null) opts.body = JSON.stringify(body);
  const res = await fetch(path, opts);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function selectNiche(niche) {
  state.activeNiche = niche;
  $("#activeNicheLabel").textContent = niche.name;
  $$(".niche-card").forEach((c) => c.classList.toggle("selected", c.dataset.id === niche.id));
  $("#viralJsonInput").value = JSON.stringify(niche.sample_videos, null, 2);
}

function renderNiches() {
  const grid = $("#nicheGrid");
  grid.innerHTML = "";
  state.niches.forEach((n) => {
    const card = document.createElement("div");
    card.className = "niche-card";
    card.dataset.id = n.id;
    card.innerHTML = `
      <h3>${n.name}</h3>
      <p class="tagline">${n.tagline}</p>
      <div class="metrics-row">
        <span class="pill">Speed: <strong>${n.speed_score}/100</strong></span>
        <span class="pill">Tier-1 RPM: <strong>${n.rpm_tier1}</strong></span>
        <span class="pill">India RPM: <strong>${n.rpm_india}</strong></span>
      </div>
      <div class="hint">Format: ${n.format}</div>
      <ul class="levers">
        ${n.monetization_levers.map((l) => `<li>${l}</li>`).join("")}
      </ul>
      <button class="btn primary" style="margin-top:auto;">Use This Niche →</button>
    `;
    card.addEventListener("click", (e) => {
      selectNiche(n);
      if (e.target.tagName === "BUTTON") {
        switchTab("viral");
        runViralAnalysis();
      }
    });
    grid.appendChild(card);
  });
}

async function runViralAnalysis() {
  const out = $("#viralResults");
  try {
    const videos = JSON.parse($("#viralJsonInput").value || "[]");
    const minMult = parseFloat($("#minMultiple").value || "1.5");
    const data = await api("/api/viral/analyze", "POST", { videos, min_multiple: minMult });

    const skippedHtml = data.skipped_thin_channels.length
      ? `<p class="hint">Skipped (&lt;4 videos): ${data.skipped_thin_channels.map((s) => `${s.channel} (${s.count})`).join(", ")}</p>`
      : "";

    const rowsHtml = data.outliers.length
      ? `<table>
          <thead><tr><th>Multiple</th><th>Views</th><th>Ch. Median</th><th>Channel</th><th>Title &amp; Formula</th></tr></thead>
          <tbody>
            ${data.outliers.map((o) => `
              <tr>
                <td><span class="badge ${o.multiple >= 4 ? "strong" : "workable"}">${o.multiple}x</span></td>
                <td>${o.views.toLocaleString()}</td>
                <td>${o.median.toLocaleString()}</td>
                <td>${o.channel}</td>
                <td>
                  <strong>${o.title}</strong><br/>
                  <span class="hint">Formula: ${o.formula}</span>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>`
      : `<p class="hint">No videos cleared ${minMult}x median. Lower the threshold or add more videos.</p>`;

    const formulasHtml = data.formula_breakdown.length
      ? `<div class="metrics-row" style="margin-top:12px;">
          ${data.formula_breakdown.map((f) => `<span class="pill">${f.count}x ${f.formula}</span>`).join("")}
         </div>`
      : "";

    out.innerHTML = `
      <div class="card">
        <h3>Outliers (${data.outliers.length} of ${data.total_videos} videos across ${data.total_channels} channels)</h3>
        ${skippedHtml}
        ${rowsHtml}
        ${formulasHtml}
      </div>
    `;
  } catch (err) {
    out.innerHTML = `<div class="card"><span class="bad">${err.message}</span></div>`;
  }
}

async function scoreHook() {
  const out = $("#hookResult");
  try {
    const hook = $("#hookInput").value;
    const d = await api("/api/hook/score", "POST", { hook });
    const bandCls = d.band.toLowerCase();
    const bars = Object.entries(d.properties).map(([k, v]) => `
      <div class="bar-row">
        <span>${k}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${v}%"></div></div>
        <strong>${v}</strong>
      </div>
    `).join("");

    out.innerHTML = `
      <div class="card" style="margin-bottom:0;">
        <div class="metrics-row" style="align-items:center; justify-content:space-between;">
          <div>Verdict: <strong>${d.verdict}/100</strong> <span class="badge ${bandCls}">${d.band}</span></div>
          <span class="hint">${d.word_count} words · Formula: <strong>${d.formula}</strong></span>
        </div>
        <div style="margin-top:10px;">${bars}</div>
        <p class="hint" style="margin-top:10px;"><strong>Weakest (${d.weakest}):</strong> ${d.fix}</p>
      </div>
    `;
  } catch (err) {
    out.innerHTML = `<p class="bad">${err.message}</p>`;
  }
}

async function lintTitle() {
  const out = $("#titleResult");
  try {
    const title = $("#titleInput").value;
    const thumb = $("#thumbInput").value;
    const d = await api("/api/title/lint", "POST", { title, thumb });
    $("#planAnchorTitle").value = d.title;

    const bandCls = d.score >= 80 ? "strong" : d.score >= 60 ? "workable" : "weak";
    out.innerHTML = `
      <div class="card" style="margin-bottom:0;">
        <div class="metrics-row" style="justify-content:space-between; align-items:center;">
          <div>Score: <strong>${d.score}/100</strong> <span class="badge ${bandCls}">${d.chars} chars</span></div>
          <span class="hint">Mobile feed preview: <code>${d.mobile_preview}</code></span>
        </div>
        <ul class="issue-list">
          ${d.issues.map((i) => `<li class="bad">✗ [${i.kind}] ${i.message}</li>`).join("")}
          ${d.good.map((g) => `<li class="ok">✓ ${g}</li>`).join("")}
        </ul>
      </div>
    `;
  } catch (err) {
    out.innerHTML = `<p class="bad">${err.message}</p>`;
  }
}

async function generatePlan() {
  const out = $("#planResult");
  try {
    const payload = {
      niche_name: state.activeNiche ? state.activeNiche.name : "AI Tools & Workflow Automation",
      weekly_hours: parseInt($("#planHours").value || "10", 10),
      best_day: $("#planDay").value,
      anchor_title: $("#planAnchorTitle").value,
      half_made: $("#planHalfMade").value,
    };
    const d = await api("/api/plan/generate", "POST", payload);
    state.lastPlanMarkdown = d.markdown;
    out.innerHTML = `
      <table>
        <thead><tr><th>Day</th><th>Format</th><th>Working Title</th><th>Promise</th><th>Hours</th></tr></thead>
        <tbody>
          ${d.rows.map((r) => `
            <tr>
              <td><strong>${r.day}</strong></td>
              <td>${r.format}</td>
              <td>${r.working_title}</td>
              <td>${r.promise}</td>
              <td>${r.hours}h</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
      <p class="hint" style="margin-top:12px;"><strong>If the week goes wrong:</strong> ${d.drop_first}</p>
    `;
  } catch (err) {
    out.innerHTML = `<p class="bad">${err.message}</p>`;
  }
}

function renderFormulas() {
  const list = $("#formulaList");
  list.innerHTML = "";
  state.formulas.forEach((f) => {
    const el = document.createElement("div");
    el.className = "formula-item";
    el.innerHTML = `<strong>${f.name}</strong><span>${f.template || f.example || ""}</span>`;
    el.addEventListener("click", () => {
      $("#hookInput").value = f.example || f.template || "";
      scoreHook();
    });
    list.appendChild(el);
  });
}

async function init() {
  const [health, nicheRes, formulaRes] = await Promise.all([
    api("/api/health"),
    api("/api/niches"),
    api("/api/formulas"),
  ]);

  $("#ytdlpStatus").textContent = health.yt_dlp
    ? "yt-dlp detected"
    : "yt-dlp not installed (paste JSON or use niche sample)";
  $("#collectChannelBtn").disabled = !health.yt_dlp;

  state.niches = nicheRes.niches;
  state.formulas = formulaRes.formulas;
  renderNiches();
  renderFormulas();
  if (state.niches.length) selectNiche(state.niches[0]);

  $("#loadSampleBtn").addEventListener("click", () => {
    if (state.activeNiche) {
      $("#viralJsonInput").value = JSON.stringify(state.activeNiche.sample_videos, null, 2);
    }
  });
  $("#analyzeViralBtn").addEventListener("click", runViralAnalysis);
  $("#collectChannelBtn").addEventListener("click", async () => {
    const url = $("#channelUrlInput").value.trim();
    if (!url) return;
    try {
      const data = await api("/api/viral/collect", "POST", { url });
      const existing = JSON.parse($("#viralJsonInput").value || "[]");
      $("#viralJsonInput").value = JSON.stringify([...existing, ...data.videos], null, 2);
      runViralAnalysis();
    } catch (err) {
      alert(err.message);
    }
  });

  $("#scoreHookBtn").addEventListener("click", scoreHook);
  $("#sampleHookBtn").addEventListener("click", () => {
    $("#hookInput").value = "Why are you still wasting 4 hours every week on manual invoices until you try this 3-step AI setup?";
    scoreHook();
  });

  $("#lintTitleBtn").addEventListener("click", lintTitle);
  $("#generatePlanBtn").addEventListener("click", generatePlan);
  $("#copyPlanBtn").addEventListener("click", async () => {
    if (!state.lastPlanMarkdown) await generatePlan();
    await navigator.clipboard.writeText(state.lastPlanMarkdown);
    $("#copyPlanBtn").textContent = "Copied!";
    setTimeout(() => ($("#copyPlanBtn").textContent = "Copy Markdown"), 1500);
  });

  $("#buildScriptBtn").addEventListener("click", buildVideoScript);
  $("#renderVideoBtn").addEventListener("click", renderVideo);
  $("#publishYtBtn").addEventListener("click", publishYouTube);
}

function renderScenesEditor() {
  const box = $("#scenesContainer");
  box.innerHTML = "";
  state.scenes.forEach((s, idx) => {
    const card = document.createElement("div");
    card.className = "scene-card";
    card.innerHTML = `
      <div class="scene-card-head">
        <span>Scene ${idx + 1} · ${s.label}</span>
        <span class="hint">${s.visual_cue || ""}</span>
      </div>
      <input type="text" class="scene-heading" data-idx="${idx}" value="${s.heading.replace(/"/g, "&quot;")}" style="margin-bottom:8px;" />
      <textarea class="scene-narration" data-idx="${idx}" rows="2">${s.narration}</textarea>
    `;
    box.appendChild(card);
  });

  $$(".scene-heading").forEach((el) => {
    el.addEventListener("input", (e) => {
      state.scenes[parseInt(e.target.dataset.idx, 10)].heading = e.target.value;
    });
  });
  $$(".scene-narration").forEach((el) => {
    el.addEventListener("input", (e) => {
      state.scenes[parseInt(e.target.dataset.idx, 10)].narration = e.target.value;
    });
  });
}

async function buildVideoScript() {
  const niche_name = state.activeNiche ? state.activeNiche.name : "AI Tools & Workflow Automation";
  const title = $("#titleInput").value.trim() || $("#planAnchorTitle").value.trim();
  const hook = $("#hookInput").value.trim();
  const thumb_text = $("#thumbInput").value.trim();

  const d = await api("/api/video/script", "POST", { niche_name, title, hook, thumb_text });
  state.scenes = d.scenes;
  state.seo = d.seo;
  renderScenesEditor();

  $("#pubTitle").value = d.seo.title;
  $("#pubDesc").value = d.seo.description;
  $("#pubTags").value = d.seo.tags.join(", ");
}

async function renderVideo() {
  const out = $("#renderResult");
  if (!state.scenes.length) await buildVideoScript();
  out.innerHTML = `<div class="card"><span class="hint">Rendering MP4, audio, captions, and thumbnail...</span></div>`;
  try {
    const payload = {
      title: $("#titleInput").value.trim() || (state.seo && state.seo.title) || "Untitled Video",
      thumb_text: $("#thumbInput").value.trim(),
      scenes: state.scenes,
      seo: state.seo || {},
      aspect: $("#videoAspect").value,
      tts_provider: $("#ttsProvider").value,
      api_key: $("#ttsApiKey").value.trim(),
    };
    const d = await api("/api/video/render", "POST", payload);
    state.renderedProject = d;
    out.innerHTML = `
      <div class="card" style="margin-bottom:0;">
        <div class="metrics-row" style="justify-content:space-between; align-items:center;">
          <div><strong>Rendered!</strong> <span class="badge strong">${d.duration_sec}s · ${d.aspect}</span></div>
          <span class="hint">Audio: ${d.tts_used.join(", ")} · Project: <code>${d.project_id}</code></span>
        </div>
        <div class="media-preview">
          <div>
            <p class="hint">Video Preview</p>
            <video controls src="${d.video_url}"></video>
          </div>
          <div>
            <p class="hint">Thumbnail Preview</p>
            <img src="${d.thumbnail_url}" alt="Generated Thumbnail" />
          </div>
        </div>
        <div class="toolbar">
          <a class="btn primary" href="${d.video_url}" download="video.mp4">Download MP4</a>
          <a class="btn" href="${d.thumbnail_url}" download="thumbnail.png">Download Thumbnail</a>
          <a class="btn" href="${d.captions_url}" download="captions.srt">Download SRT</a>
          <button class="btn accent" id="goPublishBtn">Continue to SEO &amp; Post →</button>
        </div>
      </div>
    `;
    $("#goPublishBtn").addEventListener("click", () => switchTab("publish"));
  } catch (err) {
    out.innerHTML = `<div class="card"><span class="bad">${err.message}</span></div>`;
  }
}

async function publishYouTube() {
  const out = $("#publishResult");
  if (!state.renderedProject) {
    out.innerHTML = `<div class="card"><span class="bad">Render a video in Step 6 first.</span></div>`;
    return;
  }
  try {
    const tags = $("#pubTags").value.split(",").map((t) => t.trim()).filter(Boolean);
    const d = await api("/api/youtube/publish", "POST", {
      project_id: state.renderedProject.project_id,
      title: $("#pubTitle").value.trim(),
      description: $("#pubDesc").value,
      tags,
      privacy: $("#pubPrivacy").value,
    });
    if (d.uploaded) {
      out.innerHTML = `
        <div class="card"><span class="ok">✓ Published!</span>
          <a href="${d.youtube_url}" target="_blank" rel="noopener">${d.youtube_url}</a> (${d.privacy})
        </div>`;
    } else {
      out.innerHTML = `
        <div class="card">
          <p><strong>Upload-ready bundle saved</strong> at <code>${d.bundle_dir}</code></p>
          <p class="hint">${d.message}</p>
        </div>`;
    }
  } catch (err) {
    out.innerHTML = `<div class="card"><span class="bad">${err.message}</span></div>`;
  }
}

init();

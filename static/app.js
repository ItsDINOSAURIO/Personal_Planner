/* Personal Health Planner SPA client (consumes versioned /api/v1 REST API) */

import {
  cacheLastSummary,
  isSyncPending,
  loadCachedSummary,
  loadLocalOnboarding,
  saveLocalOnboarding,
  setSyncPending,
  updateSyncBadge,
} from "/static/sync.js";

const API = "/api/v1";

const state = {
  view: "today",
  tier: "cheap",
  optimizeFor: "balanced",
  weekStart: localMondayISO(),
  dayTemplates: [],
  ingredients: [],
  training: null,
  lastPlan: null,
  lockedIngredients: [], // [{slot, ingredient_id, fixed_grams?}]
  excludedIds: [],
  onboarding: {
    status: "not_started",
    current_step: 1,
    answers: {},
    updated_at: null,
  },
};

function localDateISO(d = new Date()) {
  const z = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`;
}

function localMondayISO(d = new Date()) {
  const copy = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const shift = (copy.getDay() + 6) % 7;
  copy.setDate(copy.getDate() - shift);
  return localDateISO(copy);
}

function esc(val) {
  return String(val ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function toast(msg, isErr = false) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = "toast show" + (isErr ? " err" : "");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.className = "toast"; }, 2800);
}

async function api(path, opts = {}) {
  const headers = opts.rawBody ? (opts.headers || {}) : { "Content-Type": "application/json", ...(opts.headers || {}) };
  const res = await fetch(`${API}${path}`, { ...opts, headers });
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      detail = body?.error?.message || body?.detail || detail;
    } catch (_) { /* ignore */ }
    throw new Error(detail);
  }
  return res.json();
}

function modeLabel(mode) {
  if (mode === "mobility_only") return ["Mobility only (clearance pending)", "critical"];
  if (mode === "recovery_modified") return ["Recovery modified", "warning"];
  return ["Full progression", ""];
}

function switchView(viewName) {
  state.view = viewName;
  document.querySelectorAll(".view").forEach((el) => {
    el.classList.toggle("active", el.id === `view-${viewName}`);
  });
  document.querySelectorAll(".nav-item").forEach((el) => {
    el.classList.toggle("active", el.dataset.view === viewName);
  });
  document.getElementById("sidebar").classList.remove("open");
  loadActiveView();
}

async function loadActiveView() {
  try {
    if (state.view === "today") await loadToday();
    else if (state.view === "schedule") await loadSchedule();
    else if (state.view === "training") await loadTraining();
    else if (state.view === "nutrition") await loadNutrition();
    else if (state.view === "research") await loadResearch();
    else if (state.view === "profile") await loadProfile();
  } catch (err) {
    toast(err.message, true);
  }
}

/* --------------------------------------------------------------------------
 * TODAY
 * ------------------------------------------------------------------------ */
async function loadToday() {
  const data = await api(`/dashboard?tier=${state.tier}`);
  const { profile, safety, next_session, today_schedule, nutrition, meal_plan_preview, research_summary } = data;

  document.getElementById("today-subtitle").textContent =
    `${data.today} · ${profile.age}y ${profile.sex} · ${profile.height_cm} cm · ${nutrition.current_weight_kg} kg · ${profile.location}`;

  const [mLabel, mClass] = modeLabel(safety.mode);
  document.getElementById("today-mode-pill").innerHTML = `<span class="badge ${mClass}">${esc(mLabel)}</span>`;
  document.getElementById("mobile-mode-badge").textContent = mLabel.split(" ")[0];
  document.getElementById("mobile-mode-badge").className = `badge ${mClass}`;

  document.getElementById("safety-banners").innerHTML = safety.alerts
    .map((a) => `
      <div class="banner ${esc(a.severity)}">
        <div><strong>${esc(a.title)}</strong>${esc(a.message)}</div>
        <span class="badge ${a.severity === "critical" ? "critical" : a.severity === "warning" ? "warning" : "info"}">${esc(a.evidence)}</span>
      </div>
    `).join("");

  const totalAudited = Object.values(research_summary).reduce((s, n) => s + n, 0);
  const unverified = research_summary["unverified-pmid"] || 0;
  document.getElementById("today-kpis").innerHTML = `
    <div class="kpi">
      <div class="kpi-label">Calorie Target</div>
      <div class="kpi-value">${nutrition.suggested_kcal} kcal</div>
      <div class="kpi-note">Protein ${nutrition.protein_target_g} g (plateau ${nutrition.protein_evidence_plateau_g} g)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Tuned Plan (${esc(meal_plan_preview.tier)})</div>
      <div class="kpi-value">MXN $${meal_plan_preview.daily_totals.cost_mxn}</div>
      <div class="kpi-note">Match ${meal_plan_preview.macro_score}/100 · $${meal_plan_preview.weekly_cost_mxn}/wk</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">14-Day Weight Avg</div>
      <div class="kpi-value">${nutrition.trend.avg_14d_kg ?? nutrition.current_weight_kg} kg</div>
      <div class="kpi-note">${nutrition.trend.weekly_delta_kg != null ? `${nutrition.trend.weekly_delta_kg > 0 ? "+" : ""}${nutrition.trend.weekly_delta_kg} kg/wk` : `${nutrition.trend.logs_last_7d} logs this week`}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Research Audit</div>
      <div class="kpi-value">${totalAudited - unverified}/${totalAudited}</div>
      <div class="kpi-note">${unverified ? `${unverified} flagged PMID` : "All PMIDs resolved"}${data.pending_suggestions ? ` · ${data.pending_suggestions} tip(s)` : ""}</div>
    </div>
  `;

  if (next_session) {
    document.getElementById("today-next-session").innerHTML = `
      <p style="margin:0 0 8px"><strong>Session ${esc(next_session.code)}: ${esc(next_session.name)}</strong> · ${next_session.duration_min} min</p>
      <p class="hint" style="margin-bottom:8px">${esc(next_session.effective_note)}</p>
      <ul class="clean-list">
        ${next_session.items.slice(0, 4).map((i) => `<li><span>${esc(i.exercise)}</span><span class="muted">${esc(i.active_prescription)}</span></li>`).join("")}
      </ul>
    `;
  }

  const dt = meal_plan_preview.daily_totals;
  const eaten = meal_plan_preview.eaten_today || { kcal: 0, protein_g: 0 };
  document.getElementById("today-nutrition-preview").innerHTML = `
    <p style="margin:0 0 8px">Tier: <span class="badge ${esc(meal_plan_preview.tier)}">${esc(meal_plan_preview.tier)}</span> · Match: <strong>${meal_plan_preview.macro_score}/100</strong> · Fiber: <strong>${dt.fiber_g} g</strong></p>
    <p class="hint">${esc(nutrition.adjustment_reason)}</p>
    <ul class="clean-list">
      <li><span>Eaten today</span><strong>${eaten.kcal} kcal · ${eaten.protein_g} g P</strong></li>
      <li><span>Tuned plan totals</span><strong>${dt.kcal} kcal · ${dt.protein_g} g P</strong></li>
      <li><span>Estimated weekly basket</span><strong>MXN $${meal_plan_preview.weekly_cost_mxn}</strong></li>
      <li><span>Price alerts</span><span>${meal_plan_preview.stale_ingredient_slots > 0 ? `<span class="badge warning">${meal_plan_preview.stale_ingredient_slots} stale (&gt;1d)</span>` : `<span class="badge">Fresh</span>`}</span></li>
    </ul>
  `;

  if (today_schedule) {
    document.getElementById("today-schedule-title").textContent = `Today: ${today_schedule.label}`;
    document.getElementById("today-schedule-health").innerHTML = `
      <span class="badge">Sleep: ${today_schedule.health.sleep_hours} h</span>
      <span class="badge ${today_schedule.health.has_morning_movement ? "" : "warning"}">${today_schedule.health.has_morning_movement ? "AM movement (<14:00)" : "No AM movement"}</span>
      <span class="badge ${today_schedule.health.has_leisure_block ? "" : "warning"}">${today_schedule.health.has_leisure_block ? "Leisure preserved" : "Add leisure"}</span>
    `;
    document.getElementById("today-schedule-list").innerHTML = today_schedule.blocks
      .map(([t, label]) => `<div class="tl-row"><span class="tl-time">${esc(t)}</span><span>${esc(label)}</span></div>`)
      .join("");
  }

  const todayISO = localDateISO();
  document.querySelector('#checkin-form input[name="log_date"]').value = todayISO;
  document.querySelector('#weight-form input[name="log_date"]').value = todayISO;
}

/* --------------------------------------------------------------------------
 * SCHEDULE & .ICS
 * ------------------------------------------------------------------------ */
async function loadSchedule() {
  const [templates, week] = await Promise.all([
    api("/schedules/templates"),
    api(`/schedules/week?week_start=${encodeURIComponent(state.weekStart)}`),
  ]);
  state.dayTemplates = templates;
  document.getElementById("week-start-input").value = week.week_start;

  const dayNames = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
  const opts = templates.map((t) => `<option value="${esc(t.code)}">${esc(t.code)} (${t.is_office_day ? "Office" : t.code === "Day3" ? "Weekend" : "WFH"})</option>`).join("");

  document.getElementById("day-selects").innerHTML = dayNames
    .map((dn, i) => `<label>${dn}<select class="day-type-select" data-day="${i}">${opts}</select></label>`)
    .join("");
  document.querySelectorAll(".day-type-select").forEach((sel, i) => {
    sel.value = week.days[i] || "Day1";
  });

  document.getElementById("day-templates-grid").innerHTML = templates
    .map((t) => `
      <article class="card">
        <h3>${esc(t.label)}</h3>
        <p class="hint">${esc(t.description)}</p>
        <div class="pill-row">
          <span class="badge">${t.health.sleep_hours} h sleep</span>
          <span class="badge muted">${t.health.block_count} blocks</span>
        </div>
        ${t.health.notes.map((n) => `<p class="hint" style="margin:2px 0">• ${esc(n)}</p>`).join("")}
        <div class="day-blocks-scroll">
          ${t.blocks.map(([tm, lb]) => `<div class="tl-row"><span class="tl-time">${esc(tm)}</span><span>${esc(lb)}</span></div>`).join("")}
        </div>
      </article>
    `).join("");
}

/* --------------------------------------------------------------------------
 * TRAINING & LIBRARY
 * ------------------------------------------------------------------------ */
async function loadTraining() {
  const data = await api("/training");
  state.training = data;
  document.getElementById("training-next-badge").textContent = `Next: Session ${data.next_session_code}`;
  document.querySelector('#training-log-form input[name="log_date"]').value = localDateISO();
  document.getElementById("log-session-select").value = data.next_session_code;

  document.getElementById("training-safety-note").innerHTML = data.safety.alerts
    .map((a) => `<div class="banner ${esc(a.severity)}" style="margin-bottom:8px"><div><strong>${esc(a.title)}</strong>${esc(a.message)}</div><span class="badge">${esc(a.evidence)}</span></div>`)
    .join("");

  document.getElementById("sessions-grid").innerHTML = data.sessions
    .map((s) => `
      <article class="card">
        <div class="card-head">
          <h3>Session ${esc(s.code)} — ${esc(s.name)}</h3>
          <span class="badge ${s.effective_status === "gated_mobility_only" ? "critical" : s.effective_status === "recovery_reduced" ? "warning" : ""}">
            ${s.code === data.next_session_code ? "Up next · " : ""}${s.duration_min} min
          </span>
        </div>
        <p class="hint">${esc(s.effective_note)}</p>
        <ul class="clean-list">
          ${s.items.map((it) => `<li><span>${esc(it.exercise)}</span><span class="muted" style="text-align:right">${esc(it.active_prescription)}</span></li>`).join("")}
        </ul>
      </article>
    `).join("");

  document.getElementById("training-logs-list").innerHTML = data.recent_logs.length
    ? `<ul class="clean-list">${data.recent_logs.map((l) => `<li><span><strong>${esc(l.log_date)}</strong> · Session ${esc(l.session_code)} (${esc(l.status)})</span><span class="muted">${l.rpe ? `RPE ${l.rpe}` : ""}${l.chest_symptom ? " · ⚠ Chest" : ""}${l.neck_symptom ? " · ⚠ Neck" : ""}</span></li>`).join("")}</ul>`
    : `<p class="hint">No sessions logged yet.</p>`;

  renderExercises();
}

function renderExercises() {
  if (!state.training) return;
  const neckOnly = document.getElementById("filter-neck-safe").checked;
  const list = state.training.exercises.filter((e) => !neckOnly || e.neck_safe);
  document.getElementById("exercise-library-grid").innerHTML = list
    .map((e) => `
      <div class="ex-card">
        <div class="card-head" style="margin-bottom:2px">
          <h3>${esc(e.name)}</h3>
          <span class="badge ${e.neck_safe ? "cheap" : "warning"}">${e.neck_safe ? "Neck-safe" : "Caution"}</span>
        </div>
        <p><b>Setup:</b> ${esc(e.setup)}</p>
        <p><b>Move:</b> ${esc(e.execution)}</p>
        <p><b>Breath:</b> ${esc(e.breathing)}</p>
        <p><b>Avoid:</b> ${esc(e.avoid)}</p>
        ${e.ace_url ? `<a href="${esc(e.ace_url)}" target="_blank" rel="noopener">ACE form guide ↗</a>` : ""}
      </div>
    `).join("");
}

/* --------------------------------------------------------------------------
 * [HIGH PRIORITY] NUTRITION, MACRO TUNER & MARKET PRICES
 * ------------------------------------------------------------------------ */
function collectOptimizeRequest() {
  const numOrNull = (id) => {
    const v = document.getElementById(id)?.value;
    return v !== "" && v != null ? Number(v) : null;
  };
  return {
    tier: state.tier,
    optimize_for: document.getElementById("opt-mode")?.value || state.optimizeFor,
    target_kcal: numOrNull("opt-kcal"),
    target_protein_g: numOrNull("opt-protein"),
    target_carbs_g: numOrNull("opt-carbs"),
    target_fat_g: numOrNull("opt-fat"),
    target_fiber_min_g: numOrNull("opt-fib-min"),
    target_fiber_max_g: numOrNull("opt-fib-max"),
    locked_ingredients: state.lockedIngredients,
    excluded_ingredient_ids: state.excludedIds,
  };
}

function progressBar(label, actual, target, unit = "g") {
  const pct = target > 0 ? Math.min(130, Math.round((actual / target) * 100)) : 0;
  const cls = pct < 80 || pct > 120 ? "warn" : "";
  return `
    <div class="macro-bar-item">
      <div class="macro-bar-top"><span>${esc(label)}</span><span>${actual}${unit} / ${target}${unit}</span></div>
      <div class="progress-track"><div class="progress-fill ${cls}" style="width:${Math.min(100, pct)}%"></div></div>
    </div>
  `;
}

async function loadNutrition() {
  const tierFilter = document.getElementById("ing-tier-filter").value;
  const catFilter = document.getElementById("ing-cat-filter").value;
  const params = new URLSearchParams();
  if (tierFilter) params.set("tier", tierFilter);
  if (catFilter) params.set("category", catFilter);

  const req = collectOptimizeRequest();
  const [optRes, ings, mealLogSum, anomalies] = await Promise.all([
    api("/nutrition/optimize", { method: "POST", body: JSON.stringify(req) }),
    api(`/ingredients${params.toString() ? "?" + params.toString() : ""}`),
    api(`/nutrition/logs/summary?log_date=${localDateISO()}`),
    api("/market/anomalies"),
  ]);

  state.ingredients = ings;
  state.lastPlan = optRes.plan;

  const { targets, plan } = optRes;
  const ds = plan.daily_summary;

  document.getElementById("solver-score-badge").textContent = `Match: ${ds.macro_score}/100`;
  document.getElementById("solver-meta-badge").textContent =
    `${plan.solver_meta.engine} · ${plan.solver_meta.iterations} iter`;

  document.getElementById("solver-warnings").innerHTML = (plan.solver_meta.warnings || [])
    .map((w) => `<div class="banner warning"><div>${esc(w)}</div></div>`)
    .join("");

  document.getElementById("nutrition-kpis").innerHTML = `
    <div class="kpi">
      <div class="kpi-label">Tuned / Target kcal</div>
      <div class="kpi-value">${plan.daily_totals.kcal} / ${plan.targets.kcal}</div>
      <div class="kpi-note">Δ ${ds.variance.kcal >= 0 ? "+" : ""}${ds.variance.kcal} kcal (${ds.variance_pct.kcal}%)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Protein / Carbs / Fat</div>
      <div class="kpi-value">${plan.daily_totals.protein_g}g P</div>
      <div class="kpi-note">${plan.daily_totals.carbs_g}g C · ${plan.daily_totals.fat_g}g F · ${plan.daily_totals.fiber_g}g Fib</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">MXN / 100g Protein</div>
      <div class="kpi-value">$${ds.cost_per_100g_protein_mxn}</div>
      <div class="kpi-note">Plateau ${targets.protein_evidence_plateau_g} g (1.5 g/kg)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Est. Cost (${esc(plan.tier)})</div>
      <div class="kpi-value">MXN $${plan.daily_totals.cost_mxn}/d</div>
      <div class="kpi-note">MXN $${plan.weekly_cost_mxn} / 7 days</div>
    </div>
  `;

  document.getElementById("nutrition-guidance").innerHTML = `
    <strong>Evidence-based guidance:</strong> ${esc(targets.adjustment_reason)}
    <span class="muted"> · 4 feedings target ${targets.protein_per_meal_range_g[0]}–${targets.protein_per_meal_range_g[1]} g P · Water ${targets.water_range_l[0]}–${targets.water_range_l[1]} L/day.</span>
  `;

  // Eaten vs planned
  document.getElementById("eaten-summary-meta").textContent = `${mealLogSum.meals_logged} meal(s) logged today`;
  document.getElementById("eaten-vs-planned").innerHTML = `
    <div class="macro-bars">
      ${progressBar("Calories", mealLogSum.eaten.kcal, mealLogSum.targets.kcal, "")}
      ${progressBar("Protein", mealLogSum.eaten.protein_g, mealLogSum.targets.protein_g)}
      ${progressBar("Carbs", mealLogSum.eaten.carbs_g, mealLogSum.targets.carbs_g)}
      ${progressBar("Fiber", mealLogSum.eaten.fiber_g, mealLogSum.targets.fiber_min_g)}
    </div>
    ${mealLogSum.logs.length ? `<ul class="clean-list">${mealLogSum.logs.map((l) => `
      <li>
        <span><strong>${esc(l.slot.toUpperCase())}</strong> · ${esc(l.meal_name)}</span>
        <span>${l.total_kcal} kcal · ${l.total_protein_g} g P · $${l.total_cost_mxn}
          <button class="chip-btn danger del-meal-log" data-id="${l.id}">Remove</button>
        </span>
      </li>`).join("")}</ul>` : `<p class="hint" style="margin:0">Click "Log this meal" on any meal card below to track actual intake.</p>`}
  `;
  document.querySelectorAll(".del-meal-log").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/nutrition/logs/${btn.dataset.id}`, { method: "DELETE" });
      toast("Meal log removed");
      loadNutrition();
    });
  });

  // Per-meal specification cards
  document.getElementById("meals-grid").innerHTML = plan.meals
    .map((m) => `
      <article class="card">
        <div class="card-head">
          <div>
            <h3>${esc(m.slot.toUpperCase())} — ${esc(m.name)}</h3>
            <div class="muted" style="font-size:0.78rem">${esc(m.prep_note)}</div>
          </div>
          <div style="display:flex;gap:6px;align-items:center">
            <span class="badge ${m.macro_score >= 85 ? "cheap" : "warning"}">Score ${m.macro_score}</span>
            <span class="badge ${esc(plan.tier)}">MXN $${m.totals.cost_mxn}</span>
          </div>
        </div>
        <div class="macro-bars">
          ${progressBar("kcal", m.totals.kcal, m.slot_target.kcal, "")}
          ${progressBar("Prot", m.totals.protein_g, m.slot_target.protein_g)}
          ${progressBar("Carb", m.totals.carbs_g, m.slot_target.carbs_g)}
          ${progressBar("Fat", m.totals.fat_g, m.slot_target.fat_g)}
        </div>
        <div class="pill-row">
          <span class="badge muted">${m.share_of_daily_pct.kcal}% daily kcal</span>
          <span class="badge ${m.protein_feeding_check.status === "optimal" ? "cheap" : "warning"}">P feeding: ${esc(m.protein_feeding_check.status)}</span>
          <span class="badge muted">Fiber: ${m.totals.fiber_g} g</span>
        </div>
        <ul class="clean-list">
          ${m.items.map((it) => `
            <li>
              <div style="min-width:0">
                <div><strong>${esc(it.name)}</strong> <span class="badge ${esc(it.price_tier)}">${esc(it.price_tier)}</span> ${it.locked ? `<span class="badge info">locked</span>` : ""}</div>
                <div class="ing-row-meta">
                  <span>${it.grams} g (${esc(it.measurement_basis)}${it.yield_factor !== 1 ? ` · buy ${it.purchase_equiv_g} g` : ""})</span>
                  <span>${it.kcal} kcal · ${it.protein_g}P/${it.carbs_g}C/${it.fat_g}F/${it.fiber_g}Fib</span>
                  ${it.cost_per_30g_protein_mxn != null ? `<span>$${it.cost_per_30g_protein_mxn}/30g P</span>` : ""}
                </div>
              </div>
              <div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px;white-space:nowrap">
                <strong>$${it.cost_mxn}</strong>
                <div style="display:flex;gap:4px">
                  <button class="chip-btn lock-ing-btn ${it.locked ? "active" : ""}" data-slot="${esc(m.slot)}" data-id="${it.ingredient_id}">${it.locked ? "Unlock" : "Lock"}</button>
                  <button class="chip-btn danger excl-ing-btn" data-id="${it.ingredient_id}">Skip</button>
                </div>
              </div>
            </li>
          `).join("")}
        </ul>
        <div class="btn-row">
          <button class="btn secondary xs log-meal-btn" data-slot="${esc(m.slot)}">Log this meal</button>
        </div>
      </article>
    `).join("");

  document.querySelectorAll(".lock-ing-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const slot = btn.dataset.slot;
      const id = Number(btn.dataset.id);
      const exists = state.lockedIngredients.findIndex((x) => x.slot === slot && x.ingredient_id === id);
      if (exists >= 0) state.lockedIngredients.splice(exists, 1);
      else state.lockedIngredients.push({ slot, ingredient_id: id });
      loadNutrition();
    });
  });

  document.querySelectorAll(".excl-ing-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = Number(btn.dataset.id);
      if (!state.excludedIds.includes(id)) state.excludedIds.push(id);
      loadNutrition();
    });
  });

  document.querySelectorAll(".log-meal-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const meal = state.lastPlan?.meals.find((m) => m.slot === btn.dataset.slot);
      if (!meal) return;
      await api("/nutrition/logs", {
        method: "POST",
        body: JSON.stringify({
          log_date: localDateISO(),
          slot: meal.slot,
          meal_name: meal.name,
          items: meal.items.map((it) => ({
            ingredient_id: it.ingredient_id,
            name: it.name,
            grams: it.grams,
            kcal: it.kcal,
            protein_g: it.protein_g,
            carbs_g: it.carbs_g,
            fat_g: it.fat_g,
            fiber_g: it.fiber_g,
            cost_mxn: it.cost_mxn,
          })),
        }),
      });
      toast(`Logged ${meal.slot}: ${meal.name}`);
      loadNutrition();
    });
  });

  // 7-day grocery table with real purchase kg/L
  document.getElementById("grocery-tier-label").textContent = plan.tier;
  document.getElementById("grocery-weekly-total").textContent = `MXN $${plan.weekly_cost_mxn} / week`;
  document.querySelector("#grocery-table tbody").innerHTML = plan.weekly_groceries
    .map((g) => `
      <tr>
        <td><strong>${esc(g.name)}</strong><div class="muted" style="font-size:0.76rem">${esc(g.name_es)}</div></td>
        <td><span class="badge ${esc(g.price_tier)}">${esc(g.price_tier)}</span></td>
        <td><span class="badge muted">${esc(g.measurement_basis)} · ×${g.yield_factor}</span></td>
        <td class="num">${g.weekly_kg} kg</td>
        <td class="num"><strong>${g.weekly_purchase_kg} ${esc(g.unit)}</strong></td>
        <td class="num">$${g.unit_price_mxn ?? "—"}</td>
        <td class="num"><strong>$${g.weekly_cost_mxn}</strong></td>
      </tr>
    `).join("");

  // Price anomalies
  const totalFlags = anomalies.stale_count + anomalies.swing_count;
  document.getElementById("anomalies-badge").textContent = `${totalFlags} flag(s)`;
  document.getElementById("anomalies-panel").innerHTML = `
    <p class="hint">Thresholds: stale &gt;${anomalies.stale_threshold_days}d · swing ≥${anomalies.anomaly_threshold_pct}%</p>
    <ul class="clean-list">
      <li><span>Stale prices</span><strong>${anomalies.stale_count}</strong></li>
      <li><span>Price swing anomalies</span><strong>${anomalies.swing_count}</strong></li>
      ${anomalies.swing_items.slice(0, 4).map((s) => `<li><span>${esc(s.name)}</span><span class="badge warning">${s.price_delta_pct > 0 ? "+" : ""}${s.price_delta_pct}%</span></li>`).join("")}
    </ul>
  `;

  // Ingredient catalog
  document.querySelector("#ingredients-table tbody").innerHTML = ings
    .map((ing) => {
      const lp = ing.latest_price;
      const delta = ing.price_delta_pct != null ? ` (${ing.price_delta_pct > 0 ? "+" : ""}${ing.price_delta_pct}%)` : "";
      return `
        <tr>
          <td><strong>${esc(ing.name)}</strong><div class="muted" style="font-size:0.76rem">${esc(ing.name_es)} · ${esc(ing.measurement_basis)} (×${ing.yield_factor})</div></td>
          <td><span class="badge ${esc(ing.price_tier)}">${esc(ing.price_tier)}</span></td>
          <td>${esc(ing.category)}</td>
          <td class="num">${ing.protein_per_100g} g</td>
          <td class="num"><strong>$${ing.price_per_unit_mxn ?? "—"}</strong>/${esc(ing.unit)}<div class="muted" style="font-size:0.74rem">${esc(delta)}</div></td>
          <td class="num">${ing.cost_per_30g_protein_mxn != null ? `$${ing.cost_per_30g_protein_mxn}` : "—"}</td>
          <td>
            <span class="badge ${ing.price_is_stale ? "warning" : "cheap"}">${lp ? esc(lp.observed_date) : "none"}</span>
            <div class="muted" style="font-size:0.74rem">${lp ? esc(lp.source_name) : ""}</div>
          </td>
          <td>
            <form class="inline-price-form" data-ing-id="${ing.id}">
              <input type="number" step="0.5" min="1" name="price_mxn" placeholder="${ing.price_per_unit_mxn ?? 50}" required>
              <button type="submit" class="btn secondary xs">Update</button>
            </form>
          </td>
        </tr>
      `;
    }).join("");

  document.querySelectorAll(".inline-price-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api("/market-prices", {
          method: "POST",
          body: JSON.stringify({
            ingredient_id: Number(form.dataset.ingId),
            price_mxn: Number(form.price_mxn.value),
            source_name: "user_daily_entry",
            observed_date: localDateISO(),
            is_live_snapshot: true,
          }),
        });
        toast("Market price updated");
        loadNutrition();
      } catch (err) { toast(err.message, true); }
    });
  });
}

/* --------------------------------------------------------------------------
 * RESEARCH AUDIT
 * ------------------------------------------------------------------------ */
async function loadResearch() {
  const topic = document.getElementById("res-topic-filter").value;
  const status = document.getElementById("res-status-filter").value;
  const params = new URLSearchParams();
  if (topic) params.set("topic", topic);
  if (status) params.set("status", status);

  const data = await api(`/research${params.toString() ? "?" + params.toString() : ""}`);
  const totals = { verified: 0, corrected: 0, "verified-with-note": 0, "unverified-pmid": 0 };
  data.summary.forEach((row) => { totals[row.audit_status] = (totals[row.audit_status] || 0) + row.cnt; });

  document.getElementById("research-kpis").innerHTML = `
    <div class="kpi"><div class="kpi-label">Verified</div><div class="kpi-value">${totals.verified}</div><div class="kpi-note">Confirmed on PubMed/AHA</div></div>
    <div class="kpi"><div class="kpi-label">Corrected</div><div class="kpi-value">${totals.corrected}</div><div class="kpi-note">Search lead → PMID:26039963</div></div>
    <div class="kpi"><div class="kpi-label">Verified w/ Note</div><div class="kpi-value">${totals["verified-with-note"]}</div><div class="kpi-note">Indirect cohort applicability</div></div>
    <div class="kpi"><div class="kpi-label">Flagged Unverified</div><div class="kpi-value">${totals["unverified-pmid"]}</div><div class="kpi-note">PMID 40812042 not found</div></div>
  `;

  document.querySelector("#research-table tbody").innerHTML = data.records
    .map((r) => `
      <tr>
        <td>${esc(r.topic)}</td>
        <td class="num">${r.record_num}</td>
        <td>
          <a href="${esc(r.url)}" target="_blank" rel="noopener"><strong>${esc(r.title)}</strong> ↗</a>
          <div class="muted" style="font-size:0.78rem">${esc(r.authors_year)}${r.pmid ? ` · PMID:${esc(r.pmid)}` : ""}</div>
        </td>
        <td><span class="badge muted">${esc(r.evidence_level)}</span></td>
        <td><span class="badge ${esc(r.audit_status)}">${esc(r.audit_status)}</span></td>
        <td>
          <div>${esc(r.audit_notes)}</div>
          ${r.planner_rule_link ? `<div class="muted" style="font-size:0.76rem;margin-top:3px">Rule: <code>${esc(r.planner_rule_link)}</code></div>` : ""}
        </td>
      </tr>
    `).join("");
}

/* --------------------------------------------------------------------------
 * PROFILE, GOVERNANCE & ADAPTIVE FEEDBACK
 * ------------------------------------------------------------------------ */
async function loadProfile() {
  const [{ profile, clearance }, backups, retention, suggestions] = await Promise.all([
    api("/profile"),
    api("/governance/backups"),
    api("/governance/retention"),
    api("/feedback/suggestions"),
  ]);

  const cf = document.getElementById("clearance-form");
  cf.cardio_cleared.checked = Boolean(clearance.cardio_cleared);
  cf.cervical_cleared.checked = Boolean(clearance.cervical_cleared);
  cf.last_clinical_review.value = clearance.last_clinical_review || "";
  cf.notes.value = clearance.notes || "";

  const pf = document.getElementById("profile-form");
  pf.age.value = profile.age;
  pf.height_cm.value = profile.height_cm;
  pf.weight_kg.value = profile.weight_kg;
  pf.location.value = profile.location;
  pf.baseline_kcal.value = profile.baseline_kcal;
  pf.protein_g_per_kg.value = profile.protein_g_per_kg;
  pf.fiber_min_g.value = profile.fiber_min_g;
  pf.fiber_max_g.value = profile.fiber_max_g;
  pf.creatine_enabled.checked = Boolean(profile.creatine_enabled);

  const rf = document.getElementById("retention-form");
  rf.raw_checkin_retention_days.value = retention.policy.raw_checkin_retention_days;
  rf.raw_price_retention_days.value = retention.policy.raw_price_retention_days;
  rf.auto_backup_keep_count.value = retention.policy.auto_backup_keep_count;

  document.getElementById("backups-list").innerHTML = backups.length
    ? `<ul class="clean-list">${backups.map((b) => `
        <li>
          <span><strong>${esc(b.filename)}</strong><div class="muted" style="font-size:0.74rem">${(b.size_bytes / 1024).toFixed(1)} KB · ${esc(b.sha256.slice(0, 12))}…</div></span>
          <span style="display:flex;gap:6px;align-items:center">
            <span class="badge ${b.checksum_valid ? "cheap" : "critical"}">${b.checksum_valid ? "SHA ok" : "mismatch"}</span>
            <button class="chip-btn restore-bkp-btn" data-id="${b.id}">Restore</button>
          </span>
        </li>`).join("")}</ul>`
    : `<p class="hint">No backups created yet.</p>`;

  document.querySelectorAll(".restore-bkp-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!confirm("Restore this backup? A safety snapshot of your current DB will be taken first.")) return;
      try {
        await api(`/governance/backups/${btn.dataset.id}/restore`, { method: "POST" });
        toast("Database restored safely");
        loadProfile();
      } catch (err) { toast(err.message, true); }
    });
  });

  document.getElementById("feedback-list").innerHTML = suggestions.length
    ? `<ul class="clean-list">${suggestions.map((s) => `
        <li>
          <div>
            <strong>${esc(s.title)}</strong> <span class="badge ${esc(s.severity)}">${esc(s.status)}</span>
            <div class="muted" style="font-size:0.78rem">${esc(s.rationale)} (${esc(s.evidence_pmid)})</div>
          </div>
          ${s.status === "pending" ? `<div style="display:flex;gap:4px">
            <button class="chip-btn active resolve-sugg-btn" data-id="${s.id}" data-status="accepted">Accept</button>
            <button class="chip-btn danger resolve-sugg-btn" data-id="${s.id}" data-status="dismissed">Dismiss</button>
          </div>` : ""}
        </li>`).join("")}</ul>`
    : `<p class="hint">No suggestions yet. Click "Evaluate last 7 days" after logging check-ins.</p>`;

  document.querySelectorAll(".resolve-sugg-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/feedback/suggestions/${btn.dataset.id}/resolve`, {
        method: "POST",
        body: JSON.stringify({ status: btn.dataset.status }),
      });
      toast(`Suggestion ${btn.dataset.status}`);
      loadProfile();
    });
  });
}

/* --------------------------------------------------------------------------
 * Event wiring
 * ------------------------------------------------------------------------ */
function init() {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });
  document.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.jump));
  });
  document.getElementById("menu-toggle").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });

  // Check-in & weight forms
  document.getElementById("checkin-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api("/checkins", {
        method: "POST",
        body: JSON.stringify({
          log_date: f.log_date.value,
          sleep_hours: f.sleep_hours.value ? Number(f.sleep_hours.value) : null,
          fatigue: f.fatigue.value ? Number(f.fatigue.value) : null,
          stress: f.stress.value ? Number(f.stress.value) : null,
          symptoms_chest: f.symptoms_chest.checked,
          symptoms_neck: f.symptoms_neck.checked,
        }),
      });
      toast("Daily check-in saved");
      loadToday();
    } catch (err) { toast(err.message, true); }
  });

  document.getElementById("weight-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api("/weights", {
        method: "POST",
        body: JSON.stringify({
          log_date: f.log_date.value,
          weight_kg: Number(f.weight_kg.value),
          waist_cm: f.waist_cm.value ? Number(f.waist_cm.value) : null,
          notes: f.notes.value,
        }),
      });
      toast("Morning weight logged");
      f.reset();
      loadToday();
    } catch (err) { toast(err.message, true); }
  });

  // Schedule
  document.getElementById("week-start-input").addEventListener("change", (e) => {
    if (e.target.value) { state.weekStart = e.target.value; loadSchedule(); }
  });
  document.getElementById("save-week-btn").addEventListener("click", async () => {
    const ws = document.getElementById("week-start-input").value;
    const days = Array.from(document.querySelectorAll(".day-type-select")).map((s) => s.value);
    try {
      await api("/schedules/week", { method: "PUT", body: JSON.stringify({ week_start: ws, days }) });
      toast("Weekly plan saved to SQLite");
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("export-ics-btn").addEventListener("click", () => {
    const ws = document.getElementById("week-start-input").value || state.weekStart;
    const days = Array.from(document.querySelectorAll(".day-type-select")).map((s) => s.value).join(",");
    window.location.href = `${API}/schedules/export.ics?week_start=${encodeURIComponent(ws)}&days=${encodeURIComponent(days)}`;
    toast("Downloading .ics calendar…");
  });

  // Training
  document.getElementById("training-log-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      const res = await api("/training/logs", {
        method: "POST",
        body: JSON.stringify({
          log_date: f.log_date.value,
          session_code: f.session_code.value,
          status: f.status.value,
          rpe: f.rpe.value ? Number(f.rpe.value) : null,
          chest_symptom: f.chest_symptom.checked,
          neck_symptom: f.neck_symptom.checked,
          notes: f.notes.value,
        }),
      });
      toast(`Logged! Next up: Session ${res.next_session}`);
      f.notes.value = "";
      loadTraining();
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("filter-neck-safe").addEventListener("change", renderExercises);

  // Nutrition & Optimizer
  document.querySelectorAll("#tier-switcher .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.tier = btn.dataset.tier;
      document.querySelectorAll("#tier-switcher .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      loadNutrition();
    });
  });
  document.getElementById("optimizer-form").addEventListener("submit", (e) => {
    e.preventDefault();
    state.optimizeFor = document.getElementById("opt-mode").value;
    loadNutrition();
    toast("Macro plan re-optimized");
  });
  document.getElementById("save-snapshot-btn").addEventListener("click", async () => {
    try {
      const res = await api("/nutrition/plans/save", {
        method: "POST",
        body: JSON.stringify({ plan_date: localDateISO(), optimize_request: collectOptimizeRequest() }),
      });
      toast(`Saved plan snapshot #${res.snapshot_id}`);
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("reset-locks-btn").addEventListener("click", () => {
    state.lockedIngredients = [];
    state.excludedIds = [];
    toast("Cleared ingredient locks & skips");
    loadNutrition();
  });
  document.getElementById("csv-import-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const csvText = document.getElementById("csv-import-text").value.trim();
    if (!csvText) return toast("Paste CSV rows first", true);
    try {
      const res = await api("/market/import-csv", {
        method: "POST",
        rawBody: true,
        headers: { "Content-Type": "text/plain" },
        body: csvText,
      });
      toast(`CSV imported: ${res.inserted} inserted, ${res.skipped} skipped`);
      loadNutrition();
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("ing-tier-filter").addEventListener("change", loadNutrition);
  document.getElementById("ing-cat-filter").addEventListener("change", loadNutrition);
  document.getElementById("add-ingredient-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api("/ingredients", {
        method: "POST",
        body: JSON.stringify({
          name: f.name.value,
          name_es: f.name_es.value,
          category: f.category.value,
          price_tier: f.price_tier.value,
          kcal_per_100g: Number(f.kcal_per_100g.value),
          protein_per_100g: Number(f.protein_per_100g.value),
          carbs_per_100g: Number(f.carbs_per_100g.value),
          fat_per_100g: Number(f.fat_per_100g.value),
          fiber_per_100g: Number(f.fiber_per_100g.value || 0),
          price_mxn: Number(f.price_mxn.value),
          source_name: f.source_name.value || "user_entry",
        }),
      });
      toast("Ingredient added to temporal DB");
      f.reset();
      loadNutrition();
    } catch (err) { toast(err.message, true); }
  });

  // Research filters
  document.getElementById("res-topic-filter").addEventListener("change", loadResearch);
  document.getElementById("res-status-filter").addEventListener("change", loadResearch);

  // Profile, Governance & Feedback
  document.getElementById("clearance-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api("/clearance", {
        method: "PUT",
        body: JSON.stringify({
          cardio_cleared: f.cardio_cleared.checked,
          cervical_cleared: f.cervical_cleared.checked,
          last_clinical_review: f.last_clinical_review.value || null,
          notes: f.notes.value,
        }),
      });
      toast("Clearance flags updated");
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api("/profile", {
        method: "PUT",
        body: JSON.stringify({
          age: Number(f.age.value),
          height_cm: Number(f.height_cm.value),
          weight_kg: Number(f.weight_kg.value),
          location: f.location.value,
          baseline_kcal: Number(f.baseline_kcal.value),
          protein_g_per_kg: Number(f.protein_g_per_kg.value),
          fiber_min_g: Number(f.fiber_min_g.value),
          fiber_max_g: Number(f.fiber_max_g.value),
          creatine_enabled: f.creatine_enabled.checked,
        }),
      });
      toast("Profile saved");
    } catch (err) { toast(err.message, true); }
  });

  document.getElementById("export-json-btn").addEventListener("click", () => {
    window.location.href = `${API}/governance/export?format=json&scope=all`;
  });
  document.getElementById("export-csv-btn").addEventListener("click", () => {
    window.location.href = `${API}/governance/export?format=csv&scope=all`;
  });
  document.getElementById("create-backup-btn").addEventListener("click", async () => {
    try {
      const b = await api("/governance/backups", { method: "POST", body: JSON.stringify({ notes: "Manual UI backup" }) });
      toast(`Backup created: ${b.filename}`);
      loadProfile();
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("retention-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api("/governance/retention", {
        method: "PUT",
        body: JSON.stringify({
          raw_checkin_retention_days: Number(f.raw_checkin_retention_days.value),
          raw_price_retention_days: Number(f.raw_price_retention_days.value),
          auto_backup_keep_count: Number(f.auto_backup_keep_count.value),
        }),
      });
      toast("Retention policy saved");
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("purge-dryrun-btn").addEventListener("click", async () => {
    try {
      const res = await api("/governance/retention/purge?dry_run=true", { method: "POST" });
      document.getElementById("purge-preview").textContent =
        `Dry-run: ${res.checkins_affected} expired check-in(s) → ${res.weekly_aggregates_prepared} weekly aggregate(s); ${res.prices_affected} old price row(s).`;
    } catch (err) { toast(err.message, true); }
  });
  document.getElementById("evaluate-feedback-btn").addEventListener("click", async () => {
    try {
      const res = await api("/feedback/evaluate", { method: "POST" });
      toast(`Evaluated: ${res.new_suggestions_created} new suggestion(s)`);
      loadProfile();
    } catch (err) { toast(err.message, true); }
  });

  // Health check + Onboarding boot + disconnect/reconnect sync
  wireOnboardingEvents();
  window.addEventListener("online", () => syncOnboardingWithServer(true));
  window.addEventListener("offline", () => updateSyncBadge("err", "Offline — saved locally"));

  bootApp();
}

/* --------------------------------------------------------------------------
 * PERSISTENT ONBOARDING & DISCONNECT/RECONNECT SYNC
 * ------------------------------------------------------------------------ */
let draftTimer = null;

function setOnbPill(text, cls = "info") {
  const el = document.getElementById("onb-sync-status");
  if (!el) return;
  el.textContent = text;
  el.className = `badge ${cls}`;
}

function collectOnboardingAnswers() {
  const val = (id) => document.getElementById(id)?.value ?? "";
  const numOrUndef = (id) => (val(id) !== "" ? Number(val(id)) : undefined);
  const excl = Array.from(document.querySelectorAll("#onb-exclusion-chips .toggle-chip.active")).map((b) => b.dataset.excl);
  const officeDays = Array.from(document.querySelectorAll("#onb-office-chips .toggle-chip.active")).map((b) => Number(b.dataset.day));

  return {
    name: val("onb-name").trim() || undefined,
    goal: val("onb-goal") || "recomposition",
    age: numOrUndef("onb-age"),
    sex: val("onb-sex") || "male",
    height_cm: numOrUndef("onb-height"),
    weight_kg: numOrUndef("onb-weight"),
    location: val("onb-location").trim() || undefined,
    activity_level: val("onb-activity") || "moderate",
    protein_g_per_kg: numOrUndef("onb-protein-kg") || 1.8,
    meals_per_day: numOrUndef("onb-meals") || 4,
    default_tier: val("onb-tier") || "cheap",
    default_optimize_for: val("onb-opt-mode") || "balanced",
    dietary_exclusions: excl,
    wake_time: val("onb-wake") || "05:00",
    bedtime: val("onb-bed") || "21:00",
    commute_one_way_min: numOrUndef("onb-commute") ?? 0,
    training_days_per_week: numOrUndef("onb-train-days") || 4,
    preferred_training_window: val("onb-train-window") || "morning",
    equipment_access: val("onb-equipment") || "full_gym",
    office_weekdays: officeDays,
    has_chest_symptoms: Boolean(document.getElementById("onb-chest-sym")?.checked),
    has_neck_pain: Boolean(document.getElementById("onb-neck-pain")?.checked),
    cardio_cleared: Boolean(document.getElementById("onb-cardio-cleared")?.checked),
    cervical_cleared: Boolean(document.getElementById("onb-cervical-cleared")?.checked),
    clinical_notes: val("onb-clinical-notes").trim(),
  };
}

function hydrateOnboardingForm(answers = {}) {
  const setVal = (id, v) => {
    const el = document.getElementById(id);
    if (el && v !== undefined && v !== null) el.value = v;
  };
  setVal("onb-name", answers.name ?? "");
  setVal("onb-goal", answers.goal ?? "recomposition");
  setVal("onb-age", answers.age ?? "");
  setVal("onb-sex", answers.sex ?? "male");
  setVal("onb-height", answers.height_cm ?? "");
  setVal("onb-weight", answers.weight_kg ?? "");
  setVal("onb-location", answers.location ?? "");
  setVal("onb-activity", answers.activity_level ?? "moderate");
  setVal("onb-protein-kg", answers.protein_g_per_kg ?? 1.8);
  setVal("onb-meals", answers.meals_per_day ?? 4);
  setVal("onb-tier", answers.default_tier ?? "cheap");
  setVal("onb-opt-mode", answers.default_optimize_for ?? "balanced");
  setVal("onb-wake", answers.wake_time ?? "05:00");
  setVal("onb-bed", answers.bedtime ?? "21:00");
  setVal("onb-commute", answers.commute_one_way_min ?? "");
  setVal("onb-train-days", answers.training_days_per_week ?? 4);
  setVal("onb-train-window", answers.preferred_training_window ?? "morning");
  setVal("onb-equipment", answers.equipment_access ?? "full_gym");
  setVal("onb-clinical-notes", answers.clinical_notes ?? "");

  const setChk = (id, v) => { const el = document.getElementById(id); if (el) el.checked = Boolean(v); };
  setChk("onb-chest-sym", answers.has_chest_symptoms);
  setChk("onb-neck-pain", answers.has_neck_pain);
  setChk("onb-cardio-cleared", answers.cardio_cleared);
  setChk("onb-cervical-cleared", answers.cervical_cleared);

  const exclSet = new Set(answers.dietary_exclusions || []);
  document.querySelectorAll("#onb-exclusion-chips .toggle-chip").forEach((b) => {
    b.classList.toggle("active", exclSet.has(b.dataset.excl));
  });
  const daySet = new Set((answers.office_weekdays || []).map(Number));
  document.querySelectorAll("#onb-office-chips .toggle-chip").forEach((b) => {
    b.classList.toggle("active", daySet.has(Number(b.dataset.day)));
  });
}

function showOnboardingStep(step) {
  const clamped = Math.max(1, Math.min(4, step));
  state.onboarding.current_step = clamped;
  document.querySelectorAll(".onb-pane").forEach((p) => p.classList.toggle("active", Number(p.dataset.pane) === clamped));
  document.querySelectorAll(".onb-step-pill").forEach((p) => {
    const s = Number(p.dataset.step);
    p.classList.toggle("active", s === clamped);
    p.classList.toggle("done", s < clamped);
  });
  document.getElementById("onb-back-btn").style.visibility = clamped === 1 ? "hidden" : "visible";
  document.getElementById("onb-next-btn").style.display = clamped < 4 ? "inline-flex" : "none";
  document.getElementById("onb-finish-btn").style.display = clamped === 4 ? "inline-flex" : "none";
  if (clamped === 4) refreshOnboardingPreview();
}

function openOnboarding(step = 1) {
  document.getElementById("onboarding-overlay").classList.add("open");
  hydrateOnboardingForm(state.onboarding.answers || {});
  showOnboardingStep(step);
}

function closeOnboarding() {
  document.getElementById("onboarding-overlay").classList.remove("open");
}

function persistDraftLocalAndServer() {
  const ts = new Date().toISOString();
  state.onboarding.answers = collectOnboardingAnswers();
  state.onboarding.updated_at = ts;
  if (state.onboarding.status === "not_started") state.onboarding.status = "in_progress";
  saveLocalOnboarding(state.onboarding);
  setSyncPending(true);
  setOnbPill("Saving…", "info");

  clearTimeout(draftTimer);
  draftTimer = setTimeout(async () => {
    try {
      const res = await api("/onboarding/draft", {
        method: "PUT",
        body: JSON.stringify({
          current_step: state.onboarding.current_step,
          answers: state.onboarding.answers,
          client_updated_at: ts,
        }),
      });
      state.onboarding = { ...state.onboarding, ...res.onboarding };
      saveLocalOnboarding(state.onboarding);
      setSyncPending(false);
      setOnbPill("Saved & synced", "cheap");
      updateSyncBadge("ok", "Synced · SQLite");
    } catch {
      setOnbPill("Offline — saved locally", "warning");
      updateSyncBadge("err", "Offline — draft queued");
    }
  }, 350);
}

async function refreshOnboardingPreview() {
  const box = document.getElementById("onb-preview-box");
  const answers = collectOnboardingAnswers();
  try {
    const p = await api("/onboarding/preview", { method: "POST", body: JSON.stringify({ answers }) });
    box.innerHTML = `
      <strong>Your personalized macros &amp; routine preview</strong>
      <div class="kpi-grid" style="margin-top:10px">
        <div class="kpi"><div class="kpi-label">Target kcal</div><div class="kpi-value">${p.macros.target_kcal}</div><div class="kpi-note">TDEE ${p.macros.tdee_kcal} · Δ ${p.macros.goal_delta_kcal}</div></div>
        <div class="kpi"><div class="kpi-label">Protein</div><div class="kpi-value">${p.macros.protein_g} g</div><div class="kpi-note">${p.macros.protein_g_per_kg} g/kg · plateau ${p.macros.protein_plateau_g} g</div></div>
        <div class="kpi"><div class="kpi-label">Carbs / Fat</div><div class="kpi-value">${p.macros.carbs_g}C / ${p.macros.fat_g}F</div><div class="kpi-note">Fiber ${p.macros.fiber_range_g[0]}–${p.macros.fiber_range_g[1]} g</div></div>
        <div class="kpi"><div class="kpi-label">Sleep Window</div><div class="kpi-value">${p.routine.sleep_hours} h</div><div class="kpi-note">${p.routine.wake_time} wake · ${p.routine.bedtime} bed</div></div>
      </div>
      ${p.routine.notes.map((n) => `<p class="hint" style="margin:4px 0">• ${esc(n)}</p>`).join("")}
      ${p.safety.warnings.map((w) => `<div class="banner critical" style="margin-top:6px"><div>${esc(w)}</div></div>`).join("")}
    `;
  } catch {
    box.innerHTML = `<strong>Offline preview unavailable</strong><p class="hint" style="margin:4px 0 0">Your answers are saved locally and will calculate automatically once reconnected.</p>`;
  }
}

async function syncOnboardingWithServer(isReconnect = false) {
  const localDraft = loadLocalOnboarding();
  try {
    const serverData = await api("/onboarding/status");
    const serverOnb = serverData.onboarding;

    if (localDraft && isSyncPending()) {
      const synced = await api("/onboarding/sync", {
        method: "POST",
        body: JSON.stringify({
          current_step: localDraft.current_step || 1,
          answers: localDraft.answers || {},
          status: localDraft.status || "in_progress",
          client_updated_at: localDraft.updated_at || new Date().toISOString(),
        }),
      });
      state.onboarding = synced.onboarding;
      setSyncPending(false);
      if (isReconnect) toast("Reconnected — offline edits synced");
    } else {
      state.onboarding = serverOnb;
    }

    if (serverData.nutrition_preferences) {
      state.tier = serverData.nutrition_preferences.default_tier || state.tier;
      state.optimizeFor = serverData.nutrition_preferences.default_optimize_for || state.optimizeFor;
      document.querySelectorAll("#tier-switcher .seg-btn").forEach((b) => {
        b.classList.toggle("active", b.dataset.tier === state.tier);
      });
    }

    saveLocalOnboarding(state.onboarding);
    cacheLastSummary({ onboarding: state.onboarding, prefs: serverData.nutrition_preferences, routine: serverData.routine_preferences });
    updateSyncBadge("ok", "Synced · SQLite");
    setOnbPill("Saved & synced", "cheap");
    return true;
  } catch {
    if (localDraft) state.onboarding = localDraft;
    updateSyncBadge("err", "Offline — saved locally");
    setOnbPill("Offline — saved locally", "warning");
    return false;
  }
}

async function bootApp() {
  const statusEl = document.getElementById("api-status");
  try {
    const h = await api("/health");
    statusEl.textContent = `API v${h.version} · SQLite`;
    statusEl.className = "api-pill ok";
  } catch {
    statusEl.textContent = "API offline";
    statusEl.className = "api-pill err";
  }

  await syncOnboardingWithServer(false);
  if (state.onboarding.status !== "completed") {
    openOnboarding(state.onboarding.current_step || 1);
  } else {
    closeOnboarding();
    loadToday();
  }
}

function wireOnboardingEvents() {
  const form = document.getElementById("onboarding-form");
  if (!form) return;

  form.querySelectorAll("input, select").forEach((el) => {
    el.addEventListener("change", () => persistDraftLocalAndServer());
  });

  document.querySelectorAll("#onb-exclusion-chips .toggle-chip, #onb-office-chips .toggle-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.classList.toggle("active");
      persistDraftLocalAndServer();
    });
  });

  document.getElementById("onb-next-btn").addEventListener("click", () => {
    persistDraftLocalAndServer();
    showOnboardingStep(state.onboarding.current_step + 1);
  });
  document.getElementById("onb-back-btn").addEventListener("click", () => {
    persistDraftLocalAndServer();
    showOnboardingStep(state.onboarding.current_step - 1);
  });
  document.getElementById("onb-skip-btn").addEventListener("click", () => {
    persistDraftLocalAndServer();
    closeOnboarding();
    toast("Progress saved — resume anytime from Profile & Safety");
    loadToday();
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const answers = collectOnboardingAnswers();
    if (!answers.name || !answers.age || !answers.height_cm || !answers.weight_kg) {
      showOnboardingStep(1);
      return toast("Please complete Name, Age, Height, and Weight in Step 1.", true);
    }
    try {
      const res = await api("/onboarding/complete", {
        method: "POST",
        body: JSON.stringify(answers),
      });
      state.onboarding = res.onboarding;
      state.tier = res.nutrition_preferences.default_tier || state.tier;
      state.optimizeFor = res.nutrition_preferences.default_optimize_for || state.optimizeFor;
      saveLocalOnboarding(state.onboarding);
      setSyncPending(false);
      cacheLastSummary({ onboarding: res.onboarding, derived: res.derived });
      closeOnboarding();
      toast("Personalized macros & routine saved!");
      switchView("today");
    } catch (err) {
      toast(err.message || "Could not complete while offline — saved locally", true);
    }
  });

  document.getElementById("rerun-onboarding-btn")?.addEventListener("click", async () => {
    try {
      const res = await api("/onboarding/reset", { method: "POST" });
      state.onboarding = res.onboarding;
      saveLocalOnboarding(state.onboarding);
    } catch { /* fallback to local open */ }
    openOnboarding(1);
  });

  const cached = loadCachedSummary();
  if (cached?.onboarding && !state.onboarding.answers) state.onboarding = cached.onboarding;
}

init();

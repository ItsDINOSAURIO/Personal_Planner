/* Client-side persistence & disconnect/reconnect sync queue for onboarding & planner cache. */

const KEYS = {
  onboarding: "planner_onboarding_v1",
  pending: "planner_onboarding_pending_v1",
  cachedSummary: "planner_cached_summary_v1",
};

export function loadLocalOnboarding() {
  try {
    const raw = localStorage.getItem(KEYS.onboarding);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveLocalOnboarding(stateObj) {
  try {
    localStorage.setItem(KEYS.onboarding, JSON.stringify(stateObj));
  } catch { /* storage unavailable */ }
}

export function setSyncPending(isPending) {
  try {
    if (isPending) localStorage.setItem(KEYS.pending, "1");
    else localStorage.removeItem(KEYS.pending);
  } catch { /* ignore */ }
}

export function isSyncPending() {
  try {
    return localStorage.getItem(KEYS.pending) === "1";
  } catch {
    return false;
  }
}

export function cacheLastSummary(summary) {
  try {
    localStorage.setItem(KEYS.cachedSummary, JSON.stringify(summary));
  } catch { /* ignore */ }
}

export function loadCachedSummary() {
  try {
    const raw = localStorage.getItem(KEYS.cachedSummary);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function updateSyncBadge(mode, text) {
  const el = document.getElementById("sync-pill");
  if (!el) return;
  el.textContent = text;
  el.className = `api-pill ${mode}`;
}

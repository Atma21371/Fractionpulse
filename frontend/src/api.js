export const API_BASE = (import.meta.env.VITE_API_BASE || "http://localhost:8000").replace(/\/$/, "");

const TOKEN_KEY = "fractionpulse.token";

export class ApiError extends Error {
  constructor(message, { status = 0, network = false, code = null, field = null } = {}) {
    super(message);
    this.status = status;
    this.network = network;
    this.code = code;
    this.field = field;
  }
}

// Browser storage can be unavailable (privacy modes); never let it crash the app.
export const store = {
  get(key) {
    try { return window.localStorage.getItem(key); } catch { return null; }
  },
  set(key, value) {
    try { window.localStorage.setItem(key, value); } catch { /* ignore */ }
  },
  remove(key) {
    try { window.localStorage.removeItem(key); } catch { /* ignore */ }
  },
};

let token = store.get(TOKEN_KEY);
let onUnauthorized = () => {};

export const auth = {
  hasToken: () => Boolean(token),
  setToken(value) {
    token = value;
    if (value) store.set(TOKEN_KEY, value);
    else store.remove(TOKEN_KEY);
  },
  /** Called when the server says the sign-in is no longer valid. */
  onUnauthorized(fn) {
    onUnauthorized = fn;
  },
};

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError("network", { network: true });
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    let err;
    if (d && typeof d === "object" && !Array.isArray(d)) {
      err = new ApiError(d.message || res.statusText, { status: res.status, code: d.code, field: d.field });
    } else if (Array.isArray(d)) {
      err = new ApiError(d[0]?.msg || "Invalid request", { status: res.status, code: "VALIDATION" });
    } else {
      err = new ApiError(typeof d === "string" ? d : res.statusText, { status: res.status });
    }
    if (res.status === 401 && token && !path.startsWith("/api/auth/login")) {
      auth.setToken(null);
      onUnauthorized();
    }
    throw err;
  }
  return data;
}

const post = (path, body) => request(path, { method: "POST", body: JSON.stringify(body ?? {}) });

export const api = {
  // Accounts
  register: (body) => post("/api/auth/register", body),
  login: (identifier, password) => post("/api/auth/login", { identifier, password }),
  logout: () => post("/api/auth/logout"),
  me: () => request("/api/auth/me"),
  forgotPassword: (identifier) => post("/api/auth/forgot-password", { identifier }),
  resetPassword: (identifier, code, new_password) => post("/api/auth/reset-password", { identifier, code, new_password }),

  // Diagnostics (always for the signed-in account)
  mySessions: () => request("/api/me/sessions"),
  createSession: (language) => post("/api/sessions", { language }),
  getSession: (id) => request(`/api/sessions/${encodeURIComponent(id)}`),
  answer: (id, question_id, option_id) => post(`/api/sessions/${encodeURIComponent(id)}/answer`, { question_id, option_id }),

  // Teacher accounts only
  analytics: () => request("/api/analytics/summary"),
};

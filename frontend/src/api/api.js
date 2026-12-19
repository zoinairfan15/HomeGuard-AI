// One place for the backend address. To use another address, create frontend/.env with
//   VITE_API_URL=http://<address>:8000
export const BASE_URL = (
  import.meta.env.VITE_API_URL ||
  "https://homeguard-ai-backend.onrender.com"
).replace(/\/$/, "");

const TOKEN_KEY = "token";

// The login token is kept in sessionStorage: the browser erases it when the tab or the browser
// is closed, so every new visit starts at the login page.
// The old version kept the token in localStorage FOREVER (even after it expired). Remove it once.
try { localStorage.removeItem(TOKEN_KEY); } catch { /* ignore */ }

export const getToken = () => sessionStorage.getItem(TOKEN_KEY);
export const setToken = (token) => sessionStorage.setItem(TOKEN_KEY, token);

function tokenPayload() {
  const token = getToken();
  if (!token) return null;
  try {
    return JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
  } catch {
    return null;
  }
}

// True only if there is a token AND it has not expired yet.
export function isLoggedIn() {
  const payload = tokenPayload();
  return !!payload && typeof payload.exp === "number" && payload.exp * 1000 > Date.now();
}

export function logout() {
  sessionStorage.removeItem(TOKEN_KEY);
  window.location.assign("/login");   // full reload: no old data stays on screen
}

// Every request goes through here.
//  - adds the login token
//  - a 401 (token expired / not valid) sends you back to the login page
//  - any other error becomes a readable Error, instead of being shown as if it were data
async function request(path, { method = "GET", json, form, auth = true, raw = false } = {}) {
  const headers = {};
  const token = getToken();
  if (auth && token) headers.Authorization = `Bearer ${token}`;

  let body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form) {
    body = form;   // FormData or URLSearchParams: the browser sets the content type
  }

  let res;
  try {
    res = await fetch(BASE_URL + path, { method, headers, body });
  } catch {
    throw new Error(`Cannot reach the backend at ${BASE_URL}. Is it running?`);
  }

  if (res.status === 401 && auth) {
    logout();
    throw new Error("Your session has expired. Please log in again.");
  }
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") message = data.detail;
      else if (Array.isArray(data.detail)) message = data.detail.map((d) => d.msg).join("; ");
    } catch { /* keep the default message */ }
    throw new Error(message);
  }
  return raw ? res : res.json();
}

// Images and videos are protected by the login, so they are fetched with the token
// and shown from a temporary browser URL.
export async function fetchBlob(path) {
  const res = await request(path, { raw: true });
  return res.blob();
}

// ── Auth ──
export const loginUser = (username, password) =>
  request("/auth/login", { method: "POST", form: new URLSearchParams({ username, password }), auth: false });

export const registerUser = (username, password, role = "admin") =>
  request("/auth/register", { method: "POST", json: { username, password, role } });

export const getMe = () => request("/auth/me");

// ── Members ──
export const getMembers = () => request("/members/");

export function registerMember(name, relation, photoFiles) {
  const fd = new FormData();
  fd.append("name", name);
  fd.append("relation", relation);
  // accepts one file or a list of files
  [].concat(photoFiles).forEach((f) => fd.append("photos", f));
  return request("/members/register", { method: "POST", form: fd });
}

export const deleteMember = (id) => request(`/members/${id}`, { method: "DELETE" });

// ── Alerts ──
export const getAlerts = () => request("/alerts/");
export const getUnreadCount = () => request("/alerts/unread-count");
export const markAllRead = () => request("/alerts/mark-all-read", { method: "PATCH" });
export const markRead = (id) => request(`/alerts/${id}/read`, { method: "PATCH" });

const BASE_URL = "http://localhost:8000";

function authHeaders() {
  const token = localStorage.getItem("token");
  return { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };
}

// ── Auth ──────────────────────────────────────────────────────────────────────
export async function loginUser(username, password) {
  const form = new URLSearchParams({ username, password });
  const res = await fetch(`${BASE_URL}/auth/login`, { method: "POST", body: form });
  if (!res.ok) throw new Error("Invalid credentials");
  return res.json();
}

export async function registerUser(username, password, role = "admin") {
  const res = await fetch(`${BASE_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password, role }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Registration failed");
  }
  return res.json();
}

export async function getMe() {
  const res = await fetch(`${BASE_URL}/auth/me`, { headers: authHeaders() });
  return res.json();
}

// ── Members ───────────────────────────────────────────────────────────────────
export async function getMembers() {
  const res = await fetch(`${BASE_URL}/members/`, { headers: authHeaders() });
  return res.json();
}

export async function registerMember(name, relation, photoFile) {
  const fd = new FormData();
  fd.append("name", name);
  fd.append("relation", relation);
  fd.append("photo", photoFile);
  const res = await fetch(`${BASE_URL}/members/register`, {
    method: "POST",
    headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
    body: fd,
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Registration failed");
  }
  return res.json();
}

export async function deleteMember(id) {
  const res = await fetch(`${BASE_URL}/members/${id}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  return res.json();
}

// ── Alerts ────────────────────────────────────────────────────────────────────
export async function getAlerts() {
  const res = await fetch(`${BASE_URL}/alerts/`, { headers: authHeaders() });
  return res.json();
}

export async function getUnreadCount() {
  const res = await fetch(`${BASE_URL}/alerts/unread-count`, { headers: authHeaders() });
  return res.json();
}

export async function markAllRead() {
  await fetch(`${BASE_URL}/alerts/mark-all-read`, {
    method: "PATCH",
    headers: authHeaders(),
  });
}

export function snapshotUrl(alertId) {
  return `${BASE_URL}/alerts/snapshot/${alertId}?token=${localStorage.getItem("token")}`;
}

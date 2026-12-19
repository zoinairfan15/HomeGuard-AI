import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { loginUser, setToken } from "../api/api";

export default function Login() {
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleLogin = async () => {
    setLoading(true); setError("");
    try {
      const data = await loginUser(form.username, form.password);
      setToken(data.access_token);
      navigate("/");
    } catch (e) {
      setError(e.message || "Invalid username or password.");
    } finally { setLoading(false); }
  };

  return (
    <div style={{ minHeight: "100vh", background: "#0f0f1a", display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ background: "#1a1a2e", padding: "40px", borderRadius: "12px", width: "360px", boxShadow: "0 8px 32px rgba(0,0,0,0.4)" }}>
        <h2 style={{ color: "#e94560", textAlign: "center", marginBottom: "8px" }}>🔒 HomeGuard AI</h2>
        <p style={{ color: "#a0aec0", textAlign: "center", marginBottom: "28px" }}>Admin Login</p>

        <input
          placeholder="Username"
          value={form.username}
          onChange={e => setForm({ ...form, username: e.target.value })}
          style={inputStyle}
        />
        <input
          type="password"
          placeholder="Password"
          value={form.password}
          onChange={e => setForm({ ...form, password: e.target.value })}
          onKeyDown={e => e.key === "Enter" && handleLogin()}
          style={inputStyle}
        />

        {error && <p style={{ color: "#e94560", fontSize: "14px", marginBottom: "12px" }}>{error}</p>}

        <button onClick={handleLogin} disabled={loading} style={btnStyle}>
          {loading ? "Logging in..." : "Login"}
        </button>
      </div>
    </div>
  );
}

const inputStyle = { width: "100%", padding: "12px", marginBottom: "16px", borderRadius: "8px", border: "1px solid #2d2d44", background: "#0f0f1a", color: "#fff", fontSize: "15px", boxSizing: "border-box" };
const btnStyle = { width: "100%", padding: "12px", background: "#e94560", color: "#fff", border: "none", borderRadius: "8px", fontSize: "16px", cursor: "pointer", fontWeight: "bold" };

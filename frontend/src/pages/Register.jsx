import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { registerUser } from "../api/api";

export default function Register() {
  const [form, setForm] = useState({ username: "", password: "", confirm: "" });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleRegister = async () => {
    setError("");
    setSuccess("");

    if (!form.username || !form.password || !form.confirm) {
      setError("All fields are required.");
      return;
    }
    if (form.password !== form.confirm) {
      setError("Passwords do not match.");
      return;
    }
    if (form.password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }

    setLoading(true);
    try {
      await registerUser(form.username, form.password, "admin");
      setSuccess("Account created! Redirecting to login...");
      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: "100vh", background: "#0f0f1a", display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ background: "#1a1a2e", padding: "40px", borderRadius: "12px", width: "360px", boxShadow: "0 8px 32px rgba(0,0,0,0.4)" }}>
        <h2 style={{ color: "#e94560", textAlign: "center", marginBottom: "8px" }}>HomeGuard AI</h2>
        <p style={{ color: "#a0aec0", textAlign: "center", marginBottom: "28px" }}>Create Admin Account</p>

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
          style={inputStyle}
        />
        <input
          type="password"
          placeholder="Confirm Password"
          value={form.confirm}
          onChange={e => setForm({ ...form, confirm: e.target.value })}
          onKeyDown={e => e.key === "Enter" && handleRegister()}
          style={inputStyle}
        />

        {error && <p style={{ color: "#e94560", fontSize: "14px", marginBottom: "12px" }}>{error}</p>}
        {success && <p style={{ color: "#68d391", fontSize: "14px", marginBottom: "12px" }}>{success}</p>}

        <button onClick={handleRegister} disabled={loading} style={btnStyle}>
          {loading ? "Creating account..." : "Register"}
        </button>

        <p style={{ color: "#a0aec0", textAlign: "center", marginTop: "20px", fontSize: "14px" }}>
          Already have an account? <Link to="/login" style={{ color: "#e94560" }}>Login</Link>
        </p>
      </div>
    </div>
  );
}

const inputStyle = { width: "100%", padding: "12px", marginBottom: "16px", borderRadius: "8px", border: "1px solid #2d2d44", background: "#0f0f1a", color: "#fff", fontSize: "15px", boxSizing: "border-box" };
const btnStyle = { width: "100%", padding: "12px", background: "#e94560", color: "#fff", border: "none", borderRadius: "8px", fontSize: "16px", cursor: "pointer", fontWeight: "bold" };
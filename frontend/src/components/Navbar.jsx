import { Link, useNavigate } from "react-router-dom";

export default function Navbar() {
  const navigate = useNavigate();
  const logout = () => { localStorage.removeItem("token"); navigate("/login"); };

  return (
    <nav style={{ background: "#1a1a2e", padding: "12px 24px", display: "flex", gap: "24px", alignItems: "center" }}>
      <span style={{ color: "#e94560", fontWeight: "bold", fontSize: "18px" }}>🔒 HomeGuard AI</span>
      <Link to="/" style={linkStyle}>Dashboard</Link>
      <Link to="/members" style={linkStyle}>Members</Link>
      <Link to="/register" style={linkStyle}>+ Register</Link>
      <Link to="/alerts" style={linkStyle}>Alerts</Link>
      <button onClick={logout} style={{ marginLeft: "auto", background: "#e94560", color: "#fff", border: "none", padding: "8px 16px", borderRadius: "6px", cursor: "pointer" }}>
        Logout
      </button>
    </nav>
  );
}
const linkStyle = { color: "#a0aec0", textDecoration: "none", fontWeight: "500" };

import { useEffect, useState } from "react";
import { getMembers, deleteMember } from "../api/api";

export default function Members() {
  const [members, setMembers] = useState([]);
  const [error, setError] = useState("");

  const load = () =>
    getMembers()
      .then((list) => { setMembers(list); setError(""); })
      .catch((e) => setError(e.message));

  useEffect(() => { load(); }, []);

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Remove ${name} from known members?`)) return;
    try {
      await deleteMember(id);
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <div style={{ padding: "32px" }}>
      <h2 style={{ color: "#e2e8f0" }}>Known Members ({members.length})</h2>
      {error && <p style={{ color: "#e94560" }}>{error}</p>}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: "20px", marginTop: "20px" }}>
        {members.map(m => (
          <div key={m.id} style={{ background: "#1a202c", borderRadius: "12px", padding: "20px", textAlign: "center", border: "1px solid #2d3748" }}>
            <img src={`http://localhost:8000/${m.photo_path}`} alt={m.name}
              style={{ width: "80px", height: "80px", borderRadius: "50%", objectFit: "cover", border: "3px solid #4299e1", marginBottom: "12px" }}
              onError={e => e.target.src = "https://via.placeholder.com/80"}
            />
            <div style={{ color: "#e2e8f0", fontWeight: "bold", fontSize: "16px" }}>{m.name}</div>
            <div style={{ color: "#68d391", fontSize: "13px", marginTop: "4px" }}>{m.relation}</div>
            <div style={{ color: "#4299e1", fontSize: "11px", marginTop: "4px" }}>📸 {m.total_angles || 0} angle photo{m.total_angles !== 1 ? "s" : ""}</div>
            <div style={{ color: "#718096", fontSize: "11px", marginTop: "4px" }}>{new Date(m.registered_at).toLocaleDateString()}</div>
            <button onClick={() => handleDelete(m.id, m.name)} style={{ marginTop: "12px", background: "#e53e3e", color: "#fff", border: "none", padding: "6px 14px", borderRadius: "6px", cursor: "pointer", fontSize: "13px" }}>
              Remove
            </button>
          </div>
        ))}
        {members.length === 0 && <p style={{ color: "#718096" }}>No members registered yet.</p>}
      </div>
    </div>
  );
}

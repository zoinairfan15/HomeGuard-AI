import { useState } from "react";
import { registerMember } from "../api/api";

export default function RegisterMember() {
  const [form, setForm] = useState({ name: "", relation: "" });
  const [photo, setPhoto] = useState(null);
  const [preview, setPreview] = useState(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

  const handlePhoto = (e) => {
    const file = e.target.files[0];
    setPhoto(file);
    setPreview(URL.createObjectURL(file));
  };

  const handleSubmit = async () => {
    if (!form.name || !form.relation || !photo) { setStatus("❌ All fields are required."); return; }
    setLoading(true); setStatus("");
    try {
      await registerMember(form.name, form.relation, photo);
      setStatus(`✅ ${form.name} registered successfully!`);
      setForm({ name: "", relation: "" }); setPhoto(null); setPreview(null);
    } catch (err) {
      setStatus(`❌ ${err.message}`);
    } finally { setLoading(false); }
  };

  return (
    <div style={{ padding: "32px", maxWidth: "500px", margin: "0 auto" }}>
      <h2 style={{ color: "#e2e8f0" }}>Register Known Member</h2>
      <p style={{ color: "#a0aec0" }}>Add a family member or trusted person to the system.</p>

      <input placeholder="Full Name" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} style={inputStyle} />
      <input placeholder="Relation (e.g. Family, Maid, Guard)" value={form.relation} onChange={e => setForm({ ...form, relation: e.target.value })} style={inputStyle} />

      <label style={{ display: "block", marginBottom: "8px", color: "#a0aec0" }}>Upload Clear Face Photo</label>
      <input type="file" accept="image/*" onChange={handlePhoto} style={{ marginBottom: "16px", color: "#a0aec0" }} />

      {preview && (
        <img src={preview} alt="preview" style={{ width: "120px", height: "120px", objectFit: "cover", borderRadius: "60px", border: "3px solid #e94560", display: "block", marginBottom: "16px" }} />
      )}

      {status && <p style={{ color: status.startsWith("✅") ? "#68d391" : "#e94560", marginBottom: "12px" }}>{status}</p>}

      <button onClick={handleSubmit} disabled={loading} style={btnStyle}>
        {loading ? "Processing face..." : "Register Member"}
      </button>
    </div>
  );
}

const inputStyle = { width: "100%", padding: "12px", marginBottom: "16px", borderRadius: "8px", border: "1px solid #2d3748", background: "#1a202c", color: "#fff", fontSize: "15px", boxSizing: "border-box" };
const btnStyle = { padding: "12px 28px", background: "#e94560", color: "#fff", border: "none", borderRadius: "8px", fontSize: "15px", cursor: "pointer", fontWeight: "bold" };

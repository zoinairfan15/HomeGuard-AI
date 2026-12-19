import { useState } from "react";
import { registerMember } from "../api/api";

const ANGLE_LABELS = [
  { label: "Front View", icon: "😐", desc: "Look straight at camera" },
  { label: "Left Side",  icon: "👈", desc: "Turn head slightly left" },
  { label: "Right Side", icon: "👉", desc: "Turn head slightly right" },
  { label: "Look Up",    icon: "👆", desc: "Tilt head slightly up" },
  { label: "Look Down",  icon: "👇", desc: "Tilt head slightly down" },
];

export default function RegisterMember() {
  const [form,     setForm]     = useState({ name: "", relation: "" });
  const [photos,   setPhotos]   = useState([]);
  const [previews, setPreviews] = useState([]);
  const [status,   setStatus]   = useState("");
  const [loading,  setLoading]  = useState(false);
  const [result,   setResult]   = useState(null);

  const handlePhotos = (e) => {
    const files = Array.from(e.target.files);
    if (files.length > 10) {
      setStatus("❌ Maximum 10 photos allowed.");
      return;
    }
    setPhotos(files);
    setPreviews(files.map(f => URL.createObjectURL(f)));
    setStatus("");
  };

  const removePhoto = (index) => {
    const newPhotos   = photos.filter((_, i) => i !== index);
    const newPreviews = previews.filter((_, i) => i !== index);
    setPhotos(newPhotos);
    setPreviews(newPreviews);
  };

  const handleSubmit = async () => {
    if (!form.name)     { setStatus("❌ Name is required.");            return; }
    if (!form.relation) { setStatus("❌ Relation is required.");        return; }
    if (photos.length === 0) { setStatus("❌ Upload at least 1 photo."); return; }

    setLoading(true);
    setStatus("");
    setResult(null);

    try {
      const data = await registerMember(form.name, form.relation, photos);
      setResult(data);
      setStatus("success");
      setForm({ name: "", relation: "" });
      setPhotos([]);
      setPreviews([]);
    } catch (err) {
      setStatus(`❌ ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: "24px", background: "#0f0f1a", minHeight: "100vh" }}>
      <div style={{ maxWidth: "640px", margin: "0 auto" }}>

        <h2 style={{ color: "#e2e8f0", marginBottom: "4px" }}>Register Known Member</h2>
        <p style={{ color: "#718096", marginBottom: "24px", fontSize: "14px" }}>
          Upload multiple angle photos for better recognition accuracy.
        </p>

        {/* Name + Relation */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px", marginBottom: "20px" }}>
          <div>
            <label style={labelStyle}>Full Name</label>
            <input
              placeholder="e.g. Zain Airfan"
              value={form.name}
              onChange={e => setForm({ ...form, name: e.target.value })}
              style={inputStyle}
            />
          </div>
          <div>
            <label style={labelStyle}>Relation</label>
            <select
              value={form.relation}
              onChange={e => setForm({ ...form, relation: e.target.value })}
              style={inputStyle}
            >
              <option value="">Select relation</option>
              <option>Family</option>
              <option>Friend</option>
              <option>Maid</option>
              <option>Guard</option>
              <option>Tenant</option>
              <option>Colleague</option>
              <option>Other</option>
            </select>
          </div>
        </div>

        {/* Angle Guide */}
        <div style={{ background: "#1a202c", borderRadius: "10px", padding: "16px", marginBottom: "20px", border: "1px solid #2d3748" }}>
          <div style={{ color: "#e2e8f0", fontSize: "14px", fontWeight: "bold", marginBottom: "12px" }}>
            📸 Recommended Photo Angles
          </div>
          <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
            {ANGLE_LABELS.map((a, i) => (
              <div key={i} style={{ background: "#0f0f1a", borderRadius: "8px", padding: "10px 14px", textAlign: "center", border: `1px solid ${previews[i] ? "#68d391" : "#2d3748"}`, minWidth: "100px" }}>
                <div style={{ fontSize: "24px" }}>{previews[i] ? "✅" : a.icon}</div>
                <div style={{ color: previews[i] ? "#68d391" : "#a0aec0", fontSize: "11px", marginTop: "4px", fontWeight: "bold" }}>{a.label}</div>
                <div style={{ color: "#718096", fontSize: "10px", marginTop: "2px" }}>{a.desc}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Upload Box */}
        <div style={{ marginBottom: "20px" }}>
          <label style={labelStyle}>Upload Photos (1-10 photos)</label>
          <label style={{
            display: "flex", flexDirection: "column", alignItems: "center",
            justifyContent: "center", padding: "32px", borderRadius: "10px",
            border: "2px dashed #4299e1", background: "#1a202c",
            cursor: "pointer", color: "#a0aec0", textAlign: "center"
          }}>
            <div style={{ fontSize: "36px", marginBottom: "8px" }}>📁</div>
            <div style={{ fontSize: "15px", fontWeight: "bold", color: "#e2e8f0" }}>
              Click to upload photos
            </div>
            <div style={{ fontSize: "12px", marginTop: "4px" }}>
              Hold Ctrl to select multiple · JPG, PNG · Max 10 photos
            </div>
            <input
              type="file"
              accept="image/*"
              multiple
              onChange={handlePhotos}
              style={{ display: "none" }}
            />
          </label>
        </div>

        {/* Photo Previews */}
        {previews.length > 0 && (
          <div style={{ marginBottom: "20px" }}>
            <div style={{ color: "#a0aec0", fontSize: "13px", marginBottom: "10px" }}>
              {previews.length} photo{previews.length > 1 ? "s" : ""} selected:
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(100px, 1fr))", gap: "10px" }}>
              {previews.map((src, i) => (
                <div key={i} style={{ position: "relative" }}>
                  <img
                    src={src}
                    alt={`angle ${i + 1}`}
                    style={{ width: "100%", height: "90px", objectFit: "cover", borderRadius: "8px", border: "2px solid #4299e1" }}
                  />
                  <div style={{ position: "absolute", top: "4px", left: "4px", background: "#4299e1", color: "#fff", fontSize: "10px", padding: "2px 6px", borderRadius: "4px" }}>
                    {ANGLE_LABELS[i]?.label || `Angle ${i + 1}`}
                  </div>
                  <button
                    onClick={() => removePhoto(i)}
                    style={{ position: "absolute", top: "4px", right: "4px", background: "#e94560", color: "#fff", border: "none", borderRadius: "50%", width: "20px", height: "20px", cursor: "pointer", fontSize: "12px", display: "flex", alignItems: "center", justifyContent: "center" }}>
                    ✕
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Status */}
        {status === "success" && result && (
          <div style={{ background: "#1a202c", border: "1px solid #68d391", borderRadius: "10px", padding: "16px", marginBottom: "16px" }}>
            <div style={{ color: "#68d391", fontWeight: "bold", fontSize: "15px", marginBottom: "8px" }}>
              ✅ {result.message}
            </div>
            <div style={{ color: "#a0aec0", fontSize: "13px" }}>
              📸 Photos uploaded: {result.total_photos}<br />
              ✅ Face embeddings saved: {result.successful_embeddings}<br />
              {result.failed > 0 && <span style={{ color: "#e94560" }}>❌ Failed (no face detected): {result.failed}</span>}
            </div>
          </div>
        )}

        {status && status !== "success" && (
          <div style={{ color: "#e94560", fontSize: "14px", marginBottom: "16px", background: "#1a202c", padding: "12px", borderRadius: "8px", border: "1px solid #e9456033" }}>
            {status}
          </div>
        )}

        {/* Submit Button */}
        <button
          onClick={handleSubmit}
          disabled={loading}
          style={{ width: "100%", padding: "14px", background: loading ? "#4a5568" : "#e94560", color: "#fff", border: "none", borderRadius: "10px", fontSize: "16px", cursor: loading ? "not-allowed" : "pointer", fontWeight: "bold" }}>
          {loading ? `⏳ Processing ${photos.length} photos...` : `🔒 Register Member (${photos.length} photo${photos.length !== 1 ? "s" : ""})`}
        </button>

      </div>
    </div>
  );
}

const inputStyle = {
  width: "100%", padding: "12px", borderRadius: "8px",
  border: "1px solid #2d3748", background: "#1a202c",
  color: "#fff", fontSize: "14px", boxSizing: "border-box"
};
const labelStyle = {
  display: "block", color: "#a0aec0",
  fontSize: "13px", marginBottom: "6px", fontWeight: "bold"
};
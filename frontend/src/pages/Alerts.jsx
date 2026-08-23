import { useEffect, useState } from "react";
import { getAlerts, markAllRead } from "../api/api";

export default function Alerts() {
  const [alerts, setAlerts] = useState([]);

  const load = async () => setAlerts(await getAlerts());

  useEffect(() => { load(); }, []);

  const handleMarkAll = async () => { await markAllRead(); load(); };

  return (
    <div style={{ padding: "32px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px" }}>
        <h2 style={{ color: "#e2e8f0" }}>Intrusion Alerts ({alerts.length})</h2>
        <button onClick={handleMarkAll} style={{ background: "#2d3748", color: "#a0aec0", border: "none", padding: "8px 16px", borderRadius: "6px", cursor: "pointer" }}>
          Mark All Read
        </button>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {alerts.map(a => (
          <div key={a.id} style={{ background: a.status === "unread" ? "#1a1a2e" : "#1a202c", border: `1px solid ${a.status === "unread" ? "#e94560" : "#2d3748"}`, borderRadius: "10px", padding: "16px", display: "flex", alignItems: "center", gap: "16px" }}>
            {a.snapshot_path && (
              <img src={`http://localhost:8000/${a.snapshot_path}`} alt="snapshot"
                style={{ width: "80px", height: "60px", objectFit: "cover", borderRadius: "6px", border: "2px solid #e94560" }}
                onError={e => e.target.style.display = "none"}
              />
            )}
            <div>
              <div style={{ color: "#e94560", fontWeight: "bold" }}>⚠️ INTRUDER DETECTED</div>
              <div style={{ color: "#a0aec0", fontSize: "13px", marginTop: "4px" }}>{new Date(a.detected_at).toLocaleString()}</div>
            </div>
            {a.status === "unread" && <span style={{ marginLeft: "auto", background: "#e94560", color: "#fff", padding: "4px 10px", borderRadius: "12px", fontSize: "12px" }}>NEW</span>}
          </div>
        ))}
        {alerts.length === 0 && <p style={{ color: "#718096" }}>No alerts yet. System is monitoring.</p>}
      </div>
    </div>
  );
}

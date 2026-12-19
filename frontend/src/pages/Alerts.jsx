import { useEffect, useState } from "react";
import { getAlerts, markAllRead, markRead } from "../api/api";
import { AuthImage, AuthVideo } from "../components/AuthMedia";

const note = { background: "#0f0f1a", borderRadius: "8px", padding: "20px", textAlign: "center", color: "#718096", fontSize: "13px" };
const title = { color: "#718096", fontSize: "12px", margin: "14px 0 8px", fontWeight: "bold" };

export default function Alerts() {
  const [alerts, setAlerts] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState("");
  const [now, setNow] = useState(() => Date.now());

  const load = () =>
    getAlerts()
      .then((list) => { setAlerts(list); setNow(Date.now()); setError(""); })
      .catch((e) => setError(e.message));

  // load now, then every 5 seconds, so new alerts and finished clips appear by themselves
  useEffect(() => {
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, []);

  const current = alerts.find((a) => a.id === selectedId) || null;
  const ageSeconds = current ? (now - new Date(current.detected_at).getTime()) / 1000 : 0;

  const open = async (alert) => {
    if (selectedId === alert.id) return setSelectedId(null);
    setSelectedId(alert.id);
    if (alert.status === "unread") {
      try { await markRead(alert.id); load(); } catch { /* not important */ }
    }
  };

  const handleMarkAll = async () => {
    try { await markAllRead(); load(); } catch (e) { setError(e.message); }
  };

  return (
    <div style={{ padding: "24px", background: "#0f0f1a", minHeight: "100vh" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px" }}>
        <div>
          <h2 style={{ color: "#e2e8f0", margin: 0 }}>⚠️ Intrusion Alerts</h2>
          <p style={{ color: "#718096", margin: "4px 0 0", fontSize: "13px" }}>
            {alerts.length} total · {alerts.filter((a) => a.status === "unread").length} unread
          </p>
        </div>
        <button onClick={handleMarkAll}
          style={{ background: "#2d3748", color: "#a0aec0", border: "none", padding: "10px 18px", borderRadius: "8px", cursor: "pointer" }}>
          ✅ Mark All Read
        </button>
      </div>

      {error && <div style={{ ...note, color: "#e94560", marginBottom: 16 }}>{error}</div>}

      <div style={{ display: "grid", gridTemplateColumns: current ? "1fr 1fr" : "1fr", gap: "20px", alignItems: "start" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
          {alerts.map((a) => (
            <div key={a.id} onClick={() => open(a)}
              style={{
                background: selectedId === a.id ? "#2d3748" : "#1a202c",
                border: `1px solid ${a.status === "unread" ? "#e94560" : "#2d3748"}`,
                borderRadius: "10px", padding: "14px", cursor: "pointer",
                display: "flex", alignItems: "center", gap: "14px",
              }}>
              {a.has_snapshot ? (
                <AuthImage path={`/alerts/${a.id}/snapshot`} alt="snapshot"
                  style={{ width: "84px", height: "62px", objectFit: "cover", borderRadius: "6px", border: "2px solid #e94560", flexShrink: 0 }}
                  fallback={<div style={{ width: 84, fontSize: 26, textAlign: "center" }}>🚨</div>} />
              ) : (
                <div style={{ width: 84, fontSize: 26, textAlign: "center" }}>🚨</div>
              )}
              <div style={{ flex: 1, textAlign: "left" }}>
                <div style={{ color: "#e94560", fontWeight: "bold", fontSize: "14px" }}>Intruder Detected</div>
                <div style={{ color: "#a0aec0", fontSize: "12px", marginTop: "4px" }}>{new Date(a.detected_at).toLocaleString()}</div>
                <div style={{ display: "flex", gap: "8px", marginTop: "6px" }}>
                  {a.has_video && <span style={{ background: "#0f0f1a", color: "#68d391", padding: "2px 8px", borderRadius: "4px", fontSize: "11px" }}>🎥 Video</span>}
                  {a.has_snapshot && <span style={{ background: "#0f0f1a", color: "#4299e1", padding: "2px 8px", borderRadius: "4px", fontSize: "11px" }}>📸 Snapshot</span>}
                </div>
              </div>
              {a.status === "unread" && <div style={{ width: 8, height: 8, borderRadius: "50%", background: "#e94560" }} />}
            </div>
          ))}
          {alerts.length === 0 && (
            <div style={{ textAlign: "center", padding: "48px", color: "#718096" }}>
              <div style={{ fontSize: "48px", marginBottom: "12px" }}>✅</div>
              No alerts yet. The system is monitoring.
            </div>
          )}
        </div>

        {current && (
          <div style={{ background: "#1a202c", borderRadius: "12px", padding: "20px", border: "1px solid #2d3748", position: "sticky", top: "20px", textAlign: "left" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3 style={{ color: "#e2e8f0", margin: 0, fontSize: "16px" }}>📋 Alert Detail</h3>
              <button onClick={() => setSelectedId(null)}
                style={{ background: "none", border: "none", color: "#718096", cursor: "pointer", fontSize: "20px" }}>✕</button>
            </div>
            <div style={{ color: "#a0aec0", fontSize: "13px", marginTop: 6 }}>🕐 {new Date(current.detected_at).toLocaleString()}</div>

            <div style={title}>📸 SNAPSHOT</div>
            {current.has_snapshot ? (
              <AuthImage path={`/alerts/${current.id}/snapshot`} alt="intruder snapshot"
                style={{ width: "100%", borderRadius: "8px", border: "2px solid #e94560" }}
                fallback={<div style={note}>The snapshot could not be loaded.</div>} />
            ) : (
              <div style={note}>
                {current.snapshot_path ? "The snapshot file was not found in backend/photos/snapshots." : "No snapshot was saved for this alert."}
              </div>
            )}

            <div style={title}>🎥 VIDEO CLIP</div>
            {current.has_video ? (
              <AuthVideo path={`/alerts/${current.id}/video`} fileName={`intruder-clip-${current.id}`}
                style={{ width: "100%", borderRadius: "8px", border: "2px solid #68d391" }} />
            ) : (
              <div style={note}>
                {!current.video_clip_path && ageSeconds < 60
                  ? "The clip is still being recorded. This page refreshes by itself."
                  : current.video_clip_path
                    ? "The clip file was not found in backend/clips."
                    : "No video clip was saved for this alert."}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}


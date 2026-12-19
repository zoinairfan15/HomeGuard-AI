import { useEffect, useState } from "react";
import { getUnreadCount, getAlerts, getMembers } from "../api/api";

export default function Dashboard() {
  const [stats, setStats] = useState({ unread: 0, totalAlerts: 0, members: 0 });

  useEffect(() => {
    const load = async () => {
      try {
        const [countRes, alerts, members] = await Promise.all([getUnreadCount(), getAlerts(), getMembers()]);
        setStats({ unread: countRes.unread, totalAlerts: alerts.length, members: members.length });
      } catch {
        // an expired login sends you to the login page (api.js); keep the old numbers if the server is briefly unreachable
      }
    };
    load();
    const interval = setInterval(load, 10000); // refresh every 10s
    return () => clearInterval(interval);
  }, []);

  const cards = [
    { label: "Registered Members", value: stats.members, color: "#4299e1", icon: "👤" },
    { label: "Total Alerts", value: stats.totalAlerts, color: "#ed8936", icon: "🔔" },
    { label: "Unread Alerts", value: stats.unread, color: "#e94560", icon: "⚠️" },
    { label: "System Status", value: "ACTIVE", color: "#68d391", icon: "✅" },
  ];

  return (
    <div style={{ padding: "32px" }}>
      <h2 style={{ color: "#e2e8f0", marginBottom: "8px" }}>Security Dashboard</h2>
      <p style={{ color: "#718096", marginBottom: "28px" }}>Real-time overview of your home security system.</p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: "20px" }}>
        {cards.map(c => (
          <div key={c.label} style={{ background: "#1a202c", borderRadius: "12px", padding: "24px", border: `1px solid ${c.color}33` }}>
            <div style={{ fontSize: "32px", marginBottom: "8px" }}>{c.icon}</div>
            <div style={{ color: c.color, fontSize: "32px", fontWeight: "bold" }}>{c.value}</div>
            <div style={{ color: "#a0aec0", fontSize: "14px", marginTop: "4px" }}>{c.label}</div>
          </div>
        ))}
      </div>
      <div style={{ marginTop: "32px", background: "#1a202c", borderRadius: "12px", padding: "24px", border: "1px solid #2d3748" }}>
        <h3 style={{ color: "#e2e8f0", marginBottom: "12px" }}>📡 Live Camera Feed</h3>
        <p style={{ color: "#718096" }}>
          The AI recognition engine runs as a separate Python process. Start it with:<br />
          <code style={{ background: "#0f0f1a", padding: "8px 12px", borderRadius: "6px", color: "#68d391", display: "inline-block", marginTop: "8px" }}>
            python ai_engine/recognition_engine.py
          </code>
        </p>
      </div>
    </div>
  );
}

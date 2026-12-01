import React, { useEffect, useState } from "react";
import { api } from "../api/client.js";
import { formatISTTime, formatISTTodayHeading, parseApiTimestamp } from "../utils/datetime.js";

function initials(name) {
  return name.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
}

export default function Dashboard() {
  const [students, setStudents] = useState([]);
  const [today, setToday] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const [s, t] = await Promise.all([api.listStudents(), api.todayAttendance()]);
      setError("");
      setStudents(s);
      setToday(t);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const interval = setInterval(load, 15000); // light polling for a "live" feel
    return () => clearInterval(interval);
  }, []);

  const studentMap = Object.fromEntries(students.map((s) => [s.id, s]));
  const presentCount = today.filter((r) => r.status === "present").length;
  const lateCount = today.filter((r) => r.status === "late").length;
  const enrolledCount = students.filter((s) => s.has_face_enrolled).length;
  const recent = [...today]
    .sort((a, b) => (parseApiTimestamp(b.check_in_time)?.getTime() || 0) - (parseApiTimestamp(a.check_in_time)?.getTime() || 0))
    .slice(0, 8);

  return (
    <div>
      <div className="page-header">
        <div>
          <p className="eyebrow">Today · {formatISTTodayHeading()}</p>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-sub">Live overview of check-ins recognized by the classroom cameras.</p>
        </div>
      </div>

      {error && <div className="login-error" style={{ marginBottom: 16 }}>{error}</div>}

      <div className="stat-grid">
        <div className="stat-card">
          <p className="stat-label">Checked in today</p>
          <p className="stat-value accent">{presentCount + lateCount}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">On time</p>
          <p className="stat-value accent">{presentCount}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Late arrivals</p>
          <p className="stat-value late">{lateCount}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Enrolled students</p>
          <p className="stat-value">{enrolledCount} <span style={{ fontSize: 15, color: "var(--muted)", fontWeight: 500 }}>/ {students.length}</span></p>
        </div>
      </div>

      <div className="card">
        <div className="card-pad" style={{ borderBottom: "1px solid var(--border)" }}>
          <strong>Recent check-ins</strong>
        </div>
        {loading ? (
          <div className="empty-state">Loading…</div>
        ) : recent.length === 0 ? (
          <div className="empty-state">
            <div className="icon">◉</div>
            No one has checked in yet today.
          </div>
        ) : (
          <table>
            <thead>
              <tr><th>Student</th><th>Time</th><th>Status</th><th>Confidence</th></tr>
            </thead>
            <tbody>
              {recent.map((r) => {
                const s = studentMap[r.student_id];
                return (
                  <tr key={r.id}>
                    <td className="name-cell">
                      <span className="avatar-dot">{s ? initials(s.full_name) : "?"}</span>
                      {s ? s.full_name : `Student #${r.student_id}`}
                    </td>
                    <td className="mono">{formatISTTime(r.check_in_time)}</td>
                    <td><span className={`badge ${r.status}`}>{r.status}</span></td>
                    <td className="mono">{r.confidence != null ? `${Math.round(r.confidence * 100)}%` : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

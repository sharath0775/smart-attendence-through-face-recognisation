import React, { useEffect, useState } from "react";
import { api } from "../api/client.js";
import { formatISTTime, toISTDateInputValue } from "../utils/datetime.js";

function toISODate(d) {
  return toISTDateInputValue(d);
}

export default function Reports() {
  const [students, setStudents] = useState([]);
  const [studentId, setStudentId] = useState("");
  const [start, setStart] = useState(toISODate(new Date(Date.now() - 30 * 24 * 3600 * 1000)));
  const [end, setEnd] = useState(toISODate(new Date()));
  const [records, setRecords] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.listStudents().then((s) => {
      setStudents(s);
      if (s.length > 0) setStudentId(String(s[0].id));
    }).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!studentId) return;
    setLoading(true);
    setError("");
    api.attendanceForStudent(studentId, start, end)
      .then(setRecords)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [studentId, start, end]);

  const present = records.filter((r) => r.status === "present").length;
  const late = records.filter((r) => r.status === "late").length;
  const total = records.length;
  const attendanceRate = total > 0 ? Math.round(((present + late) / total) * 100) : null;

  return (
    <div>
      <div className="page-header">
        <div>
          <p className="eyebrow">History</p>
          <h1 className="page-title">Reports</h1>
          <p className="page-sub">Attendance history for a single student over a date range.</p>
        </div>
      </div>

      {error && <div className="login-error" style={{ marginBottom: 16 }}>{error}</div>}

      <div className="card card-pad" style={{ marginBottom: 20 }}>
        <div className="form-row">
          <div className="field">
            <label>Student</label>
            <select value={studentId} onChange={(e) => setStudentId(e.target.value)}>
              {students.map((s) => (
                <option key={s.id} value={s.id}>{s.full_name} ({s.student_code})</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>From</label>
            <input type="date" value={start} onChange={(e) => setStart(e.target.value)} />
          </div>
          <div className="field">
            <label>To</label>
            <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
          </div>
        </div>
      </div>

      <div className="stat-grid">
        <div className="stat-card">
          <p className="stat-label">Days recorded</p>
          <p className="stat-value">{total}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">On time</p>
          <p className="stat-value accent">{present}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Late</p>
          <p className="stat-value late">{late}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Attendance rate</p>
          <p className="stat-value">{attendanceRate != null ? `${attendanceRate}%` : "—"}</p>
        </div>
      </div>

      <div className="card">
        <div className="card-pad" style={{ borderBottom: "1px solid var(--border)" }}>
          <strong>Daily log</strong>
        </div>
        {loading ? (
          <div className="empty-state">Loading…</div>
        ) : records.length === 0 ? (
          <div className="empty-state">
            <div className="icon">▤</div>
            No attendance records in this range.
          </div>
        ) : (
          <table>
            <thead>
              <tr><th>Date</th><th>Check-in</th><th>Check-out</th><th>Status</th><th>Confidence</th></tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td className="mono">{r.date}</td>
                  <td className="mono">{formatISTTime(r.check_in_time)}</td>
                  <td className="mono">{formatISTTime(r.check_out_time)}</td>
                  <td><span className={`badge ${r.status}`}>{r.status}</span></td>
                  <td className="mono">{r.confidence != null ? `${Math.round(r.confidence * 100)}%` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

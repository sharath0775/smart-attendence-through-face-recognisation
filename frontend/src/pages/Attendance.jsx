import React, { useEffect, useRef, useState } from "react";
import { api } from "../api/client.js";
import { formatISTTime } from "../utils/datetime.js";

export default function Attendance() {
  const [students, setStudents] = useState([]);
  const [records, setRecords] = useState([]);
  const [error, setError] = useState("");
  const [scanResult, setScanResult] = useState(null);
  const [scanning, setScanning] = useState(false);
  const fileInputRef = useRef(null);

  const load = async () => {
    try {
      const [s, r] = await Promise.all([api.listStudents(), api.todayAttendance()]);
      setError("");
      setStudents(s);
      setRecords(r);
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => { load(); }, []);

  const studentMap = Object.fromEntries(students.map((s) => [s.id, s]));

  const scanFromCamera = async () => {
    setScanning(true);
    setScanResult(null);
    try {
      const result = await api.markFromCamera();
      setScanResult(result);
      load();
    } catch (err) {
      setScanResult({ success: false, reason: err.message });
    } finally {
      setScanning(false);
    }
  };

  const scanFromUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setScanning(true);
    setScanResult(null);
    try {
      const result = await api.markFromUpload(file);
      setScanResult(result);
      load();
    } catch (err) {
      setScanResult({ success: false, reason: err.message });
    } finally {
      setScanning(false);
      e.target.value = "";
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <p className="eyebrow">Live check-in</p>
          <h1 className="page-title">Attendance</h1>
          <p className="page-sub">Scan a face to mark attendance and notify a guardian automatically.</p>
        </div>
      </div>

      {error && <div className="login-error" style={{ marginBottom: 16 }}>{error}</div>}

      <div className="card card-pad" style={{ marginBottom: 20 }}>
        <div className="toolbar" style={{ marginBottom: scanResult ? 14 : 0 }}>
          <button className="btn btn-accent" onClick={scanFromCamera} disabled={scanning}>
            {scanning ? "Scanning…" : "Scan with server camera"}
          </button>
          <label className="btn btn-ghost" style={{ cursor: "pointer" }}>
            Scan an uploaded photo
            <input ref={fileInputRef} type="file" accept="image/*" hidden onChange={scanFromUpload} disabled={scanning} />
          </label>
        </div>

        {scanResult && (
          scanResult.success ? (
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <span className="avatar-dot" style={{ width: 40, height: 40, fontSize: 15 }}>
                {scanResult.student_name?.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase()}
              </span>
              <div>
                <div style={{ fontWeight: 600 }}>{scanResult.student_name} checked in</div>
                <div style={{ fontSize: 13, color: "var(--muted)" }}>
                  <span className={`badge ${scanResult.status}`} style={{ marginRight: 8 }}>{scanResult.status}</span>
                  confidence {Math.round((scanResult.confidence || 0) * 100)}%
                  {scanResult.notifications && scanResult.notifications.length > 0 && (
                    <> · guardian notified via {scanResult.notifications.map((n) => n.channel).join(", ")}</>
                  )}
                </div>
              </div>
            </div>
          ) : (
            <div className="login-error" style={{ margin: 0 }}>{scanResult.reason || "Could not mark attendance."}</div>
          )
        )}
      </div>

      <div className="card">
        <div className="card-pad" style={{ borderBottom: "1px solid var(--border)" }}>
          <strong>Today's log</strong>
        </div>
        {records.length === 0 ? (
          <div className="empty-state">
            <div className="icon">◉</div>
            No attendance recorded yet today.
          </div>
        ) : (
          <table>
            <thead>
              <tr><th>Student</th><th>Check-in</th><th>Check-out</th><th>Status</th><th>Notified</th></tr>
            </thead>
            <tbody>
              {records.map((r) => {
                const s = studentMap[r.student_id];
                return (
                  <tr key={r.id}>
                    <td>{s ? s.full_name : `Student #${r.student_id}`}</td>
                    <td className="mono">{formatISTTime(r.check_in_time)}</td>
                    <td className="mono">{formatISTTime(r.check_out_time)}</td>
                    <td><span className={`badge ${r.status}`}>{r.status}</span></td>
                    <td>{r.notified ? <span className="badge present">sent</span> : <span className="badge neutral">pending</span>}</td>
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

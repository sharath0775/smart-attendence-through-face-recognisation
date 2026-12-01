import React, { useEffect, useState } from "react";
import { api } from "../api/client.js";

function initials(name) {
  return name.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
}

function AddStudentForm({ onCreated }) {
  const [form, setForm] = useState({ student_code: "", full_name: "", grade: "", section: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.createStudent(form);
      setForm({ student_code: "", full_name: "", grade: "", section: "" });
      onCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="card card-pad" style={{ marginBottom: 20 }}>
      <strong style={{ display: "block", marginBottom: 14 }}>Add a student</strong>
      {error && <div className="login-error">{error}</div>}
      <div className="form-row">
        <div className="field">
          <label>Student code</label>
          <input value={form.student_code} onChange={set("student_code")} placeholder="S1042" required />
        </div>
        <div className="field">
          <label>Full name</label>
          <input value={form.full_name} onChange={set("full_name")} placeholder="Amara Okafor" required />
        </div>
      </div>
      <div className="form-row">
        <div className="field">
          <label>Grade</label>
          <input value={form.grade} onChange={set("grade")} placeholder="8" />
        </div>
        <div className="field">
          <label>Section</label>
          <input value={form.section} onChange={set("section")} placeholder="B" />
        </div>
      </div>
      <button className="btn btn-primary" disabled={busy}>{busy ? "Adding…" : "Add student"}</button>
    </form>
  );
}

function EnrollPanel({ student, onDone }) {
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const enrollFromCamera = async () => {
    setBusy(true);
    setStatus("");
    try {
      const result = await api.enrollFromCamera(student.id);
      setStatus(`Enrolled using ${result.samples_used} sample(s) from the classroom camera.`);
      onDone();
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  };

  const enrollFromUpload = async (e) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    setBusy(true);
    setStatus("");
    try {
      const result = await api.enrollFromUpload(student.id, files);
      setStatus(`Enrolled using ${result.samples_used} uploaded photo(s).`);
      onDone();
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  };

  return (
    <div style={{ padding: "12px 4px" }}>
      <p style={{ fontSize: 13, color: "var(--muted)", marginTop: 0 }}>
        Capture a face for <strong>{student.full_name}</strong> — either use the camera attached to this
        server, or upload a few clear reference photos.
      </p>
      <div className="toolbar">
        <button className="btn btn-accent" onClick={enrollFromCamera} disabled={busy}>
          {busy ? "Working…" : "Capture from camera"}
        </button>
        <label className="btn btn-ghost" style={{ cursor: "pointer" }}>
          Upload photos
          <input type="file" accept="image/*" multiple hidden onChange={enrollFromUpload} disabled={busy} />
        </label>
      </div>
      {status && <p style={{ fontSize: 13 }}>{status}</p>}
    </div>
  );
}

function ParentsPanel({ student }) {
  const [parents, setParents] = useState([]);
  const [form, setForm] = useState({ name: "", relation: "guardian", phone_number: "", telegram_chat_id: "", preferred_channel: "telegram" });
  const [error, setError] = useState("");

  const load = () => api.listParents(student.id).then(setParents).catch((e) => setError(e.message));
  useEffect(() => { load(); }, [student.id]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.addParent({ ...form, student_id: student.id });
      setForm({ name: "", relation: "guardian", phone_number: "", telegram_chat_id: "", preferred_channel: "telegram" });
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const remove = async (id) => {
    await api.deleteParent(id);
    load();
  };

  return (
    <div style={{ padding: "4px 4px 8px" }}>
      {error && <div className="login-error">{error}</div>}
      {parents.length === 0 ? (
        <p style={{ fontSize: 13, color: "var(--muted)" }}>No guardians linked yet — add one below to enable notifications.</p>
      ) : (
        <table style={{ marginBottom: 16 }}>
          <thead><tr><th>Name</th><th>Relation</th><th>Channel</th><th></th></tr></thead>
          <tbody>
            {parents.map((p) => (
              <tr key={p.id}>
                <td>{p.name}</td>
                <td style={{ textTransform: "capitalize" }}>{p.relation}</td>
                <td><span className="badge neutral">{p.preferred_channel}</span></td>
                <td><button className="btn btn-danger-ghost" onClick={() => remove(p.id)}>Remove</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <form onSubmit={submit}>
        <div className="form-row">
          <div className="field">
            <label>Guardian name</label>
            <input value={form.name} onChange={set("name")} required />
          </div>
          <div className="field">
            <label>Relation</label>
            <select value={form.relation} onChange={set("relation")}>
              <option value="mother">Mother</option>
              <option value="father">Father</option>
              <option value="guardian">Guardian</option>
            </select>
          </div>
        </div>
        <div className="form-row">
          <div className="field">
            <label>Preferred channel</label>
            <select value={form.preferred_channel} onChange={set("preferred_channel")}>
              <option value="telegram">Telegram</option>
              <option value="whatsapp">WhatsApp</option>
              <option value="both">Both</option>
            </select>
          </div>
          <div className="field">
            <label>Telegram chat ID</label>
            <input value={form.telegram_chat_id} onChange={set("telegram_chat_id")} placeholder="Optional" />
          </div>
          <div className="field">
            <label>WhatsApp number</label>
            <input value={form.phone_number} onChange={set("phone_number")} placeholder="+15551234567" />
          </div>
        </div>
        <button className="btn btn-primary">Link guardian</button>
      </form>
    </div>
  );
}

export default function Students() {
  const [students, setStudents] = useState([]);
  const [error, setError] = useState("");
  const [expanded, setExpanded] = useState(null); // { id, tab }

  const load = () =>
    api.listStudents()
      .then((data) => {
        setError("");
        setStudents(data);
      })
      .catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const toggle = (studentId, tab) => {
    setExpanded((cur) => (cur && cur.id === studentId && cur.tab === tab ? null : { id: studentId, tab }));
  };

  const remove = async (id) => {
    if (!window.confirm("Remove this student and all their records?")) return;
    await api.deleteStudent(id);
    load();
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <p className="eyebrow">Roster</p>
          <h1 className="page-title">Students</h1>
          <p className="page-sub">Manage enrollment and link parent contacts for notifications.</p>
        </div>
      </div>

      {error && <div className="login-error" style={{ marginBottom: 16 }}>{error}</div>}

      <AddStudentForm onCreated={load} />

      <div className="card">
        {students.length === 0 ? (
          <div className="empty-state">
            <div className="icon">◍</div>
            No students yet — add your first one above.
          </div>
        ) : (
          <table>
            <thead>
              <tr><th>Student</th><th>Grade</th><th>Face enrolled</th><th></th></tr>
            </thead>
            <tbody>
              {students.map((s) => (
                <React.Fragment key={s.id}>
                  <tr>
                    <td className="name-cell">
                      <span className="avatar-dot">{initials(s.full_name)}</span>
                      <div>
                        <div>{s.full_name}</div>
                        <div className="mono" style={{ fontSize: 12 }}>{s.student_code}</div>
                      </div>
                    </td>
                    <td>{s.grade ? `${s.grade}${s.section ? ` · ${s.section}` : ""}` : "—"}</td>
                    <td>
                      {s.has_face_enrolled
                        ? <span className="badge present">enrolled</span>
                        : <span className="badge neutral">not enrolled</span>}
                    </td>
                    <td>
                      <div className="toolbar" style={{ margin: 0 }}>
                        <button className="btn btn-ghost" onClick={() => toggle(s.id, "enroll")}>Enroll face</button>
                        <button className="btn btn-ghost" onClick={() => toggle(s.id, "parents")}>Guardians</button>
                        <button className="btn btn-danger-ghost" onClick={() => remove(s.id)}>Remove</button>
                      </div>
                    </td>
                  </tr>
                  {expanded && expanded.id === s.id && (
                    <tr>
                      <td colSpan={4} style={{ background: "#fbfbfc" }}>
                        {expanded.tab === "enroll"
                          ? <EnrollPanel student={s} onDone={load} />
                          : <ParentsPanel student={s} />}
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

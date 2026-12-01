// Thin fetch wrapper around the FastAPI backend.
// In dev, Vite proxies /api -> http://localhost:8000 (see vite.config.js).

const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: options.body instanceof FormData ? undefined : { "Content-Type": "application/json" },
    ...options,
  });

  if (!res.ok) {
    let detail = res.statusText || `HTTP ${res.status}`;
    let parsedJson = false;
    try {
      const data = await res.json();
      parsedJson = true;
      if (Array.isArray(data.detail)) {
        detail = data.detail.map((e) => e.msg || JSON.stringify(e)).join("; ");
      } else {
        detail = data.detail || JSON.stringify(data);
      }
    } catch (_) {
      /* response had no JSON body */
    }
    if (!parsedJson && res.status >= 500) {
      detail = `Backend API unreachable (${res.status} ${res.statusText || "Internal Server Error"}) — make sure the FastAPI server is running on port 8000.`;
    }
    throw new Error(detail);
  }

  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  health: () => request("/health"),

  // Students
  listStudents: (activeOnly = true) => request(`/students?active_only=${activeOnly}`),
  getStudent: (id) => request(`/students/${id}`),
  createStudent: (payload) => request("/students", { method: "POST", body: JSON.stringify(payload) }),
  deleteStudent: (id) => request(`/students/${id}`, { method: "DELETE" }),
  enrollFromCamera: (id, samples = 5) =>
    request(`/students/${id}/enroll/camera?samples=${samples}`, { method: "POST" }),
  enrollFromUpload: (id, files) => {
    const form = new FormData();
    Array.from(files).forEach((f) => form.append("files", f));
    return request(`/students/${id}/enroll/upload`, { method: "POST", body: form });
  },

  // Parents
  listParents: (studentId) => request(`/parents/student/${studentId}`),
  addParent: (payload) => request("/parents", { method: "POST", body: JSON.stringify(payload) }),
  deleteParent: (id) => request(`/parents/${id}`, { method: "DELETE" }),
  pendingTelegramChats: () => request("/parents/telegram/pending-chats"),

  // Attendance
  markFromCamera: () => request("/attendance/mark/camera", { method: "POST" }),
  markFromUpload: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/attendance/mark/upload", { method: "POST", body: form });
  },
  todayAttendance: () => request("/attendance/today"),
  attendanceByDate: (day) => request(`/attendance/by-date/${day}`),
  attendanceForStudent: (studentId, start, end) => {
    const params = new URLSearchParams();
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    const qs = params.toString();
    return request(`/attendance/student/${studentId}${qs ? `?${qs}` : ""}`);
  },
  getPeriods: () => request("/attendance/periods"),
};

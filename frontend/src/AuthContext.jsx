import React, { createContext, useContext, useEffect, useState } from "react";

// Lightweight client-side session so the dashboard is gated behind a login
// screen. A real deployment should replace this with a backend-issued token
// (e.g. OAuth2/JWT) validated on every /api/* request.
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = sessionStorage.getItem("attendance_admin_user");
    return saved ? JSON.parse(saved) : null;
  });

  useEffect(() => {
    if (user) sessionStorage.setItem("attendance_admin_user", JSON.stringify(user));
    else sessionStorage.removeItem("attendance_admin_user");
  }, [user]);

  const login = (email, password) => {
    if (!email || !password) {
      throw new Error("Enter both an email and a password.");
    }
    // Demo-only check. Wire this up to a real auth endpoint before production use.
    setUser({ email, name: email.split("@")[0] });
  };

  const logout = () => setUser(null);

  return (
    <AuthContext.Provider value={{ user, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

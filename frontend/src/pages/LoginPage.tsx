import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import type { Health } from "../types";

type Mode = "login" | "register";

export function LoginPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<Mode>("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") await login(email, password);
      else await register(name, email, password);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function fillDemo(demoEmail: string, demoPassword: string) {
    setMode("login");
    setEmail(demoEmail);
    setPassword(demoPassword);
  }

  return (
    <div className="auth">
      <section className="card auth-card">
        <p className="eyebrow">MindLattice</p>
        <h1>{mode === "login" ? "Sign in" : "Create an account"}</h1>

        <form className="auth-form" onSubmit={onSubmit}>
          {mode === "register" && (
            <div className="field">
              <label htmlFor="name">Name</label>
              <input id="name" value={name} onChange={(e) => setName(e.target.value)} required maxLength={120}
                autoComplete="name" />
            </div>
          )}
          <div className="field">
            <label htmlFor="email">Email</label>
            <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required
              autoComplete="email" />
          </div>
          <div className="field">
            <label htmlFor="password">Password</label>
            <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)}
              required minLength={mode === "register" ? 8 : undefined}
              autoComplete={mode === "login" ? "current-password" : "new-password"} />
            {mode === "register" && <span className="muted small">At least 8 characters.</span>}
          </div>
          {error && <p className="error">{error}</p>}
          <button className="button" type="submit" disabled={busy}>
            {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>

        {health?.registration !== false && (
          <p className="muted small">
            {mode === "login" ? "New here? " : "Already have an account? "}
            <button className="link-button" type="button"
              onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }}>
              {mode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>
        )}

        {health?.demo && (
          <div className="demo-box">
            <p className="small strong">Demo accounts</p>
            <button className="link-button" type="button"
              onClick={() => fillDemo("teacher@mindlattice.demo", "demo-teacher")}>
              Teacher
            </button>
            <button className="link-button" type="button"
              onClick={() => fillDemo("student-a@mindlattice.demo", "demo-student")}>
              Student A
            </button>
          </div>
        )}
      </section>
    </div>
  );
}

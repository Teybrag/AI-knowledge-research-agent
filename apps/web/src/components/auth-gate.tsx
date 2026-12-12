"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { authConfigured, supabaseAuth } from "@/lib/api";

export default function AuthGate({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(!authConfigured);
  const [signedIn, setSignedIn] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    const client = supabaseAuth();
    if (!client) return;
    client.auth.getSession().then(({ data }) => {
      setSignedIn(Boolean(data.session));
      setReady(true);
    });
    const { data } = client.auth.onAuthStateChange((_event, session) => {
      setSignedIn(Boolean(session));
      setReady(true);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  async function authenticate(mode: "signin" | "signup") {
    const client = supabaseAuth();
    if (!client) return;
    setMessage("");
    const result = mode === "signin"
      ? await client.auth.signInWithPassword({ email, password })
      : await client.auth.signUp({ email, password });
    setMessage(result.error?.message ?? (mode === "signup" ? "Check your email to confirm your account." : "Signed in."));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void authenticate("signin");
  }

  if (!authConfigured || (ready && signedIn)) return <>{children}</>;
  if (!ready) return <main className="auth-screen"><p>Checking your secure session…</p></main>;
  return (
    <main className="auth-screen">
      <section className="auth-card">
        <p className="eyebrow">PRIVATE RESEARCH WORKSPACE</p>
        <h1>Welcome back.</h1>
        <p>Sign in to access your private libraries and research.</p>
        <form onSubmit={submit}>
          <label>Email<input type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label>
          <label>Password<input type="password" autoComplete="current-password" required minLength={8} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
          <button className="primary-button" type="submit">Sign in</button>
          <button className="quiet-button" type="button" onClick={() => void authenticate("signup")}>Create account</button>
        </form>
        {message && <p role="status" className="form-message">{message}</p>}
      </section>
    </main>
  );
}

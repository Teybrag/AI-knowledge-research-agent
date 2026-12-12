"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import ApiStatus from "@/components/api-status";
import { authConfigured, supabaseAuth } from "@/lib/api";

export default function WorkspaceShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  async function signOut() {
    await supabaseAuth()?.auth.signOut();
  }
  const nav = [
    ["/", "Overview"],
    ["/library", "Library"],
    ["/research", "Research"],
  ];
  return (
    <main className="app-shell">
      <aside className="sidebar">
        <Link className="brand" href="/" aria-label="Northstar home">
          <span className="brand-mark"><svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M5 18.5V5.5l14 13V5.5" stroke="currentColor" strokeWidth="2" /></svg></span>
          <span className="brand-copy"><strong>northstar</strong><small>RESEARCH WORKSPACE</small></span>
        </Link>
        <div className="workspace-switcher"><div className="workspace-avatar">T</div><span className="workspace-copy"><small>WORKSPACE</small><strong>Personal library</strong></span></div>
        <nav className="primary-nav" aria-label="Main navigation">
          <p className="nav-label">WORKSPACE</p>
          {nav.map(([href, label]) => <Link className={`nav-item ${pathname === href ? "nav-item--active" : ""}`} href={href} key={href}>{label}</Link>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="privacy-card"><strong>Private by design</strong><p>Your documents stay in your workspace and are never public.</p></div>
          <div className="profile-row"><div className="profile-avatar">TK</div><span><strong>Teybrag_Kay</strong><small>Personal workspace</small></span>{authConfigured && <button className="sign-out" onClick={signOut}>Sign out</button>}</div>
        </div>
      </aside>
      <section className="main-panel">
        <header className="topbar"><div className="breadcrumbs"><Link href="/">Workspace</Link><span className="crumb-separator">/</span><strong>{nav.find(([href]) => href === pathname)?.[1] ?? "Workspace"}</strong></div><div className="topbar-actions"><ApiStatus /></div></header>
        {children}
      </section>
    </main>
  );
}

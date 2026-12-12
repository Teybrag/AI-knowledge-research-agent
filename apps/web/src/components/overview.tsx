"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Library = { id: string; name: string };
type DocumentItem = { status: string };

export default function Overview() {
  const [libraryCount, setLibraryCount] = useState<number | null>(null);
  const [documentCount, setDocumentCount] = useState<number | null>(null);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const response = await apiFetch("/api/v1/libraries");
        if (!response.ok) throw new Error("Start the API and database to load your workspace.");
        const libraries: Library[] = await response.json();
        const results = await Promise.all(libraries.map((library) => apiFetch(`/api/v1/libraries/${library.id}/documents`)));
        const docs = await Promise.all(results.map((result) => result.ok ? result.json() as Promise<DocumentItem[]> : Promise.resolve([])));
        if (active) { setLibraryCount(libraries.length); setDocumentCount(docs.flat().length); }
      } catch (error) { if (active) setNotice(error instanceof Error ? error.message : "Workspace could not be loaded."); }
    }
    void load();
    return () => { active = false; };
  }, []);

  return <div className="page-content">
    <section className="welcome-row"><div><p className="eyebrow"><span className="eyebrow-line" /> YOUR KNOWLEDGE, IN CONTEXT</p><h1>Good ideas start<br /><em>with good sources.</em></h1><p className="welcome-copy">A focused place to organize your documents, compare evidence, and get answers tied to their sources.</p><div className="dashboard-actions"><Link className="primary-button" href="/library">Open your library</Link><Link className="secondary-button" href="/research">Start research</Link></div></div></section>
    {notice && <p className="notice notice--error" role="status">{notice}</p>}
    <div className="section-heading"><div><p className="eyebrow">YOUR WORKSPACE</p><h2>Research at a glance</h2></div><span className="section-caption">Live workspace data</span></div>
    <section className="feature-grid dashboard-grid">
      <article className="feature-card"><div className="feature-topline"><span className="feature-icon feature-icon--green">▤</span><span className="feature-status">LIBRARIES</span></div><h3>{libraryCount ?? "—"}</h3><p>{libraryCount === null ? "Waiting for the workspace…" : libraryCount === 1 ? "Private source collection" : "Private source collections"}</p><Link className="text-link" href="/library">Manage libraries →</Link></article>
      <article className="feature-card"><div className="feature-topline"><span className="feature-icon feature-icon--lavender">▧</span><span className="feature-status">DOCUMENTS</span></div><h3>{documentCount ?? "—"}</h3><p>{documentCount === null ? "Waiting for the workspace…" : "PDF and DOCX sources in your workspace"}</p><Link className="text-link" href="/library">Add documents →</Link></article>
      <article className="feature-card feature-card--dark"><div className="feature-topline"><span className="feature-icon feature-icon--dark">⌕</span><span className="feature-status feature-status--light">SOURCE GROUNDED</span></div><h3>Answers tied to evidence.</h3><p>Ask across selected libraries and review the exact source passage used for each citation.</p><Link className="text-link" href="/research">Open research desk →</Link></article>
    </section>
    <footer className="page-footer"><span>Northstar · AI Knowledge &amp; Research Agent</span><span>Built around evidence, not guesses.</span></footer>
  </div>;
}

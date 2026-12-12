"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";

type Library = { id: string; name: string; description: string | null; created_at: string };
type DocumentItem = { id: string; library_id: string; original_filename: string; status: string; status_message: string | null; page_count: number | null; created_at: string };

async function errorMessage(response: Response) {
  const payload = await response.json().catch(() => null);
  return typeof payload?.detail === "string" ? payload.detail : payload?.detail?.message ?? `Request failed (${response.status})`;
}

export default function LibraryWorkspace() {
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selected, setSelected] = useState("");
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadLibraries = useCallback(async () => {
    const response = await apiFetch("/api/v1/libraries");
    if (!response.ok) throw new Error(await errorMessage(response));
    const data: Library[] = await response.json();
    setLibraries(data);
    setSelected((current) => data.some((item) => item.id === current) ? current : data[0]?.id ?? "");
  }, []);

  const loadDocuments = useCallback(async (libraryId: string) => {
    if (!libraryId) { setDocuments([]); return; }
    const response = await apiFetch(`/api/v1/libraries/${libraryId}/documents`);
    if (!response.ok) throw new Error(await errorMessage(response));
    setDocuments(await response.json());
  }, []);

  useEffect(() => {
    void Promise.resolve().then(loadLibraries).catch((reason: Error) => setError(reason.message));
  }, [loadLibraries]);
  useEffect(() => {
    void Promise.resolve().then(() => loadDocuments(selected)).catch((reason: Error) => setError(reason.message));
  }, [loadDocuments, selected]);
  useEffect(() => {
    if (!documents.some((item) => ["queued", "processing"].includes(item.status))) return;
    const timer = window.setInterval(() => loadDocuments(selected).catch((reason: Error) => setError(reason.message)), 2500);
    return () => window.clearInterval(timer);
  }, [documents, loadDocuments, selected]);

  async function createLibrary(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const response = await apiFetch("/api/v1/libraries", { method: "POST", body: JSON.stringify({ name }) });
      if (!response.ok) throw new Error(await errorMessage(response));
      const created: Library = await response.json();
      setLibraries((current) => [created, ...current]); setSelected(created.id); setName("");
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not create library."); }
    finally { setBusy(false); }
  }

  async function uploadDocument(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!selected || !file) return;
    setBusy(true); setError("");
    try {
      const body = new FormData(); body.set("file", file);
      const response = await apiFetch(`/api/v1/libraries/${selected}/documents`, { method: "POST", body });
      if (!response.ok) throw new Error(await errorMessage(response));
      setFile(null); event.currentTarget.reset(); await loadDocuments(selected);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not upload document."); }
    finally { setBusy(false); }
  }

  return <div className="page-content workspace-content">
    <p className="eyebrow">YOUR SOURCES</p><h1 className="page-title">Document library</h1><p className="page-intro">Organize PDFs and Word documents into private research collections.</p>
    {error && <p className="notice notice--error" role="alert">{error}</p>}
    <div className="workspace-grid">
      <section className="panel-card">
        <div className="panel-heading"><div><p className="eyebrow">COLLECTIONS</p><h2>Your libraries</h2></div><span className="count-pill">{libraries.length}</span></div>
        <form className="inline-form" onSubmit={createLibrary}><label className="sr-only" htmlFor="library-name">New library name</label><input id="library-name" placeholder="e.g. Product research" required maxLength={120} value={name} onChange={(event) => setName(event.target.value)} /><button className="primary-button" disabled={busy}>Create</button></form>
        <div className="library-list">{libraries.map((library) => <button key={library.id} className={`library-row ${selected === library.id ? "library-row--active" : ""}`} onClick={() => setSelected(library.id)}><span className="library-symbol">▤</span><span><strong>{library.name}</strong><small>{library.description || "Private collection"}</small></span><span className="library-arrow">›</span></button>)}{libraries.length === 0 && <p className="empty-state">Create your first library to get started.</p>}</div>
      </section>
      <section className="panel-card">
        <div className="panel-heading"><div><p className="eyebrow">SOURCE FILES</p><h2>{libraries.find((item) => item.id === selected)?.name ?? "Choose a library"}</h2></div><span className="count-pill">{documents.length}</span></div>
        {selected && <form className="upload-box" onSubmit={uploadDocument}><label htmlFor="document-file">Add a PDF or DOCX file <small>Up to 20 MB · selectable PDF text is required</small></label><input id="document-file" type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={(event) => setFile(event.target.files?.[0] ?? null)} /><button className="primary-button" disabled={busy || !file}>{busy ? "Working…" : "Upload and index"}</button></form>}
        <div className="document-list">{documents.map((document) => <article className="document-row" key={document.id}><span className="file-icon">{document.original_filename.toLowerCase().endsWith(".pdf") ? "PDF" : "DOC"}</span><div className="document-copy"><strong>{document.original_filename}</strong><small>{document.page_count ? `${document.page_count} pages · ` : ""}{document.status_message || document.status}</small></div><span className={`status-tag status-tag--${document.status}`}>{document.status}</span></article>)}{selected && documents.length === 0 && <p className="empty-state">No documents yet. Upload a PDF or Word file above.</p>}</div>
        {selected && <Link className="text-link panel-link" href={`/research?library=${selected}`}>Ask questions about this library <span>→</span></Link>}
      </section>
    </div>
  </div>;
}

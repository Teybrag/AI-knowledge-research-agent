"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { apiFetch } from "@/lib/api";

type Library = { id: string; name: string };
type Citation = { source_id: string; document_id: string; document_name: string; page_number: number | null; locator: string; excerpt: string };
type Answer = { answer: string; citations: Citation[]; insufficient_evidence: boolean; model: string };
type ResearchCapabilities = { hosted_ai_enabled: boolean };

export default function ResearchWorkspace() {
  const params = useSearchParams();
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [hostedAiEnabled, setHostedAiEnabled] = useState(false);
  const [useHostedAi, setUseHostedAi] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const loadLibraries = useCallback(async () => {
    const [response, capabilitiesResponse] = await Promise.all([
      apiFetch("/api/v1/libraries"),
      apiFetch("/api/v1/research/capabilities"),
    ]);
    if (!response.ok) throw new Error("Could not load your libraries. Check that the API and database are running.");
    const data: Library[] = await response.json();
    setLibraries(data);
    if (capabilitiesResponse.ok) {
      const capabilities: ResearchCapabilities = await capabilitiesResponse.json();
      setHostedAiEnabled(capabilities.hosted_ai_enabled === true);
    }
    const requested = params.get("library");
    if (requested && data.some((library) => library.id === requested)) setSelected([requested]);
    else if (data.length) setSelected([data[0].id]);
  }, [params]);
  useEffect(() => {
    void Promise.resolve().then(loadLibraries).catch((reason: Error) => setError(reason.message));
  }, [loadLibraries]);

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!selected.length) return;
    setBusy(true); setError(""); setAnswer(null);
    try {
      const response = await apiFetch("/api/v1/research", {
        method: "POST",
        body: JSON.stringify({
          question,
          library_ids: selected,
          use_hosted_ai: hostedAiEnabled && useHostedAi,
        }),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) throw new Error(typeof payload?.detail === "string" ? payload.detail : "Research could not be completed.");
      setAnswer(payload as Answer);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Research could not be completed."); }
    finally { setBusy(false); setUseHostedAi(false); }
  }

  return <div className="page-content workspace-content">
    <p className="eyebrow">EVIDENCE FIRST</p><h1 className="page-title">Research desk</h1><p className="page-intro">Ask a question across selected sources. Each answer links back to the passage it used.</p>
    {error && <p className="notice notice--error" role="alert">{error}</p>}
    <section className="panel-card research-card">
      <label className="field-label" htmlFor="source-libraries">Search these libraries</label>
      <select id="source-libraries" multiple value={selected} onChange={(event) => setSelected(Array.from(event.target.selectedOptions, (option) => option.value))}>{libraries.map((library) => <option key={library.id} value={library.id}>{library.name}</option>)}</select>
      <small className="field-hint">Use Ctrl or Command to select more than one library.</small>
      <form className="question-form" onSubmit={ask}>
        <label className="field-label" htmlFor="research-question">What would you like to find out?</label>
        <textarea id="research-question" rows={4} minLength={3} maxLength={5000} required placeholder="Compare the main findings across these reports…" value={question} onChange={(event) => setQuestion(event.target.value)} />
        {hostedAiEnabled && <label className="ai-opt-in">
          <input type="checkbox" checked={useHostedAi} disabled={busy} onChange={(event) => setUseHostedAi(event.target.checked)} />
          <span>
            <strong>Use hosted AI for this answer</strong>
            <small>Your question and retrieved passages, with internal source IDs, will be sent to Vercel AI Gateway and Meta. Document names and page labels stay in this app. The request asks Gateway to use a provider that disallows prompt training; it can fail if none qualifies. This does not request zero data retention. Meta Muse Ember 1.1 is currently listed as free per token, but availability and terms can change. Leave unchecked for source-only answers.</small>
          </span>
        </label>}
        <div className="question-actions"><span>Answers cite the source passages used.</span><button className="primary-button" disabled={busy || !selected.length}>{busy ? "Researching…" : "Find evidence"}</button></div>
      </form>
    </section>
    {answer && <section className="answer-card" aria-live="polite"><div className="panel-heading"><div><p className="eyebrow">RESEARCH RESPONSE</p><h2>{answer.insufficient_evidence ? "More evidence needed" : "Findings"}</h2></div><span className="model-label">{answer.model}</span></div><p className="answer-copy">{answer.answer}</p>{answer.citations.length > 0 && <div className="citation-list"><h3>Sources</h3>{answer.citations.map((citation, index) => <article className="citation-card" key={citation.source_id}><div className="citation-title"><span>[{index + 1}]</span><strong>{citation.document_name}</strong><small>{citation.page_number ? `Page ${citation.page_number}` : citation.locator}</small></div><blockquote>{citation.excerpt}</blockquote></article>)}</div>}</section>}
  </div>;
}

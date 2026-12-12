import { Suspense } from "react";
import WorkspaceShell from "@/components/workspace-shell";
import ResearchWorkspace from "@/components/research-workspace";

export default function ResearchPage() {
  return <WorkspaceShell><Suspense fallback={<div className="page-content">Loading research workspace…</div>}><ResearchWorkspace /></Suspense></WorkspaceShell>;
}

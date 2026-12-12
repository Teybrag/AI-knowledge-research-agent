import type { ReactNode } from "react";
import ApiStatus from "@/components/api-status";

function Icon({ children, size = 18 }: { children: ReactNode; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {children}
    </svg>
  );
}

function BrandMark() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
        <path d="M5 18.5V5.5l14 13V5.5" stroke="currentColor" strokeWidth="2" />
        <circle cx="5" cy="5.5" r="2" fill="currentColor" />
        <circle cx="19" cy="18.5" r="2" fill="currentColor" />
      </svg>
    </span>
  );
}

export default function Home() {
  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#home" aria-label="Northstar home">
          <BrandMark />
          <span className="brand-copy">
            <strong>northstar</strong>
            <small>RESEARCH WORKSPACE</small>
          </span>
        </a>

        <div className="workspace-switcher">
          <div className="workspace-avatar">T</div>
          <span className="workspace-copy">
            <small>WORKSPACE</small>
            <strong>Personal library</strong>
          </span>
          <Icon size={15}>
            <path d="m8 10 4 4 4-4" />
          </Icon>
        </div>

        <nav className="primary-nav" aria-label="Main navigation">
          <p className="nav-label">WORKSPACE</p>
          <a className="nav-item nav-item--active" href="#home" aria-current="page">
            <Icon><rect x="3.5" y="3.5" width="7" height="7" rx="1.5" /><rect x="13.5" y="3.5" width="7" height="7" rx="1.5" /><rect x="3.5" y="13.5" width="7" height="7" rx="1.5" /><rect x="13.5" y="13.5" width="7" height="7" rx="1.5" /></Icon>
            Overview
          </a>
          <span className="nav-item nav-item--muted" aria-disabled="true">
            <Icon><path d="M4 6.5A1.5 1.5 0 0 1 5.5 5h4l2 2h7A1.5 1.5 0 0 1 20 8.5v9a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5z" /></Icon>
            Library <span className="nav-soon">NEXT</span>
          </span>
          <span className="nav-item nav-item--muted" aria-disabled="true">
            <Icon><path d="M7 18.5 3.5 21v-4.5A8.5 8.5 0 1 1 7 19" /><path d="M8 10h8M8 14h5" /></Icon>
            Research <span className="nav-soon">NEXT</span>
          </span>

          <p className="nav-label nav-label--spaced">MANAGE</p>
          <span className="nav-item nav-item--muted" aria-disabled="true">
            <Icon><path d="M4 19.5h16M6 16V9m4 7V5m4 11v-4m4 4V7" /></Icon>
            Activity
          </span>
          <span className="nav-item nav-item--muted" aria-disabled="true">
            <Icon><circle cx="12" cy="12" r="3" /><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.6.9l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.6-.9l-1.7.6-1.4-2.4 1.4-1.1A8 8 0 0 1 7 13.2l-1.7-.6v-2.8l1.7-.6a8 8 0 0 1 .7-1.7L6.3 6.4 7.7 4l1.7.6a8 8 0 0 1 1.6-.9l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.6.9l1.7-.6 1.4 2.4-1.4 1.1a8 8 0 0 1 .7 1.7l1.7.6v2.8l-1.7.6a8 8 0 0 1-.7 1.8Z" /></Icon>
            Settings
          </span>
        </nav>

        <div className="sidebar-bottom">
          <div className="privacy-card">
            <div className="privacy-icon">
              <Icon size={17}><path d="M12 3 5 6v5c0 4.5 3 8 7 10 4-2 7-5.5 7-10V6z" /><path d="m9 12 2 2 4-4" /></Icon>
            </div>
            <strong>Private by design</strong>
            <p>Your documents stay in your workspace and are never public.</p>
          </div>
          <div className="profile-row">
            <div className="profile-avatar">TK</div>
            <span><strong>Teybrag_Kay</strong><small>Personal workspace</small></span>
            <Icon size={16}><circle cx="5" cy="12" r="1" fill="currentColor" /><circle cx="12" cy="12" r="1" fill="currentColor" /><circle cx="19" cy="12" r="1" fill="currentColor" /></Icon>
          </div>
        </div>
      </aside>

      <section className="main-panel" id="home">
        <header className="topbar">
          <div className="breadcrumbs"><span>Workspace</span><span className="crumb-separator">/</span><strong>Overview</strong></div>
          <div className="topbar-actions">
            <ApiStatus />
            <button className="icon-button" aria-label="Notifications" disabled>
              <Icon><path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4" /></Icon>
            </button>
          </div>
        </header>

        <div className="page-content">
          <section className="welcome-row">
            <div>
              <p className="eyebrow"><span className="eyebrow-line" /> YOUR KNOWLEDGE, IN CONTEXT</p>
              <h1>Good ideas start<br /><em>with good sources.</em></h1>
              <p className="welcome-copy">A quieter place to read closely, connect evidence, and find the answer inside your own documents.</p>
            </div>
            <div className="welcome-orbit" aria-hidden="true">
              <div className="orbit orbit--outer" />
              <div className="orbit orbit--inner" />
              <div className="orbit-core"><BrandMark /></div>
              <span className="orbit-point orbit-point--one" />
              <span className="orbit-point orbit-point--two" />
              <span className="orbit-point orbit-point--three" />
            </div>
          </section>

          <section className="setup-banner" aria-labelledby="setup-title">
            <div className="setup-icon"><Icon size={22}><path d="M12 3v18M3 12h18" /><circle cx="12" cy="12" r="9" /></Icon></div>
            <div className="setup-copy">
              <span className="status-kicker">FIRST STEP · PROJECT FOUNDATIONS</span>
              <h2 id="setup-title">Your research space is taking shape</h2>
              <p>The API is connected to this workspace. Document libraries and cited research are the next build phase.</p>
            </div>
            <a className="text-link" href="https://github.com/Teybrag/AI-knowledge-research-agent" target="_blank" rel="noreferrer">
              View project <span aria-hidden="true">↗</span>
            </a>
          </section>

          <div className="section-heading">
            <div><p className="eyebrow">THE WORKSPACE</p><h2>Built for thoughtful research</h2></div>
            <span className="section-caption">A first-release blueprint</span>
          </div>

          <section className="feature-grid" aria-label="Planned workspace capabilities">
            <article className="feature-card feature-card--large">
              <div className="feature-topline"><span className="feature-icon feature-icon--green"><Icon size={19}><path d="M6 3.5h8l4 4v13H6a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2Z" /><path d="M14 3.5v5h5M8 13h8M8 16.5h6" /></Icon></span><span className="feature-status">PLANNED</span></div>
              <h3>Every answer, back to its source.</h3>
              <p>Read evidence beside the answer, with the document, page, and passage always in reach.</p>
              <div className="source-preview">
                <div className="source-preview-head"><span>Source preview</span><span>PAGE —</span></div>
                <div className="source-lines"><i /><i /><i /><i /></div>
                <div className="source-note"><span className="source-note-mark">[1]</span><span>Verified citation preview will appear here</span></div>
              </div>
            </article>

            <article className="feature-card">
              <div className="feature-topline"><span className="feature-icon feature-icon--lavender"><Icon size={19}><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4.5 4.5M8 10.8h5.6M10.8 8v5.6" /></Icon></span><span className="feature-status">PLANNED</span></div>
              <h3>Research across your library</h3>
              <p>Compare documents, follow a line of inquiry, and keep each session grounded in selected sources.</p>
              <div className="topic-chips"><span>Compare</span><span>Summarize</span><span>Explore</span></div>
            </article>

            <article className="feature-card feature-card--dark">
              <div className="feature-topline"><span className="feature-icon feature-icon--dark"><Icon size={19}><path d="M12 3 5 6v5c0 4.5 3 8 7 10 4-2 7-5.5 7-10V6z" /><path d="m9 12 2 2 4-4" /></Icon></span><span className="feature-status feature-status--light">PLANNED</span></div>
              <h3>Private by default</h3>
              <p>Personal libraries, scoped access, and local-first AI inference keep research under your control.</p>
              <div className="privacy-footer"><span className="privacy-pulse" /> Secure workspace architecture</div>
            </article>
          </section>

          <footer className="page-footer"><span>Northstar · AI Knowledge &amp; Research Agent</span><span>Built around evidence, not guesses.</span></footer>
        </div>
      </section>
    </main>
  );
}

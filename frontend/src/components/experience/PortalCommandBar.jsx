import React, { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

const NAVIGATION = {
  learner: [
    ["Dashboard", ""], ["My Subjects", "subjects"], ["My Courses", "courses"],
    ["Learning Resources", "resources"], ["Digital Library", "library"],
    ["Assignments", "assignments"], ["Assessments", "assessments"],
    ["Results", "results"], ["My Progress", "progress"], ["My Profile", "profile"],
  ],
  teacher: [
    ["Dashboard", ""], ["My Classes", "classes"], ["My Subjects", "subjects"],
    ["Lessons", "lessons"], ["Learning Resources", "resources"],
    ["Assignments", "assignments"], ["Assessments", "assessments"],
    ["Marking", "marking"], ["Learner Progress", "progress"],
    ["Reports", "reports"], ["My Profile", "profile"],
  ],
  parent: [
    ["Dashboard", ""], ["Learning Progress", "progress"], ["Assignments", "assignments"],
    ["Results", "results"], ["Teacher Feedback", "feedback"], ["My Profile", "profile"],
  ],
  school_admin: [
    ["Dashboard", ""], ["Learners", "learners"], ["Teachers", "teachers"],
    ["Classes", "classes"], ["Subjects", "subjects"], ["Enrolments", "enrolments"],
    ["Teacher Assignments", "teaching-assignments"], ["Learner Progress", "learner-progress"],
    ["Reports", "reports"], ["School Settings", "settings"], ["My Profile", "profile"],
  ],
  admin: [
    ["Dashboard", ""], ["Institutions", "institutions"], ["Users and Roles", "users"],
    ["Subjects / Curriculum", "curriculum"], ["Courses", "courses"], ["Enrolments", "enrolments"],
    ["Digital Library", "library"], ["Learning Content", "content"], ["Assignments", "assignments"],
    ["Assessments", "assessments"], ["Results", "results"], ["Parent Links", "parent-links"],
    ["Activity Completions", "activity-completions"], ["Submissions", "submissions"],
    ["Assessment Attempts", "assessment-attempts"], ["Activity Logs", "logs"], ["My Profile", "profile"],
  ],
};

const ROLE_LABELS = {
  learner: "Learner workspace",
  teacher: "Teacher workspace",
  parent: "Parent workspace",
  school_admin: "School administration",
  admin: "KLB administration",
};

function initials(name) {
  return String(name || "KLB User")
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || "")
    .join("");
}

export default function PortalCommandBar({ role, user, onSignOut, onToggleSidebar, searchSlot = null, utilitySlot = null }) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const base = role === "admin" ? "/portal/admin" :
    role === "school_admin" ? "/portal/school" :
    role === "teacher" ? "/portal/teacher" :
    role === "parent" ? "/portal/parent" : "/portal/learner";

  const entries = useMemo(() => {
    const list = NAVIGATION[role] || NAVIGATION.learner;
    const term = query.trim().toLowerCase();
    return list
      .filter(([label]) => !term || label.toLowerCase().includes(term))
      .slice(0, 7)
      .map(([label, slug]) => ({ label, path: slug ? `${base}/${slug}` : base }));
  }, [base, query, role]);

  function openFirstResult(event) {
    event.preventDefault();
    if (!entries.length) return;
    navigate(entries[0].path);
    setQuery("");
    setSearchOpen(false);
  }

  function openResult(path) {
    navigate(path);
    setQuery("");
    setSearchOpen(false);
  }

  function handleSearchKeyDown(event) {
    if (event.key === "Escape") {
      setSearchOpen(false);
      setQuery("");
    }
  }

  return (
    <header className="klb-commandbar">
      <div className="klb-commandbar-start">
        <button
          className="klb-mobile-menu"
          type="button"
          onClick={onToggleSidebar}
          aria-label="Toggle navigation menu"
          aria-controls="klb-portal-sidebar"
        >
          <svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <div className="klb-workspace-label">
          <span className="klb-workspace-kicker">KLB LEARN</span>
          <strong>{ROLE_LABELS[role] || "Learning workspace"}</strong>
        </div>
      </div>

      <div className="klb-command-search-wrap">
        {searchSlot ? (
          <div className="klb-command-search-slot">{searchSlot}</div>
        ) : (
          <>
            <form className="klb-command-search" role="search" onSubmit={openFirstResult}>
              <svg className="klb-search-symbol" aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="11" cy="11" r="7" />
                <path d="m20 20-3.5-3.5" />
              </svg>
              <label className="sr-only" htmlFor="klb-global-navigation-search">Search your workspace</label>
              <input
                id="klb-global-navigation-search"
                type="search"
                placeholder="Search pages and tools"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                onFocus={() => setSearchOpen(true)}
                onKeyDown={handleSearchKeyDown}
                autoComplete="off"
                aria-expanded={searchOpen && Boolean(query.trim())}
                aria-controls="klb-command-search-results"
              />
              <kbd>Enter</kbd>
            </form>
            {searchOpen && query.trim() ? (
              <div className="klb-command-results" id="klb-command-search-results" role="listbox" aria-label="Matching pages">
                {entries.length ? entries.map((entry) => (
                  <button
                    type="button"
                    role="option"
                    aria-selected="false"
                    key={entry.path}
                    onClick={() => openResult(entry.path)}
                  >
                    <span>{entry.label}</span>
                    <span aria-hidden="true">Open</span>
                  </button>
                )) : <p>No matching pages. Try another search.</p>}
              </div>
            ) : null}
          </>
        )}
      </div>

      <div className="klb-commandbar-actions">
        {utilitySlot ? <div className="klb-commandbar-utility">{utilitySlot}</div> : null}
        <Link className="klb-public-link" to="/">Public website</Link>
        <div className="klb-account-chip">
          <span className="klb-account-avatar" aria-hidden="true">{initials(user?.full_name)}</span>
          <span className="klb-account-copy">
            <strong>{user?.full_name || "KLB User"}</strong>
            <small>{user?.role_label || ROLE_LABELS[role]}</small>
          </span>
        </div>
        <button className="klb-signout-button" type="button" onClick={onSignOut}>Sign out</button>
      </div>
    </header>
  );
}

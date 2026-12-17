import React, { useEffect, useMemo, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { portalCopy } from "../data/copy";

const pair = (value, fallback) =>
  Array.isArray(value) ? { title: value[0], text: value[1] } : { title: fallback, text: value || "" };

const ROLE_CONFIG = {
  learner: {
    base: "/portal/learner",
    title: portalCopy.learner.dashboard,
    intro: portalCopy.learner.intro,
    nav: [
      ["dashboard", "My Dashboard"],
      ["subjects", "My Subjects"],
      ["courses", "My Courses"],
      ["resources", "Learning Resources"],
      ["library", "Digital Library"],
      ["assignments", "Assignments"],
      ["assessments", "Assessments"],
      ["results", "Results"],
      ["progress", "My Progress"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/learner/dashboard/",
      subjects: "/api/learner/subjects/",
      courses: "/api/learner/courses/",
      resources: "/api/learner/resources/",
      library: "/api/learner/resources/",
      assignments: "/api/learner/assignments/",
      assessments: "/api/learner/assessments/",
      results: "/api/learner/results/",
      progress: "/api/learner/progress/",
      profile: "/api/profile/",
    },
    copy: portalCopy.learner,
    summary: portalCopy.learner.summary,
  },
  teacher: {
    base: "/portal/teacher",
    title: portalCopy.teacher.dashboard,
    intro: portalCopy.teacher.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["classes", "My Classes"],
      ["subjects", "My Subjects"],
      ["lessons", "Lessons"],
      ["resources", "Learning Resources"],
      ["assignments", "Assignments"],
      ["assessments", "Assessments"],
      ["marking", "Marking"],
      ["progress", "Learner Progress"],
      ["reports", "Reports"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/teacher/dashboard/",
      classes: "/api/teacher/classes/",
      subjects: "/api/teacher/subjects/",
      lessons: "/api/teacher/lessons/",
      resources: "/api/teacher/resources/",
      assignments: "/api/teacher/assignments/",
      assessments: "/api/teacher/assessments/",
      marking: "/api/teacher/marking/",
      progress: "/api/teacher/progress/",
      reports: "/api/teacher/reports/",
      profile: "/api/profile/",
    },
    copy: portalCopy.teacher,
    summary: portalCopy.teacher.summary,
  },
  school_admin: {
    base: "/portal/school",
    title: portalCopy.school.dashboard,
    intro: portalCopy.school.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["learners", "Learners"],
      ["teachers", "Teachers"],
      ["classes", "Classes"],
      ["subjects", "Subjects"],
      ["enrolments", "Enrolments"],
      ["reports", "Reports"],
      ["settings", "School Settings"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/school/dashboard/",
      learners: "/api/school/learners/?role=learner",
      teachers: "/api/school/learners/?role=teacher",
      classes: "/api/school/classes/",
      subjects: "/api/school/subjects/",
      enrolments: "/api/school/enrolments/",
      profile: "/api/profile/",
    },
    copy: portalCopy.school,
  },
  admin: {
    base: "/portal/admin",
    title: portalCopy.admin.dashboard,
    intro: portalCopy.admin.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["institutions", "Institutions"],
      ["users", "Users and Roles"],
      ["curriculum", "Curriculum"],
      ["library", "Digital Library"],
      ["publications", "Publications"],
      ["content", "Learning Content"],
      ["assessments", "Assessments"],
      ["subscriptions", "Subscriptions and Access"],
      ["analytics", "Platform Analytics"],
      ["logs", "Activity Logs"],
      ["settings", "Platform Settings"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/admin/dashboard/",
      institutions: "/api/admin/institutions/",
      users: "/api/admin/users/",
      curriculum: "/api/admin/curriculum/",
      library: "/api/admin/digital-library/",
      content: "/api/admin/learning-content/",
      assessments: "/api/admin/assessments/",
      logs: "/api/admin/activity-logs/",
      profile: "/api/profile/",
    },
    copy: portalCopy.admin,
  },
  parent: {
    base: "/portal/parent",
    title: portalCopy.parent.dashboard,
    intro: portalCopy.parent.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["progress", "Learning Progress"],
      ["assignments", "Assignments"],
      ["results", "Results"],
      ["feedback", "Teacher Feedback"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/parent/dashboard/",
      profile: "/api/profile/",
    },
    copy: portalCopy.parent,
  },
};

const STATIC_ADMIN_SECTIONS = {
  publications: portalCopy.admin.publications,
  subscriptions: portalCopy.admin.subscriptions,
  analytics: portalCopy.admin.analytics,
  reports: portalCopy.admin.reports,
  settings: portalCopy.admin.settings,
};

const STATIC_SCHOOL_SECTIONS = {
  reports: portalCopy.school.reports,
  settings: portalCopy.school.settings,
};

function sectionFromLocation(pathname, base) {
  const remainder = pathname.slice(base.length).replace(/^\/+|\/+$/g, "");
  return remainder || "dashboard";
}

function normaliseRows(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}

function titleForSection(config, section) {
  if (section === "dashboard") return config.title;
  if (section === "profile") return pair(portalCopy.learner.profile, "My Profile").title;
  const entry = config.copy[section];
  if (entry) return pair(entry, section).title;
  return section.replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

function textForSection(config, section) {
  if (section === "dashboard") return config.intro;
  if (section === "profile") return pair(portalCopy.learner.profile, "My Profile").text;
  const entry = config.copy[section];
  if (entry) return pair(entry, section).text;
  return "";
}

function labelFromKey(key, labels, index = 0) {
  if (labels && labels[index]) return labels[index];
  return key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

function displayValue(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function RecordList({ rows }) {
  if (!rows.length) return null;
  const keys = Object.keys(rows[0]).filter(
    (key) => !["assignment_detail", "assessment_detail", "course_detail"].includes(key)
  );
  return (
    <div className="data-table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            {keys.map((key) => (
              <th key={key}>{labelFromKey(key)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.id || index}>
              {keys.map((key) => (
                <td key={key}>
                  {key === "status" ? (
                    <span className={`status-pill is-${String(row[key]).replace(/\s+/g, "_")}`}>
                      {displayValue(row[key])}
                    </span>
                  ) : (
                    displayValue(row[key])
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DashboardSummary({ data, labels }) {
  const entries = Object.entries(data).filter(([, value]) => typeof value === "number");
  if (!entries.length) return null;
  return (
    <div className="summary-grid">
      {entries.map(([key, value], index) => (
        <div className="summary-card" key={key}>
          <strong>{value}</strong>
          <span>{labelFromKey(key, labels, index)}</span>
        </div>
      ))}
    </div>
  );
}

function DashboardDetails({ data }) {
  const sections = [
    ["upcoming_work", "What’s Coming Up"],
    ["recent_activity", "Recent Learning Activity"],
    ["work_to_review", "Work to Review"],
    ["learners", "My Learners"],
  ];
  return (
    <>
      {sections.map(([key, heading]) =>
        Array.isArray(data[key]) && data[key].length ? (
          <section className="portal-panel" key={key}>
            <h3>{heading}</h3>
            <RecordList rows={data[key]} />
          </section>
        ) : null
      )}
      {data.detail ? <p className="notice">{data.detail}</p> : null}
      {data.access_control_message ? (
        <p className="notice">{data.access_control_message}</p>
      ) : null}
    </>
  );
}

function StaticPanel({ entry }) {
  if (!entry) return null;
  const { title, text } = pair(entry, "");
  return (
    <section className="portal-panel">
      <h2>{title}</h2>
      <p>{text}</p>
      <p className="notice">
        No records are displayed here. Manage this area through the approved KLB administration
        process.
      </p>
    </section>
  );
}

function LearnerAssignments({ rows, refresh }) {
  const [drafts, setDrafts] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);

  const submit = async (row, action) => {
    setError("");
    setBusy(`${row.id}-${action}`);
    const form = new FormData();
    form.append("action", action);
    form.append("submission_text", drafts[row.id] || "");
    const file = document.getElementById(`assignment-file-${row.id}`)?.files?.[0];
    if (file) form.append("submission_file", file);
    try {
      await api.post(`/api/learner/assignments/${row.assignment}/`, form);
      await refresh();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(null);
    }
  };

  const locked = (status) => ["submitted", "returned", "graded"].includes(status);

  return (
    <div className="submission-list">
      {error ? (
        <p className="notice is-error" role="alert">
          {error}
        </p>
      ) : null}
      {rows.map((row) => {
        const detail = row.assignment_detail || {};
        return (
          <article key={row.id}>
            <div>
              <p className="eyebrow">{detail.course_title || "Assignment"}</p>
              <h3>{detail.title || "Assignment"}</h3>
              <p>{detail.instructions}</p>
              <p>
                Due: {displayValue(detail.due_date)} · Status:{" "}
                <span className={`status-pill is-${row.status}`}>{displayValue(row.status)}</span>
              </p>
              {row.feedback ? <p><strong>Feedback:</strong> {row.feedback}</p> : null}
            </div>
            <div className="inline-form">
              <label htmlFor={`assignment-text-${row.id}`}>Your response</label>
              <textarea
                id={`assignment-text-${row.id}`}
                value={drafts[row.id] ?? row.submission_text ?? ""}
                onChange={(event) =>
                  setDrafts((prev) => ({ ...prev, [row.id]: event.target.value }))
                }
                disabled={locked(row.status)}
              />
              <label htmlFor={`assignment-file-${row.id}`}>Attachment (optional)</label>
              <input
                id={`assignment-file-${row.id}`}
                type="file"
                disabled={locked(row.status)}
              />
              <div className="portal-actions">
                <button
                  className="button button-secondary button-small"
                  type="button"
                  disabled={locked(row.status) || busy === `${row.id}-draft`}
                  onClick={() => submit(row, "draft")}
                >
                  Save Draft
                </button>
                <button
                  className="button button-primary button-small"
                  type="button"
                  disabled={locked(row.status) || busy === `${row.id}-submit`}
                  onClick={() => submit(row, "submit")}
                >
                  Submit assignment
                </button>
              </div>
              <p className="note">Check that your submission has been received.</p>
            </div>
          </article>
        );
      })}
    </div>
  );
}

function TeacherMarking({ rows, refresh }) {
  const [grades, setGrades] = useState({});
  const [feedback, setFeedback] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);

  const save = async (row, returnToLearner) => {
    setError("");
    setBusy(`${row.id}-${returnToLearner ? "return" : "save"}`);
    try {
      await api.post(`/api/teacher/marking/${row.id}/`, {
        grade: grades[row.id] ?? row.grade ?? "",
        feedback: feedback[row.id] ?? row.feedback ?? "",
        return_to_learner: returnToLearner,
      });
      await refresh();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(null);
    }
  };

  if (!rows.length) {
    return (
      <div className="empty-state">
        <h3>No submissions are waiting for marking.</h3>
      </div>
    );
  }

  return (
    <div className="submission-list">
      {error ? (
        <p className="notice is-error" role="alert">
          {error}
        </p>
      ) : null}
      {rows.map((row) => (
        <article key={row.id}>
          <div>
            <p className="eyebrow">{row.assignment_detail?.course_title || "Submission"}</p>
            <h3>{row.assignment_detail?.title || "Assignment"}</h3>
            <p>Learner: {displayValue(row.learner)}</p>
            <p>{row.submission_text}</p>
            {row.submission_file_url ? (
              <p>
                <a href={row.submission_file_url} target="_blank" rel="noreferrer">
                  Open attachment
                </a>
              </p>
            ) : null}
          </div>
          <div className="inline-form">
            <label htmlFor={`grade-${row.id}`}>Result</label>
            <input
              id={`grade-${row.id}`}
              type="number"
              step="0.01"
              value={grades[row.id] ?? row.grade ?? ""}
              onChange={(event) => setGrades((prev) => ({ ...prev, [row.id]: event.target.value }))}
            />
            <label htmlFor={`feedback-${row.id}`}>Feedback for Learner</label>
            <textarea
              id={`feedback-${row.id}`}
              value={feedback[row.id] ?? row.feedback ?? ""}
              onChange={(event) =>
                setFeedback((prev) => ({ ...prev, [row.id]: event.target.value }))
              }
            />
            <div className="portal-actions">
              <button
                className="button button-secondary button-small"
                type="button"
                disabled={busy === `${row.id}-save`}
                onClick={() => save(row, false)}
              >
                Save Assessment
              </button>
              <button
                className="button button-primary button-small"
                type="button"
                disabled={busy === `${row.id}-return`}
                onClick={() => save(row, true)}
              >
                Return to Learner
              </button>
            </div>
          </div>
        </article>
      ))}
    </div>
  );
}

function SectionView({ config, section }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const endpoint = config.endpoints[section];
  const staticEntry = STATIC_ADMIN_SECTIONS[section] || STATIC_SCHOOL_SECTIONS[section];

  useEffect(() => {
    if (!endpoint) return undefined;
    let active = true;
    setData(null);
    setError("");
    api
      .get(endpoint)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      });
    return () => {
      active = false;
    };
  }, [endpoint, refreshKey]);

  const title = titleForSection(config, section);
  const text = textForSection(config, section);
  const rows = normaliseRows(data);
  const refresh = () => setRefreshKey((value) => value + 1);

  let content;
  if (staticEntry) {
    content = <StaticPanel entry={staticEntry} />;
  } else if (error) {
    content = (
      <p className="notice is-error" role="alert">
        {error}
      </p>
    );
  } else if (!data) {
    content = <p className="notice">Loading…</p>;
  } else if (section === "dashboard") {
    content = (
      <>
        <DashboardSummary data={data} labels={config.summary} />
        <DashboardDetails data={data} />
      </>
    );
  } else if (section === "assignments" && config.base === "/portal/learner") {
    content = rows.length ? (
      <LearnerAssignments rows={rows} refresh={refresh} />
    ) : (
      <div className="empty-state">
        <h3>You have no tasks due</h3>
        <p>There are no outstanding tasks shown for your account at the moment.</p>
      </div>
    );
  } else if (section === "marking") {
    content = <TeacherMarking rows={rows} refresh={refresh} />;
  } else if (section === "results" && config.base === "/portal/learner") {
    content = rows.length ? (
      <RecordList rows={rows} />
    ) : (
      <div className="empty-state">
        <h3>{portalCopy.learner.resultsEmpty}</h3>
        <p>{portalCopy.learner.resultNote}</p>
      </div>
    );
  } else if (section === "reports" && config.base === "/portal/teacher" && data?.reports) {
    content = (
      <>
        <p className="notice">{data.detail}</p>
        <p className="caution">{data.privacy_note}</p>
      </>
    );
  } else if (rows.length) {
    content = <RecordList rows={rows} />;
  } else {
    content = (
      <div className="empty-state">
        <h3>Nothing to show</h3>
        <p>There are no records available in this section at the moment.</p>
      </div>
    );
  }

  return (
    <>
      <section className="portal-panel">
        <h2>{title}</h2>
        {text ? <p className="lead">{text}</p> : null}
      </section>
      {content}
      {section === "library" ? <p className="caution">The presence of a resource on KLB Learn does not, by itself, mean that it has been approved for every curriculum, grade or subject. Check the individual resource details.</p> : null}
      {section === "users" && config.base === "/portal/admin" ? (
        <p className="caution">Apply the principle of least privilege when assigning user roles and access.</p>
      ) : null}
    </>
  );
}

function ParentContent({ config }) {
  const [learnerId, setLearnerId] = useState(null);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const location = useLocation();
  const section = sectionFromLocation(location.pathname, config.base);

  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    const endpoint =
      section === "dashboard"
        ? config.endpoints.dashboard
        : section === "profile"
        ? config.endpoints.profile
        : learnerId
        ? `/api/parent/learners/${learnerId}/${section}/`
        : null;

    if (!endpoint) return undefined;

    api
      .get(endpoint)
      .then((result) => {
        if (!active) return;
        setData(result);
        if (section === "dashboard" && !learnerId && result.learners?.length) {
          setLearnerId(result.learners[0].id);
        }
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      });

    return () => {
      active = false;
    };
  }, [config, section, learnerId]);

  const title = titleForSection(config, section);
  const text = textForSection(config, section);
  const rows = normaliseRows(data);

  let content;
  if (error) {
    content = (
      <p className="notice is-error" role="alert">
        {error}
      </p>
    );
  } else if (!data) {
    content = <p className="notice">Loading…</p>;
  } else if (section === "dashboard") {
    content = (
      <>
        <div className="portal-panel">
          <h3>{portalCopy.parent.learnersText}</h3>
          {data.learners?.length ? (
            <div className="child-record">
              {data.learners.map((learner) => (
                <p key={learner.id}>
                  <button
                    className="text-link"
                    type="button"
                    onClick={() => setLearnerId(learner.id)}
                  >
                    {learner.name} ({learner.relationship})
                  </button>
                </p>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <h3>{portalCopy.parent.emptyLearners}</h3>
            </div>
          )}
          <p className="notice">{data.access_control_message}</p>
        </div>
        <DashboardDetails data={data} />
      </>
    );
  } else if (section !== "profile" && !learnerId) {
    content = (
      <div className="empty-state">
        <h3>{portalCopy.parent.emptyLearners}</h3>
        <p>
          <Link className="text-link" to={config.base}>
            Return to the parent dashboard
          </Link>
        </p>
      </div>
    );
  } else if (section === "results" && !rows.length) {
    content = (
      <div className="empty-state">
        <h3>{portalCopy.parent.noReleasedResults}</h3>
      </div>
    );
  } else if (rows.length) {
    content = <RecordList rows={rows} />;
  } else if (data && typeof data === "object" && Object.keys(data).length) {
    content = <RecordList rows={[data]} />;
  } else {
    content = (
      <div className="empty-state">
        <h3>Nothing to show</h3>
        <p>{portalCopy.parent.contactGuidance}</p>
      </div>
    );
  }

  return (
    <>
      <section className="portal-panel">
        <h2>{title}</h2>
        {text ? <p className="lead">{text}</p> : null}
      </section>
      {content}
      <p className="caution">{portalCopy.parent.accessMessage}</p>
    </>
  );
}

export default function Portal({ role }) {
  const config = ROLE_CONFIG[role];
  const { user, signOut } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const section = useMemo(
    () => sectionFromLocation(location.pathname, config.base),
    [config.base, location.pathname]
  );

  const onSignOut = async () => {
    await signOut();
    navigate("/signin", { replace: true });
  };

  return (
    <div className="portal-shell">
      <aside className="portal-sidebar">
        <h2>{config.title}</h2>
        <p>{user?.full_name}</p>
        <nav className="portal-nav" aria-label="Portal navigation">
          {config.nav.map(([slug, label]) => {
            const to = slug === "dashboard" ? config.base : `${config.base}/${slug}`;
            return (
              <NavLink
                key={slug}
                to={to}
                end
                className={({ isActive }) => (isActive ? "is-active" : "")}
              >
                {label}
              </NavLink>
            );
          })}
        </nav>
      </aside>

      <div className="portal-main">
        <div className="portal-topbar">
          <p className="portal-user">
            {user?.full_name} · {user?.role_label}
          </p>
          <button className="button button-secondary button-small" type="button" onClick={onSignOut}>
            Sign out
          </button>
        </div>

        {role === "parent" ? (
          <ParentContent config={config} />
        ) : (
          <SectionView config={config} section={section} />
        )}
      </div>
    </div>
  );
}

export function defaultPortalPath(role) {
  return ROLE_CONFIG[role]?.base || "/portal";
}

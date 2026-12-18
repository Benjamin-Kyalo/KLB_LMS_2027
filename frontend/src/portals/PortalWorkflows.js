import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api, download } from "../api/client";
import { EmptyState, ErrorPanel, InlineStatus, LoadingBlock, useToast } from "../components/ui/Feedback";

const PAGE_SIZE = 25;

function asRows(data) {
  if (Array.isArray(data)) return { rows: data, count: data.length, next: null, previous: null };
  if (data && Array.isArray(data.results)) {
    return { rows: data.results, count: data.count ?? data.results.length, next: data.next, previous: data.previous };
  }
  return { rows: [], count: 0, next: null, previous: null };
}

function pretty(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value).replaceAll("_", " ");
}

function humanKey(key) {
  return String(key)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function ProgressBar({ value }) {
  const number = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className="progress-track" role="meter" aria-valuenow={number} aria-valuemin="0" aria-valuemax="100" aria-label="Progress">
      <span style={{ width: `${number}%` }} />
      <small>{number}%</small>
    </div>
  );
}

export function LearnerHome({ data }) {
  const next = data?.continue_learning;
  if (!data) return null;
  return (
    <>
      {next ? (
        <section className="portal-panel continue-panel" aria-labelledby="continue-title">
          <div className="portal-page-head">
            <div>
              <p className="eyebrow">Pick up where you left off</p>
              <h2 id="continue-title">{next.title}</h2>
              <p className="muted">{next.subject_name}</p>
            </div>
            <Link className="button button-primary" to={next.next_action?.to || `/portal/learner/courses/${next.course_id}`}>
              {next.next_action?.label || "Open course"}
            </Link>
          </div>
          <ProgressBar value={next.progress} />
          <p className="muted">
            {next.completed_activities} of {next.total_activities} learning activities completed
            {next.next_action?.title ? ` · Next: ${next.next_action.title}` : ""}
          </p>
        </section>
      ) : null}
      {data.upcoming_work?.length ? (
        <section className="portal-panel">
          <div className="portal-page-head"><h2>Upcoming work</h2><p>Items with upcoming or recent due dates.</p></div>
          <ul className="timeline-list compact-list">
            {data.upcoming_work.map((item, index) => (
              <li key={`${item.title}-${index}`}>
                <strong>{item.title}</strong>
                <span>{item.kind} · {item.course}</span>
                <span className="muted">Due {item.due_date}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </>
  );
}

export function CourseDetail({ courseId }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);
  const toast = useToast();

  const load = useCallback(() => {
    setError("");
    api
      .get(`/api/learner/courses/${courseId}/`)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [courseId]);

  useEffect(() => {
    load();
  }, [load]);

  const complete = async (activityId) => {
    setBusyId(activityId);
    try {
      const result = await api.post(`/api/learner/activities/${activityId}/complete/`);
      toast.success(result.detail);
      load();
    } catch (e) {
      toast.error(e.message);
    } finally {
      setBusyId(null);
    }
  };

  if (error) return <ErrorPanel message={error} onRetry={load} />;
  if (!data) return <LoadingBlock lines={7} />;

  const { course, next_action: next } = data;
  return (
    <div className="course-detail">
      <div className="portal-page-head">
        <div>
          <p className="eyebrow">{course.subject_name || "Course"}</p>
          <h2>{course.title}</h2>
          <p>{course.description}</p>
        </div>
        {next?.to ? <Link className="button button-primary" to={next.to}>{next.label}</Link> : null}
      </div>
      <section className="portal-panel">
        <div className="section-heading"><h3>Your progress</h3><strong>{data.completed_activities}/{data.total_activities} activities</strong></div>
        <ProgressBar value={data.progress} />
      </section>
      <section className="portal-panel">
        <div className="portal-page-head"><h3>Learning materials</h3><p>Approved resources linked to this course.</p></div>
        {data.learning_materials?.length ? (
          <ul className="resource-mini-list">
            {data.learning_materials.map((item) => (
              <li key={item.id}>
                <Link to={`/learning-resources/${item.id}`}>{item.title}</Link>
                <span className="muted">{item.resource_type_label || "Resource"}</span>
              </li>
            ))}
          </ul>
        ) : <EmptyState title="No materials linked yet" message="Your teacher or administrator will publish materials here." />}
      </section>
      <section className="portal-panel">
        <div className="portal-page-head"><h3>Learning activities</h3><p>Complete each activity to build your progress.</p></div>
        {data.activities?.length ? (
          <ol className="activity-list">
            {data.activities.map((item) => (
              <li id={`activity-${item.id}`} key={item.id} className={item.completed ? "is-complete" : ""}>
                <div>
                  <strong>{item.title}</strong>
                  <p className="muted">{item.activity_type_label} · {item.instructions || "No instructions provided."}</p>
                </div>
                {item.completed ? (
                  <span className="status-pill active">Completed</span>
                ) : (
                  <button type="button" className="button button-secondary" disabled={busyId === item.id} onClick={() => complete(item.id)}>
                    {busyId === item.id ? "Saving…" : "Mark complete"}
                  </button>
                )}
              </li>
            ))}
          </ol>
        ) : <EmptyState title="No activities published" />}
      </section>
      <div className="course-detail-grid">
        <section className="portal-panel">
          <div className="portal-page-head"><h3>Assignments</h3></div>
          {data.assignments?.length ? data.assignments.map((item) => (
            <div className="mini-record" id={`assignment-${item.id}`} key={item.id}>
              <strong>{item.title}</strong>
              <span className="muted">Due {item.due_date || "not stated"}</span>
              <span className="status-pill">{pretty(item.submission_status)}</span>
              {item.grade !== null && item.grade !== undefined ? <span className="muted">Grade {item.grade}</span> : null}
            </div>
          )) : <EmptyState title="No assignments yet" />}
        </section>
        <section className="portal-panel">
          <div className="portal-page-head"><h3>Assessments</h3></div>
          {data.assessments?.length ? data.assessments.map((item) => (
            <div className="mini-record" id={`assessment-${item.id}`} key={item.id}>
              <strong>{item.title}</strong>
              <span className="muted">Due {item.due_date || "not stated"}</span>
              <span className="status-pill">{pretty(item.attempt_status)}</span>
              {item.score !== null && item.score !== undefined ? <span className="muted">Score {item.score}</span> : null}
            </div>
          )) : <EmptyState title="No assessments yet" />}
        </section>
      </div>
    </div>
  );
}

export function MarkingQueue({ rows = [], refresh }) {
  const [status, setStatus] = useState("submitted");
  const [course, setCourse] = useState("");
  const [search, setSearch] = useState("");
  const [list, setList] = useState(rows);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState([]);
  const [form, setForm] = useState({ grade: "", feedback: "" });
  const [templates, setTemplates] = useState([]);
  const [templateName, setTemplateName] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const courses = useMemo(() => {
    const map = new Map();
    rows.forEach((row) => {
      const detail = row.assignment_detail || {};
      if (detail.course_title) map.set(detail.course, detail.course_title);
    });
    return Array.from(map, ([id, title]) => ({ id, title }));
  }, [rows]);

  const load = useCallback(() => {
    setLoading(true);
    setError("");
    api
      .get("/api/teacher/marking/", { status, course, search })
      .then((data) => {
        setList(Array.isArray(data) ? data : data.results || []);
        setIndex(0);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [status, course, search]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    api.get("/api/teacher/feedback-templates/").then(setTemplates).catch(() => {});
  }, []);

  const current = list[index];
  useEffect(() => {
    setForm({
      grade: current?.grade_draft ?? current?.grade ?? "",
      feedback: current?.feedback_draft ?? current?.feedback ?? "",
    });
  }, [current?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const save = async (draft) => {
    if (!current) return;
    setBusy(true);
    try {
      const result = await api.post(`/api/teacher/marking/${current.id}/`, {
        draft,
        grade: form.grade,
        feedback: form.feedback,
        return_to_learner: !draft && status === "graded",
      });
      toast.success(result.detail);
      load();
      refresh?.();
    } catch (e) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  };

  const bulk = async (action) => {
    if (!selected.length) {
      toast.error("Select at least one submission first.");
      return;
    }
    setBusy(true);
    try {
      const result = await api.post("/api/teacher/marking/bulk/", {
        ids: selected,
        action,
        grade: form.grade || null,
        feedback: form.feedback,
      });
      toast.success(result.detail);
      setSelected([]);
      load();
      refresh?.();
    } catch (e) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  };

  const addTemplate = async () => {
    if (!templateName.trim() || !form.feedback.trim()) {
      toast.error("Enter a title and some feedback text first.");
      return;
    }
    try {
      const created = await api.post("/api/teacher/feedback-templates/", {
        title: templateName.trim(),
        text: form.feedback.trim(),
      });
      setTemplates((items) => [...items, created]);
      setTemplateName("");
      toast.success("Reusable comment saved.");
    } catch (e) {
      toast.error(e.message);
    }
  };

  const toggle = (id) => setSelected((items) => (items.includes(id) ? items.filter((value) => value !== id) : [...items, id]));

  return (
    <div className="marking-workspace">
      <section className="portal-panel">
        <div className="portal-page-head"><h2>Marking queue</h2><p>Review submissions, save drafts and finalise feedback.</p></div>
        <div className="filter-grid marking-filters">
          <label>Status
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="submitted">Submitted</option>
              <option value="in_progress">In progress</option>
              <option value="graded">Graded</option>
              <option value="returned">Returned</option>
              <option value="all">All</option>
            </select>
          </label>
          <label>Course
            <select value={course} onChange={(e) => setCourse(e.target.value)}>
              <option value="">All courses</option>
              {courses.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
            </select>
          </label>
          <label>Search<input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Learner or assignment" /></label>
        </div>
        <div className="bulk-toolbar">
          <span className="muted">{selected.length} selected</span>
          <button type="button" className="button button-secondary" disabled={busy || !selected.length} onClick={() => bulk("draft")}>Save drafts</button>
          <button type="button" className="button button-secondary" disabled={busy || !selected.length} onClick={() => bulk("grade")}>Finalise grades</button>
          <button type="button" className="button button-secondary" disabled={busy || !selected.length} onClick={() => bulk("return")}>Return to learners</button>
        </div>
        {error ? <ErrorPanel message={error} onRetry={load} /> : null}
        {loading ? <LoadingBlock lines={4} /> : null}
        {!loading && !error && !list.length ? <EmptyState title="Nothing in this queue" message="Adjust the filters to see other submissions." /> : null}
        {!loading && list.length ? (
          <>
            <div className="queue-list">
              {list.map((row, position) => (
                <label key={row.id} className={`queue-item ${position === index ? "is-current" : ""}`}>
                  <input type="checkbox" checked={selected.includes(row.id)} onChange={() => toggle(row.id)} />
                  <button type="button" onClick={() => setIndex(position)}>
                    <strong>{row.learner_name}</strong>
                    <span>{row.assignment_detail?.title || "Assignment"}</span>
                    <small className="status-pill">{pretty(row.status)}</small>
                  </button>
                </label>
              ))}
            </div>
            <div className="queue-nav">
              <button type="button" className="button button-secondary" disabled={index === 0} onClick={() => setIndex((value) => value - 1)}>Previous</button>
              <span>{index + 1} of {list.length}</span>
              <button type="button" className="button button-secondary" disabled={index >= list.length - 1} onClick={() => setIndex((value) => value + 1)}>Next</button>
            </div>
          </>
        ) : null}
      </section>

      {current ? (
        <section className="portal-panel marking-editor">
          <div className="portal-page-head">
            <div>
              <p className="eyebrow">{current.assignment_detail?.course_title || "Assignment"}</p>
              <h3>{current.assignment_detail?.title || "Submission"}</h3>
              <p className="muted">{current.learner_name} · Submitted {current.submitted_at ? new Date(current.submitted_at).toLocaleString() : "not recorded"}</p>
            </div>
          </div>
          {current.submission_text ? <div className="submission-text"><p className="eyebrow">Learner response</p><p>{current.submission_text}</p></div> : null}
          {current.submission_file_url ? <p><a href={current.submission_file_url} target="_blank" rel="noreferrer">Open submitted file</a></p> : null}
          <div className="account-form">
            <label>Grade (maximum {current.assignment_detail?.max_marks ?? "—"})
              <input type="number" min="0" max={current.assignment_detail?.max_marks || undefined} value={form.grade} onChange={(e) => setForm((f) => ({ ...f, grade: e.target.value }))} />
            </label>
            <label>Feedback
              <textarea rows="5" value={form.feedback} onChange={(e) => setForm((f) => ({ ...f, feedback: e.target.value }))} />
            </label>
            <div className="actions">
              <button type="button" className="button button-secondary" disabled={busy} onClick={() => save(true)}>Save draft</button>
              <button type="button" className="button button-primary" disabled={busy} onClick={() => save(false)}>Save and finalise</button>
            </div>
            {current.draft_saved_at ? <InlineStatus tone="warning" message={`Draft saved ${new Date(current.draft_saved_at).toLocaleString()}. The learner cannot see it yet.`} /> : null}
          </div>
          <div className="reusable-comments">
            <p className="eyebrow">Reusable comments</p>
            <div className="actions">
              {templates.map((item) => (
                <button key={item.id} type="button" className="chip" onClick={() => setForm((f) => ({ ...f, feedback: item.text }))}>{item.title}</button>
              ))}
            </div>
            <div className="actions">
              <input value={templateName} onChange={(e) => setTemplateName(e.target.value)} placeholder="Name this comment" aria-label="Reusable comment title" />
              <button type="button" className="button button-secondary" onClick={addTemplate}>Save current feedback as reusable comment</button>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}

export function ParentTimeline({ learnerId }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(() => {
    setError("");
    api.get(`/api/parent/learners/${learnerId}/timeline/`).then(setData).catch((e) => setError(e.message));
  }, [learnerId]);
  useEffect(() => { load(); }, [load]);
  if (error) return <ErrorPanel message={error} onRetry={load} />;
  if (!data) return <LoadingBlock lines={5} />;
  return (
    <section className="portal-panel">
      <div className="portal-page-head"><h2>Learning timeline</h2><p>Authorised updates for this learner. Access is limited to your active link.</p></div>
      {data.length ? (
        <ul className="timeline-list">
          {data.map((item, index) => (
            <li key={`${item.kind}-${item.id || index}`}>
              <strong>{item.title}</strong>
              <span>{pretty(item.kind)} · {item.date ? new Date(item.date).toLocaleDateString() : "Date not recorded"}</span>
              {item.detail ? <p>{item.detail}</p> : null}
            </li>
          ))}
        </ul>
      ) : <EmptyState title="No activity yet" message="Updates will appear once work has been submitted or results are released." />}
    </section>
  );
}

export function SchoolWorkflow() {
  const [assignments, setAssignments] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [classes, setClasses] = useState([]);
  const [learners, setLearners] = useState([]);
  const [progress, setProgress] = useState(null);
  const [form, setForm] = useState({ teacher: "", course: "" });
  const [enrolment, setEnrolment] = useState({ learner: "", course: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const load = useCallback(() => {
    setLoading(true);
    setError("");
    Promise.all([
      api.get("/api/school/teaching-assignments/"),
      api.get("/api/school/teachers/"),
      api.get("/api/school/classes/"),
      api.get("/api/school/learners/"),
      api.get("/api/school/progress/"),
    ])
      .then(([a, t, c, l, p]) => {
        setAssignments(asRows(a).rows);
        setTeachers(asRows(t).rows);
        setClasses(asRows(c).rows);
        setLearners(asRows(l).rows);
        setProgress(p);
        setForm((f) => ({ ...f, teacher: f.teacher || t[0]?.id || "", course: f.course || c[0]?.id || "" }));
        setEnrolment((e) => ({ ...e, learner: e.learner || l[0]?.id || "", course: e.course || c[0]?.id || "" }));
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const assign = async (event) => {
    event.preventDefault();
    setBusy(true);
    try {
      const result = await api.post("/api/school/teaching-assignments/", form);
      toast.success(`Teacher assigned to class (record ${result.id}).`);
      setForm({ teacher: "", course: "" });
      load();
    } catch (e) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  };

  const enrol = async (event) => {
    event.preventDefault();
    setBusy(true);
    try {
      const result = await api.post("/api/school/enrolments/", enrolment);
      toast.success(`Learner enrolled in class (record ${result.id}).`);
      load();
    } catch (e) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <LoadingBlock lines={6} />;
  if (error) return <ErrorPanel message={error} onRetry={load} />;

  return (
    <div className="school-workflow">
      <div className="course-detail-grid">
        <section className="portal-panel">
          <div className="portal-page-head"><h2>Assign a teacher</h2><p>Link a teacher account to a class in your institution.</p></div>
          <form className="account-form" onSubmit={assign}>
            <label>Teacher<select value={form.teacher} onChange={(e) => setForm((f) => ({ ...f, teacher: e.target.value }))} required>
              <option value="">Select teacher</option>
              {teachers.map((item) => <option key={item.id} value={item.id}>{item.full_name} · {item.email}</option>)}
            </select></label>
            <label>Class<select value={form.course} onChange={(e) => setForm((f) => ({ ...f, course: e.target.value }))} required>
              <option value="">Select class</option>
              {classes.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
            </select></label>
            <button type="submit" className="button button-primary" disabled={busy}>Assign teacher</button>
          </form>
        </section>
        <section className="portal-panel">
          <div className="portal-page-head"><h2>Enrol a learner</h2><p>Add a learner to one of your institution's classes.</p></div>
          <form className="account-form" onSubmit={enrol}>
            <label>Learner<select value={enrolment.learner} onChange={(e) => setEnrolment((f) => ({ ...f, learner: e.target.value }))} required>
              <option value="">Select learner</option>
              {learners.map((item) => <option key={item.id} value={item.id}>{item.full_name} · {item.email}</option>)}
            </select></label>
            <label>Class<select value={enrolment.course} onChange={(e) => setEnrolment((f) => ({ ...f, course: e.target.value }))} required>
              <option value="">Select class</option>
              {classes.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
            </select></label>
            <button type="submit" className="button button-primary" disabled={busy}>Enrol learner</button>
          </form>
        </section>
      </div>
      <section className="portal-panel">
        <div className="portal-page-head"><h2>Teacher assignments</h2><p>Current teaching assignments for your institution.</p></div>
        {assignments.length ? (
          <div className="table-wrap"><table className="data-table"><thead><tr><th>Teacher</th><th>Class</th><th>Status</th><th>Assigned</th></tr></thead><tbody>
            {assignments.map((item) => (
              <tr key={item.id}>
                <td>{item.teacher_name}<small className="muted">{item.teacher_email}</small></td>
                <td>{item.course_title}</td>
                <td><span className="status-pill">{item.is_active ? "Active" : "Inactive"}</span></td>
                <td>{item.assigned_at ? new Date(item.assigned_at).toLocaleDateString() : "—"}</td>
              </tr>
            ))}
          </tbody></table></div>
        ) : <EmptyState title="No teacher assignments yet" message="Use the form above to assign a teacher to a class." />}
      </section>
      <section className="portal-panel">
        <div className="portal-page-head"><h2>Learner progress</h2><p>Progress across enrolled classes.</p></div>
        {progress?.results?.length ? (
          <div className="table-wrap"><table className="data-table"><thead><tr><th>Learner</th><th>Classes</th><th>Activities</th><th>Assignments</th><th>Progress</th></tr></thead><tbody>
            {progress.results.map((item) => (
              <tr key={item.id || item.learner_id}>
                <td>{item.learner_name || item.full_name}</td>
                <td>{pretty(item.courses ?? item.enrolments)}</td>
                <td>{pretty(item.activities_completed)} / {pretty(item.total_activities)}</td>
                <td>{pretty(item.submissions ?? item.assignments_submitted)}</td>
                <td><ProgressBar value={item.progress_percentage ?? item.progress} /></td>
              </tr>
            ))}
          </tbody></table></div>
        ) : <EmptyState title="No learner progress to show" />}
      </section>
    </div>
  );
}

export function CurriculumTree() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [open, setOpen] = useState({});
  const toast = useToast();
  const load = useCallback(() => {
    setError("");
    api.get("/api/admin/curriculum-tree/").then(setData).catch((e) => setError(e.message));
  }, []);
  useEffect(() => { load(); }, [load]);

  const remove = async (endpoint, id, label) => {
    if (!window.confirm(`Delete ${label}? Check the impact warning before continuing.`)) return;
    try {
      const impact = await api.get(`${endpoint}${id}/`);
      const total = impact.data?.impact?.total_related ?? impact.impact?.total_related ?? 0;
      if (total > 0 && !window.confirm(`${total} related record(s) will be affected. Continue?`)) return;
      await api.delete(`${endpoint}${id}/`);
      toast.success(`${label} deleted.`);
      load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  if (error) return <ErrorPanel message={error} onRetry={load} />;
  if (!data) return <LoadingBlock lines={6} />;
  const items = data.results || [];

  return (
    <section className="portal-panel curriculum-tree">
      <div className="portal-page-head">
        <h2>Curriculum tree</h2>
        <p>Subjects, courses, learning content, assignments and assessments. Deleting a node shows related-record impact before confirmation.</p>
      </div>
      {items.length ? items.map((subject) => {
        const isOpen = open[subject.id];
        return (
          <article className="tree-node" key={subject.id}>
            <button type="button" className="tree-node-head" aria-expanded={Boolean(isOpen)} onClick={() => setOpen((s) => ({ ...s, [subject.id]: !s[subject.id] }))}>
              <span aria-hidden="true">{isOpen ? "▾" : "▸"}</span>
              <strong>{subject.name}</strong>
              <span className="muted">{subject.code} · {subject.grade || "No grade"}</span>
              <span className="muted">{subject.counts.courses} courses · {subject.counts.resources} resources</span>
            </button>
            {isOpen ? (
              <div className="tree-node-body">
                <div className="tree-actions">
                  <Link className="text-link" to="/portal/admin/curriculum?focus=subjects">Edit subjects in the table below</Link>
                  <button type="button" className="text-link danger-link" onClick={() => remove("/api/admin/curriculum/", subject.id, subject.name)}>Delete subject</button>
                </div>
                {subject.resources?.length ? (
                  <ul className="tree-list">
                    {subject.resources.map((item) => (
                      <li key={`r-${item.id}`}>
                        <span className="status-pill">{item.is_published ? "Published" : "Draft"}</span>
                        {item.title} <span className="muted">· resource</span>
                        <button type="button" className="text-link danger-link" onClick={() => remove("/api/admin/digital-library/", item.id, item.title)}>Delete</button>
                      </li>
                    ))}
                  </ul>
                ) : null}
                {subject.courses?.length ? subject.courses.map((course) => (
                  <div className="tree-course" key={course.id}>
                    <div className="tree-course-head">
                      <strong>{course.title}</strong>
                      <span className="status-pill">{course.is_published ? "Published" : "Draft"}</span>
                      <button type="button" className="text-link danger-link" onClick={() => remove("/api/admin/courses/", course.id, course.title)}>Delete course</button>
                    </div>
                    <ul className="tree-list">
                      {course.activities.map((item) => (
                        <li key={`a-${item.id}`}>{item.title} <span className="muted">· activity</span>
                          <button type="button" className="text-link danger-link" onClick={() => remove("/api/admin/learning-content/", item.id, item.title)}>Delete</button>
                        </li>
                      ))}
                      {course.assignments.map((item) => (
                        <li key={`as-${item.id}`}>{item.title} <span className="muted">· assignment · due {item.due_date}</span>
                          <button type="button" className="text-link danger-link" onClick={() => remove("/api/admin/assignments/", item.id, item.title)}>Delete</button>
                        </li>
                      ))}
                      {course.assessments.map((item) => (
                        <li key={`ae-${item.id}`}>{item.title} <span className="muted">· assessment · due {item.due_date}</span>
                          <button type="button" className="text-link danger-link" onClick={() => remove("/api/admin/assessments/", item.id, item.title)}>Delete</button>
                        </li>
                      ))}
                      {!course.activities.length && !course.assignments.length && !course.assessments.length ? <li className="muted">No course content yet.</li> : null}
                    </ul>
                  </div>
                )) : <p className="muted">No courses in this subject yet.</p>}
              </div>
            ) : null}
          </article>
        );
      }) : <EmptyState title="No curriculum records yet" message="Add a subject to begin building the curriculum tree." />}
    </section>
  );
}

export function ServerDataTable({
  endpoint,
  resource,
  onEdit,
  onDelete,
  refreshKey = 0,
  entity = "",
  archivable = false,
  audit = false,
}) {
  const toast = useToast();
  const [rows, setRows] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [ordering, setOrdering] = useState("");
  const [searchDraft, setSearchDraft] = useState("");
  const [search, setSearch] = useState("");
  const [extra, setExtra] = useState({});
  const [archived, setArchived] = useState("0");
  const [selected, setSelected] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState([]);
  const [saveName, setSaveName] = useState("");
  const [showSave, setShowSave] = useState(false);
  const [expanded, setExpanded] = useState(null);
  const [reload, setReload] = useState(0);
  const columns = resource?.list?.length ? resource.list : [];

  const params = useMemo(() => {
    const query = { search, page, page_size: PAGE_SIZE };
    if (ordering) query.ordering = ordering;
    if (archivable) query.archived = archived;
    Object.entries(extra).forEach(([key, value]) => {
      if (value) query[key] = value;
    });
    return query;
  }, [search, page, ordering, archivable, archived, extra]);

  const queryString = useMemo(() => {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") searchParams.set(key, String(value));
    });
    return searchParams.toString();
  }, [params]);

  const load = useCallback(() => {
    setLoading(true);
    setError("");
    api
      .get(endpoint, params)
      .then((data) => {
        const result = asRows(data);
        setRows(result.rows);
        setCount(result.count);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [endpoint, queryString]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    load();
  }, [load, refreshKey, reload]);

  useEffect(() => {
    if (!entity) return;
    api.get("/api/saved-filters/", { entity }).then(setSaved).catch(() => {});
  }, [entity, reload]);

  const applySaved = (item) => {
    try {
      const parsed = JSON.parse(item.query || "{}");
      setSearch(parsed.search || "");
      setSearchDraft(parsed.search || "");
      setOrdering(parsed.ordering || "");
      setExtra(parsed.extra || {});
      if (archivable) setArchived(parsed.archived || "0");
      setPage(1);
      toast.info(`Applied saved filter: ${item.name}.`);
    } catch (e) {
      toast.error("This saved filter cannot be read.");
    }
  };

  const saveFilter = async () => {
    if (!saveName.trim()) {
      toast.error("Give this filter a name first.");
      return;
    }
    try {
      await api.post("/api/saved-filters/", {
        entity,
        name: saveName.trim(),
        query: JSON.stringify({ search, ordering, extra, archived }),
      });
      setSaveName("");
      setShowSave(false);
      setReload((n) => n + 1);
      toast.success("Filter saved to your account.");
    } catch (e) {
      toast.error(e.message);
    }
  };

  const removeFilter = async (id) => {
    try {
      await api.delete(`/api/saved-filters/${id}/`);
      setReload((n) => n + 1);
      toast.success("Saved filter removed.");
    } catch (e) {
      toast.error(e.message);
    }
  };

  const sort = (key) => {
    setOrdering((current) => (current === key ? `-${key}` : key));
    setPage(1);
  };

  const bulkAction = async (action) => {
    if (!selected.length) {
      toast.error("Select at least one record first.");
      return;
    }
    let confirmed = true;
    if (action === "delete") {
      try {
        const impact = await api.get(`${endpoint}${selected[0]}/`);
        const counts = impact?.impact || {};
        const total = counts.total_related || 0;
        confirmed = window.confirm(
          total > 0
            ? `Delete ${selected.length} record(s)? The first record has ${total} related item(s). This cannot be undone.`
            : `Delete ${selected.length} record(s)? This cannot be undone.`
        );
      } catch (e) {
        confirmed = window.confirm(`Delete ${selected.length} record(s)? This cannot be undone.`);
      }
    }
    if (!confirmed) return;
    try {
      const result = await api.post(`/api/admin/bulk/${entity}/`, { ids: selected, action });
      toast.success(result.detail);
      setSelected([]);
      setReload((n) => n + 1);
    } catch (e) {
      toast.error(e.message);
    }
  };

  const exportCsv = async () => {
    try {
      await download(`${endpoint}?export=csv&${queryString}`, `klb-${entity || "table"}.csv`);
      toast.success("CSV export downloaded.");
    } catch (e) {
      toast.error(e.message);
    }
  };

  const deleteOne = async (row) => {
    let confirmed = true;
    try {
      const impact = await api.get(`${endpoint}${row.id}/`);
      const total = impact?.impact?.total_related || 0;
      confirmed = window.confirm(
        archivable
          ? `Archive this record? It can be restored later.${total ? ` ${total} related item(s) exist.` : ""}`
          : `Delete this record?${total ? ` ${total} related item(s) will be affected.` : ""} This cannot be undone.`
      );
    } catch (e) {
      confirmed = window.confirm(archivable ? "Archive this record? It can be restored later." : "Delete this record? This cannot be undone.");
    }
    if (!confirmed) return;
    if (onDelete) {
      await onDelete(row, () => setReload((n) => n + 1));
    } else {
      await bulkAction(archivable ? "archive" : "delete");
    }
  };

  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));
  const toggle = (id) => setSelected((items) => (items.includes(id) ? items.filter((v) => v !== id) : [...items, id]));

  return (
    <div className="server-table">
      <div className="table-toolbar">
        <form
          className="table-search"
          onSubmit={(event) => {
            event.preventDefault();
            setSearch(searchDraft);
            setPage(1);
          }}
        >
          <label className="sr-only" htmlFor={`table-search-${entity}`}>Search {resource?.label || "records"}</label>
          <input id={`table-search-${entity}`} type="search" value={searchDraft} onChange={(e) => setSearchDraft(e.target.value)} placeholder={`Search ${resource?.label || "records"}…`} />
          <button type="submit" className="button button-secondary">Search</button>
        </form>
        <div className="actions">
          {archivable ? (
            <label>Show
              <select value={archived} onChange={(e) => { setArchived(e.target.value); setPage(1); }}>
                <option value="0">Active records</option>
                <option value="1">Archived records</option>
              </select>
            </label>
          ) : null}
          <button type="button" className="button button-secondary" onClick={() => setShowSave((value) => !value)}>Save filter</button>
          <button type="button" className="button button-secondary" onClick={exportCsv}>Export CSV</button>
        </div>
      </div>
      {showSave ? (
        <div className="saved-filter-form">
          <label>Filter name<input value={saveName} onChange={(e) => setSaveName(e.target.value)} placeholder="For example: Submitted this week" /></label>
          <button type="button" className="button button-primary" onClick={saveFilter}>Save</button>
        </div>
      ) : null}
      {saved.length ? (
        <div className="saved-filter-list">
          <span className="eyebrow">Saved filters</span>
          {saved.map((item) => (
            <span className="saved-filter-chip" key={item.id}>
              <button type="button" className="text-link" onClick={() => applySaved(item)}>{item.name}</button>
              <button type="button" className="icon-button" aria-label={`Remove ${item.name}`} onClick={() => removeFilter(item.id)}>×</button>
            </span>
          ))}
        </div>
      ) : null}
      {audit ? (
        <div className="filter-grid audit-filters">
          <label>Actor ID<input value={extra.actor || ""} onChange={(e) => setExtra((f) => ({ ...f, actor: e.target.value }))} /></label>
          <label>Action<input value={extra.action || ""} onChange={(e) => setExtra((f) => ({ ...f, action: e.target.value }))} /></label>
          <label>Entity<input value={extra.entity_type || ""} onChange={(e) => setExtra((f) => ({ ...f, entity_type: e.target.value }))} /></label>
          <label>From<input type="date" value={extra.start || ""} onChange={(e) => setExtra((f) => ({ ...f, start: e.target.value }))} /></label>
          <label>To<input type="date" value={extra.end || ""} onChange={(e) => setExtra((f) => ({ ...f, end: e.target.value }))} /></label>
        </div>
      ) : null}
      <div className="bulk-toolbar">
        <span className="muted">{selected.length} selected · {count} record(s)</span>
        {archivable ? (
          archived === "1" ? (
            <button type="button" className="button button-secondary" disabled={!selected.length} onClick={() => bulkAction("restore")}>Restore selected</button>
          ) : (
            <button type="button" className="button button-secondary" disabled={!selected.length} onClick={() => bulkAction("archive")}>Archive selected</button>
          )
        ) : (
          <button type="button" className="button button-secondary danger-link" disabled={!selected.length} onClick={() => bulkAction("delete")}>Delete selected</button>
        )}
      </div>
      {error ? <ErrorPanel message={error} onRetry={() => setReload((n) => n + 1)} /> : null}
      {loading ? <LoadingBlock label="Loading records…" lines={5} /> : null}
      {!loading && !error && !rows.length ? <EmptyState title="No records found" message="Adjust your filters or add a new record." /> : null}
      {!loading && rows.length ? (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col" className="checkbox-col"><input type="checkbox" aria-label="Select all rows on this page" checked={selected.length > 0 && rows.every((row) => selected.includes(row.id))} onChange={(e) => setSelected(e.target.checked ? rows.map((row) => row.id) : [])} /></th>
                {columns.map((key) => (
                  <th scope="col" key={key}>
                    <button type="button" className="sort-button" onClick={() => sort(key)}>{humanKey(key)} {ordering === key ? "↑" : ordering === `-${key}` ? "↓" : ""}</button>
                  </th>
                ))}
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <React.Fragment key={row.id}>
                  <tr>
                    <td className="checkbox-col"><input type="checkbox" aria-label={`Select record ${row.id}`} checked={selected.includes(row.id)} onChange={() => toggle(row.id)} /></td>
                    {columns.map((key) => <td key={key}>{pretty(row[key])}</td>)}
                    <td className="table-actions">
                      {audit ? <button type="button" className="text-link" onClick={() => setExpanded(expanded === row.id ? null : row.id)}>Changes</button> : null}
                      {archivable && row.is_archived ? (
                        <button type="button" className="text-link" onClick={async () => {
                          try {
                            const result = await api.post(`${endpoint}${row.id}/restore/`);
                            toast.success(result.detail);
                            setReload((n) => n + 1);
                          } catch (e) { toast.error(e.message); }
                        }}>Restore</button>
                      ) : null}
                      {resource?.allowEdit !== false && onEdit && !(archivable && row.is_archived) ? (
                        <button type="button" className="text-link" onClick={() => onEdit(row)}>Edit</button>
                      ) : null}
                      {onDelete ? <button type="button" className="text-link danger-link" onClick={() => deleteOne(row)}>{archivable ? "Archive" : "Delete"}</button> : null}
                    </td>
                  </tr>
                  {audit && expanded === row.id ? (
                    <tr className="audit-diff-row"><td colSpan={columns.length + 2}>
                      <div className="audit-diff">
                        <div><strong>Actor</strong><p>{row.actor_name || "System"} {row.actor_email ? `· ${row.actor_email}` : ""}</p></div>
                        <div><strong>Before</strong><pre>{JSON.stringify(row.before || {}, null, 2)}</pre></div>
                        <div><strong>After</strong><pre>{JSON.stringify(row.after || {}, null, 2)}</pre></div>
                        <div><strong>Details</strong><pre>{JSON.stringify(row.details || {}, null, 2)}</pre></div>
                        <p className="muted">IP {row.ip_address || "not recorded"} · {row.created_at ? new Date(row.created_at).toLocaleString() : ""}</p>
                      </div>
                    </td></tr>
                  ) : null}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {!loading && rows.length ? (
        <div className="pagination">
          <button type="button" className="button button-secondary" disabled={page <= 1} onClick={() => setPage((n) => n - 1)}>Previous</button>
          <span>Page {page} of {totalPages}</span>
          <button type="button" className="button button-secondary" disabled={page >= totalPages} onClick={() => setPage((n) => n + 1)}>Next</button>
        </div>
      ) : null}
    </div>
  );
}

export function AdminDashboardControls({ data, period, setPeriod }) {
  const change = (field, value) => setPeriod((current) => ({ ...current, [field]: value }));
  return (
    <>
      <section className="portal-panel dashboard-filter-panel">
        <form className="filter-grid" onSubmit={(e) => e.preventDefault()}>
          <label>From<input type="date" value={period.start} onChange={(e) => change("start", e.target.value)} /></label>
          <label>To<input type="date" value={period.end} onChange={(e) => change("end", e.target.value)} /></label>
          <button type="button" className="button button-secondary" onClick={() => setPeriod({ start: "", end: "" })}>Reset to default</button>
          <button type="button" className="button button-secondary" onClick={async () => {
            try {
              const params = new URLSearchParams(period);
              await download(`/api/admin/dashboard/export/?${params.toString()}`, `klb-dashboard-${period.start || "start"}-${period.end || "end"}.csv`);
            } catch (e) {
              window.dispatchEvent(new CustomEvent("klb:toast", { detail: { tone: "error", message: e.message } }));
            }
          }}>Export activity CSV</button>
        </form>
        {data?.period ? <p className="muted">Showing {data.period.start} to {data.period.end}</p> : null}
      </section>
      {data?.activity_trend?.length ? (
        <section className="portal-panel">
          <div className="portal-page-head"><h3>Activity trend</h3><p>Select a bar to view the matching audit log entries.</p></div>
          <div className="trend-chart">
            {data.activity_trend.map((item) => (
              <Link className="trend-bar" key={item.date} to={`/portal/admin/logs?start=${item.date}&end=${item.date}`} title={`${item.label}: ${item.count} event(s)`}>
                <span style={{ height: `${Math.max(4, Math.min(100, item.count * 10))}%` }} />
                <small>{item.label}</small>
              </Link>
            ))}
          </div>
        </section>
      ) : null}
    </>
  );
}

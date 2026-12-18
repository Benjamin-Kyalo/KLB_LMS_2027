import React, { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";
import { EmptyState, ErrorPanel, LoadingBlock, useToast } from "../components/ui/Feedback";
import { api } from "../api/client";
import { resources } from "../data/copy";

const FILTER_KEYS = ["search", "level", "grade", "subject", "topic", "resource_type", "language"];
const emptyFilters = FILTER_KEYS.reduce((acc, key) => ({ ...acc, [key]: "" }), {});

function fromParams(params) {
  const next = { ...emptyFilters };
  FILTER_KEYS.forEach((key) => {
    next[key] = params.get(key) || "";
  });
  return next;
}

function levelLabel(value) {
  const labels = {
    pre_primary: "Pre-Primary",
    primary: "Primary",
    junior_school: "Junior School",
    senior_school: "Senior School",
    tvet: "TVET",
  };
  return labels[value] || value || "Not stated";
}

export default function LearningResources() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const applied = useMemo(() => fromParams(params), [params]);
  const [draft, setDraft] = useState(applied);
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadToken, setReloadToken] = useState(0);

  useEffect(() => {
    setDraft(applied);
  }, [params]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const query = {};
    FILTER_KEYS.forEach((key) => {
      if (applied[key]) query[key] = applied[key];
    });
    api
      .get("/api/public/resources/", query)
      .then((data) => {
        if (!active) return;
        const list = Array.isArray(data) ? data : data.results || [];
        setRows(list);
      })
      .catch((requestError) => {
        if (!active) return;
        setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [applied, reloadToken]);

  const update = (field) => (event) => setDraft((prev) => ({ ...prev, [field]: event.target.value }));

  const submit = (event) => {
    event.preventDefault();
    const next = new URLSearchParams();
    FILTER_KEYS.forEach((key) => {
      if (draft[key]) next.set(key, draft[key]);
    });
    const qs = next.toString();
    setParams(next, { replace: false });
    if (window.location.search !== (qs ? `?${qs}` : "")) {
      // React Router updates the URL; no full reload required.
    }
    toast.info("Filters applied. You can share or bookmark this page URL.");
  };

  const clear = () => {
    setDraft(emptyFilters);
    setParams(new URLSearchParams(), { replace: true });
  };

  const activeFilterCount = FILTER_KEYS.filter((key) => applied[key]).length;

  return (
    <>
      <PageIntro title={resources.title} text={resources.heading} />
      <section className="section">
        <div className="container narrow">
          <p className="lead">{resources.intro}</p>
          <form className="filter-form" onSubmit={submit}>
            <label>
              {resources.searchLabel}
              <input
                type="search"
                placeholder={resources.searchPlaceholder}
                value={draft.search}
                onChange={update("search")}
              />
            </label>
            <fieldset>
              <legend>{resources.filterLabel}</legend>
              <div className="filter-grid">
                <label>
                  Learning level
                  <select value={draft.level} onChange={update("level")}>
                    <option value="">All levels</option>
                    <option value="pre_primary">Pre-Primary</option>
                    <option value="primary">Primary</option>
                    <option value="junior_school">Junior School</option>
                    <option value="senior_school">Senior School</option>
                    <option value="tvet">TVET</option>
                  </select>
                </label>
                <label>Grade or course<input value={draft.grade} onChange={update("grade")} /></label>
                <label>Subject<input value={draft.subject} onChange={update("subject")} /></label>
                <label>Topic<input value={draft.topic} onChange={update("topic")} /></label>
                <label>
                  Resource type
                  <select value={draft.resource_type} onChange={update("resource_type")}>
                    <option value="">All types</option>
                    <option value="textbook">Textbooks and course materials</option>
                    <option value="ebook">E-books</option>
                    <option value="interactive">Interactive materials</option>
                    <option value="revision">Revision materials</option>
                    <option value="reader">Readers</option>
                  </select>
                </label>
                <label>Language<input value={draft.language} onChange={update("language")} /></label>
              </div>
            </fieldset>
            <div className="actions">
              <button className="button button-primary" type="submit">{resources.searchButton}</button>
              <button className="button button-secondary" type="button" onClick={clear}>Clear filters</button>
            </div>
          </form>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container">
          <h2>{resources.typesHeading}</h2>
          <div className="type-list">
            {resources.types.map((item) => (
              <article key={item.title}>
                <h3>{item.title}</h3>
                <p>{item.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="section-heading">
            <h2>Available resources</h2>
            {activeFilterCount ? <p className="muted">{activeFilterCount} filter(s) applied</p> : null}
          </div>
          {loading ? <LoadingBlock label="Loading learning resources..." lines={5} /> : null}
          {error ? <ErrorPanel message={error} onRetry={() => setReloadToken((n) => n + 1)} /> : null}
          {!loading && !error && rows.length === 0 ? (
            <EmptyState
              title={rows.length === 0 && activeFilterCount === 0 ? resources.noResourcesYet : resources.noResultsHeading}
              message={activeFilterCount ? resources.noResultsText : ""}
              action={activeFilterCount ? <button className="button button-secondary" type="button" onClick={clear}>Clear filters</button> : null}
            />
          ) : null}
          {!loading && !error && rows.length > 0 ? (
            <div className="resource-list">
              {rows.map((item) => (
                <article className="resource-item" key={item.id}>
                  <div>
                    <p className="eyebrow">{item.resource_type_label || "Resource"}</p>
                    <h3>{item.title}</h3>
                    <p>{item.description}</p>
                    <p className="muted">{levelLabel(item.level)} ? {item.subject_name || "Subject not stated"}</p>
                  </div>
                  <button
                    className="button button-secondary"
                    type="button"
                    onClick={() => navigate(`/learning-resources/${item.id}`)}
                  >
                    {resources.openButton}
                  </button>
                </article>
              ))}
            </div>
          ) : null}
          {rows.length > 0 && !loading ? <p className="caution">{resources.caution}</p> : null}
        </div>
      </section>
    </>
  );
}

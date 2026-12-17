import React, { useEffect, useMemo, useState } from "react";
import PageIntro from "../components/common/PageIntro";
import { api } from "../api/client";
import { resources } from "../data/copy";

const emptyFilters = {
  search: "",
  level: "",
  grade: "",
  subject: "",
  topic: "",
  resource_type: "",
  language: "",
};

export default function LearningResources() {
  const [allResources, setAllResources] = useState([]);
  const [filters, setFilters] = useState(emptyFilters);
  const [applied, setApplied] = useState(emptyFilters);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get("/api/public/resources/")
      .then((data) => {
        const rows = Array.isArray(data) ? data : data.results || [];
        if (active) setAllResources(rows);
      })
      .catch(() => {
        if (active) setError("We could not reach the server. Check your connection and try again.");
      });
    return () => {
      active = false;
    };
  }, []);

  const results = useMemo(() => {
    return allResources.filter((item) => {
      const searchText = `${item.title} ${item.description || ""} ${item.topic || ""}`.toLowerCase();
      return (
        (!applied.search || searchText.includes(applied.search.toLowerCase())) &&
        (!applied.level || item.level === applied.level) &&
        (!applied.grade || (item.level || "").includes(applied.grade.toLowerCase())) &&
        (!applied.subject || String(item.subject_name || "").toLowerCase().includes(applied.subject.toLowerCase())) &&
        (!applied.topic || (item.topic || "").toLowerCase().includes(applied.topic.toLowerCase())) &&
        (!applied.resource_type || item.resource_type === applied.resource_type) &&
        (!applied.language || (item.language || "").toLowerCase().includes(applied.language.toLowerCase()))
      );
    });
  }, [allResources, applied]);

  const update = (field) => (event) => setFilters((prev) => ({ ...prev, [field]: event.target.value }));
  const submit = (event) => {
    event.preventDefault();
    setApplied(filters);
    setSelected(null);
  };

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
                value={filters.search}
                onChange={update("search")}
              />
            </label>
            <fieldset>
              <legend>{resources.filterLabel}</legend>
              <div className="filter-grid">
                <label>
                  Learning level
                  <select value={filters.level} onChange={update("level")}>
                    <option value="">All levels</option>
                    <option value="pre_primary">Pre-Primary</option>
                    <option value="primary">Primary</option>
                    <option value="junior_school">Junior School</option>
                    <option value="senior_school">Senior School</option>
                    <option value="tvet">TVET</option>
                  </select>
                </label>
                <label>
                  Grade or course
                  <input value={filters.grade} onChange={update("grade")} />
                </label>
                <label>
                  Subject
                  <input value={filters.subject} onChange={update("subject")} />
                </label>
                <label>
                  Topic
                  <input value={filters.topic} onChange={update("topic")} />
                </label>
                <label>
                  Resource type
                  <select value={filters.resource_type} onChange={update("resource_type")}>
                    <option value="">All types</option>
                    <option value="textbook">Textbooks and course materials</option>
                    <option value="ebook">E-books</option>
                    <option value="interactive">Interactive materials</option>
                    <option value="revision">Revision materials</option>
                    <option value="reader">Readers</option>
                  </select>
                </label>
                <label>
                  Language
                  <input value={filters.language} onChange={update("language")} />
                </label>
              </div>
            </fieldset>
            <button className="button button-primary" type="submit">
              {resources.searchButton}
            </button>
            <button
              className="button button-secondary"
              type="button"
              onClick={() => {
                setFilters(emptyFilters);
                setApplied(emptyFilters);
                setSelected(null);
              }}
            >
              Clear filters
            </button>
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
          {error ? <p className="notice" role="alert">{error}</p> : null}
          {selected ? (
            <article className="detail-card">
              <button className="text-link" type="button" onClick={() => setSelected(null)}>
                ← {resources.backButton}
              </button>
              <h2>{resources.detailHeading}</h2>
              <h3>{selected.title}</h3>
              <p>{resources.detailText}</p>
              <dl className="detail-list">
                <div><dt>Resource type</dt><dd>{selected.resource_type_label}</dd></div>
                <div><dt>Learning level</dt><dd>{selected.level || "Not stated"}</dd></div>
                <div><dt>Subject</dt><dd>{selected.subject_name || "Not stated"}</dd></div>
                <div><dt>Format</dt><dd>{selected.format || "Not stated"}</dd></div>
                <div><dt>Author or publisher</dt><dd>{selected.author_or_publisher || "Not stated"}</dd></div>
                <div><dt>Access conditions</dt><dd>{selected.access_conditions || "Check the resource record."}</dd></div>
              </dl>
              <h4>{resources.approvalLabel}</h4>
              <p>{resources.approvalText}</p>
              {selected.approval_information ? <p>{selected.approval_information}</p> : null}
              <p className="caution">{resources.caution}</p>
            </article>
          ) : (
            <>
              <h2>Available resources</h2>
              {results.length === 0 ? (
                <div className="empty-state">
                  <h3>{allResources.length === 0 ? resources.noResourcesYet : resources.noResultsHeading}</h3>
                  <p>{allResources.length === 0 ? "" : resources.noResultsText}</p>
                </div>
              ) : (
                <div className="resource-list">
                  {results.map((item) => (
                    <article className="resource-item" key={item.id}>
                      <div>
                        <p className="eyebrow">{item.resource_type_label}</p>
                        <h3>{item.title}</h3>
                        <p>{item.description}</p>
                      </div>
                      <button className="button button-secondary" type="button" onClick={() => setSelected(item)}>
                        {resources.openButton}
                      </button>
                    </article>
                  ))}
                </div>
              )}
              <p className="caution">{resources.caution}</p>
            </>
          )}
        </div>
      </section>
    </>
  );
}

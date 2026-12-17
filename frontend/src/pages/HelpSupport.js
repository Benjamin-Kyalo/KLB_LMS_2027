import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";
import { contact, help } from "../data/copy";

export default function HelpSupport() {
  const [query, setQuery] = useState("");

  const matches = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return help.faqs;
    return help.faqs.filter(
      (faq) =>
        faq.question.toLowerCase().includes(term) || faq.answer.toLowerCase().includes(term)
    );
  }, [query]);

  return (
    <>
      <PageIntro title={help.title} eyebrow={help.heading} text={help.text} />
      <section className="section">
        <div className="container">
          <form className="filter-form" onSubmit={(event) => event.preventDefault()}>
            <label>
              {help.searchPlaceholder}
              <input
                type="search"
                placeholder={help.searchPlaceholder}
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
            </label>
          </form>

          <h2 style={{ marginTop: "2rem" }}>Help topics</h2>
          <div className="benefit-list">
            {help.categories.map((category) => (
              <article key={category.title}>
                <h3>{category.title}</h3>
                <p>{category.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container narrow">
          <h2>Frequently asked questions</h2>
          {matches.length === 0 ? (
            <div className="empty-state">
              <h3>No help topics found</h3>
              <p>Try a different search term or contact your school or institution.</p>
            </div>
          ) : (
            <div className="faq-list">
              {matches.map((faq) => (
                <details key={faq.question}>
                  <summary>{faq.question}</summary>
                  <p>{faq.answer}</p>
                </details>
              ))}
            </div>
          )}
          <p className="caution">{help.caution}</p>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <h2>{contact.title}</h2>
          <p>{contact.accountSupport}</p>
          <p>
            <Link className="text-link" to="/contact">
              View KLB contact details <span aria-hidden="true">→</span>
            </Link>
          </p>
        </div>
      </section>
    </>
  );
}

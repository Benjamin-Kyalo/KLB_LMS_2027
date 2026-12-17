import React from "react";
import { Link } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";
import { tvet } from "../data/copy";

export default function ForTVET() {
  return (
    <>
      <PageIntro title={tvet.title} eyebrow={tvet.heading} text={tvet.text} />
      <section className="section">
        <div className="container">
          <div className="button-row">
            <Link className="button button-primary" to="/contact">
              {tvet.cta}
            </Link>
          </div>

          <h2>{tvet.sectionHeading}</h2>
          <p className="lead">{tvet.sectionText}</p>
          <div className="benefit-list">
            {tvet.features.map((feature) => (
              <article key={feature.title}>
                <h3>{feature.title}</h3>
                <p>{feature.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container narrow">
          <p className="eyebrow">{tvet.importantLabel}</p>
          <p className="caution">{tvet.importantText}</p>
        </div>
      </section>

      <section className="section closing-cta">
        <div className="container">
          <h2>{tvet.closingHeading}</h2>
          <p>{tvet.closingText}</p>
          <Link className="button button-primary" to="/contact">
            {tvet.closingButton}
          </Link>
        </div>
      </section>
    </>
  );
}

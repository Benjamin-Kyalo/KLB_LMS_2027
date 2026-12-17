import React from "react";
import { Link } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";
import ScrollReveal from "../components/common/ScrollReveal";
import { teachers } from "../data/copy";

export default function ForTeachers() {
  return (
    <>
      <PageIntro title={teachers.title} eyebrow={teachers.heading} text={teachers.text} />
      <section className="section">
        <div className="container">
          <div className="button-row">
            <Link className="button button-primary" to="/signin">
              {teachers.cta}
            </Link>
          </div>

          <ScrollReveal className="prose-block">
            <h2>{teachers.sectionHeading}</h2>
            <p className="lead">{teachers.sectionText}</p>
          </ScrollReveal>

          <div className="audience-grid">
            {teachers.features.map((feature) => (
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
          <h2>{teachers.feedbackHeading}</h2>
          <p>{teachers.feedbackText}</p>
        </div>
      </section>

      <section className="section closing-cta">
        <div className="container">
          <h2>{teachers.closingHeading}</h2>
          <p>{teachers.closingText}</p>
          <Link className="button button-primary" to="/signin">
            {teachers.closingButton}
          </Link>
        </div>
      </section>
    </>
  );
}

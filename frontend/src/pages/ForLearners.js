import React from "react";
import { Link } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";
import ScrollReveal from "../components/common/ScrollReveal";
import { learners } from "../data/copy";

export default function ForLearners() {
  return (
    <>
      <PageIntro title={learners.title} eyebrow={learners.heading} text={learners.text} />
      <section className="section">
        <div className="container">
          <div className="button-row">
            <Link className="button button-primary" to="/signin">
              {learners.cta}
            </Link>
          </div>

          <h2>{learners.stepsHeading}</h2>
          <ol className="steps">
            {learners.steps.map((step, index) => (
              <ScrollReveal as="li" key={step.title}>
                <span className="step-number" aria-hidden="true">
                  {index + 1}
                </span>
                <h3>{step.title}</h3>
                <p>{step.text}</p>
              </ScrollReveal>
            ))}
          </ol>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container two-column">
          <div>
            <h2>{learners.helpHeading}</h2>
            <p>{learners.helpText}</p>
          </div>
          <div className="aside-card">
            <p className="aside-label">Account help</p>
            <p>
              For school or course access, contact your teacher or school administrator first.
            </p>
          </div>
        </div>
      </section>

      <section className="section closing-cta">
        <div className="container">
          <Link className="button button-primary" to="/signin">
            {learners.closingButton}
          </Link>
        </div>
      </section>
    </>
  );
}

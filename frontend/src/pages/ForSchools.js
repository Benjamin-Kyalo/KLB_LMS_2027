import React from "react";
import { Link } from "react-router-dom";
import ContentFigure from "../components/common/ContentFigure";
import PageIntro from "../components/common/PageIntro";
import ScrollReveal from "../components/common/ScrollReveal";
import { schools } from "../data/copy";

export default function ForSchools() {
  return (
    <>
      <PageIntro title={schools.title} eyebrow={schools.heading} text={schools.text} />
      <section className="section">
        <div className="container">
          <div className="button-row">
            <Link className="button button-primary" to="/contact">
              {schools.cta}
            </Link>
          </div>

          <ScrollReveal className="prose-block">
            <h2>{schools.supportHeading}</h2>
            <p className="lead">{schools.supportText}</p>
          </ScrollReveal>

          <div className="benefit-list">
            {schools.benefits.map((benefit, index) => (
              <article key={benefit.title}>
                <p className="eyebrow">0{index + 1}</p>
                <h3>{benefit.title}</h3>
                <p>{benefit.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container two-column">
          <div>
            <h2>{schools.arrangementsHeading}</h2>
            <p>{schools.arrangementsText}</p>
          </div>
          <ContentFigure
            src="/assets/images/menengai-high-school.jpg"
            alt="Learners in a school setting"
            caption="School learners."
            width={1024}
            height={683}
          />
        </div>
      </section>

      <section className="section closing-cta">
        <div className="container">
          <h2>{schools.closingHeading}</h2>
          <p>{schools.closingText}</p>
          <Link className="button button-primary" to="/contact">
            {schools.closingButton}
          </Link>
        </div>
      </section>
    </>
  );
}

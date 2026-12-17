import React from "react";
import { Link } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";
import { parents } from "../data/copy";

export default function ForParents() {
  return (
    <>
      <PageIntro title={parents.title} eyebrow={parents.heading} text={parents.text} />
      <section className="section">
        <div className="container">
          <div className="button-row">
            <Link className="button button-primary" to="/signin">
              {parents.cta}
            </Link>
          </div>

          <h2>{parents.sectionHeading}</h2>
          <p className="lead">{parents.sectionText}</p>
          <div className="benefit-list">
            {parents.features.map((feature) => {
              const [title, text] = feature.split(". ");
              return (
                <article key={title}>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container narrow">
          <h2>{parents.privacyHeading}</h2>
          <p>{parents.privacyText}</p>
          <p className="caution">
            Parent visibility must not be enabled automatically for adult learners. KLB must
            confirm role rules and the lawful basis for each access scenario before publication
            and implementation.
          </p>
        </div>
      </section>

      <section className="section closing-cta">
        <div className="container">
          <Link className="button button-primary" to="/signin">
            {parents.closingButton}
          </Link>
        </div>
      </section>
    </>
  );
}

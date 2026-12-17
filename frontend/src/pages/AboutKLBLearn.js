import React from "react";
import PageIntro from "../components/common/PageIntro";
import ScrollReveal from "../components/common/ScrollReveal";
import { about } from "../data/copy";

export default function AboutKLBLearn() {
  return (
    <>
      <PageIntro title={about.title} text={about.introHeading} />
      <section className="section">
        <div className="container narrow">
          <p className="lead">{about.introText}</p>
          {about.sections.map((section) => (
            <ScrollReveal className="prose-block" key={section.heading}>
              <h2>{section.heading}</h2>
              <p>{section.text}</p>
            </ScrollReveal>
          ))}
        </div>
      </section>
      <section className="section section-tint">
        <div className="container">
          <h2>Institutional statements</h2>
          <dl className="statement-list">
            <div>
              <dt>KLB vision</dt>
              <dd>{about.vision}</dd>
            </div>
            <div>
              <dt>KLB mission</dt>
              <dd>{about.mission}</dd>
            </div>
            <div>
              <dt>KLB core values</dt>
              <dd>{about.values}</dd>
            </div>
          </dl>
          <p className="note">{about.closing}</p>
        </div>
      </section>
    </>
  );
}

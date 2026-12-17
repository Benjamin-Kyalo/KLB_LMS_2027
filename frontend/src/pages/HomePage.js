import React from "react";
import { Link } from "react-router-dom";
import ScrollReveal from "../components/common/ScrollReveal";
import { home } from "../data/copy";

export default function HomePage() {
  return (
    <>
      <section className="hero">
        <div className="container hero-grid">
          <div>
            <p className="eyebrow">{home.eyebrow}</p>
            <h1>{home.heading}</h1>
            <p className="hero-text">{home.supporting}</p>
            <div className="button-row">
              <Link className="button button-primary" to="/signin">
                {home.primaryCta}
              </Link>
              <Link className="button button-secondary" to="/learning-resources">
                {home.secondaryCta}
              </Link>
            </div>
          </div>
          <div className="hero-panel" aria-hidden="true">
            <p className="hero-panel-label">KLB Learn</p>
            <p className="hero-panel-line">Resources</p>
            <p className="hero-panel-line">Activities</p>
            <p className="hero-panel-line">Progress</p>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <ScrollReveal>
            <h2>{home.introHeading}</h2>
            <p className="lead">{home.introText}</p>
          </ScrollReveal>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container">
          <h2>{home.introHeading}</h2>
          <div className="feature-list">
            {home.features.map((feature) => (
              <ScrollReveal className="feature-row" key={feature.title}>
                <div>
                  <h3>{feature.title}</h3>
                  <p>{feature.text}</p>
                </div>
                <Link className="text-link" to={feature.to}>
                  {feature.link} <span aria-hidden="true">→</span>
                </Link>
              </ScrollReveal>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <h2>{home.howHeading}</h2>
          <ol className="steps">
            {home.steps.map((step, index) => (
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
        <div className="container">
          <h2>{home.audienceHeading}</h2>
          <div className="audience-grid">
            {home.audience.map((item) => (
              <article className="audience-item" key={item.title}>
                <h3>{item.title}</h3>
                <p>{item.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container two-column">
          <div>
            <h2>{home.klbHeading}</h2>
            <p>{home.klbText}</p>
            <Link className="text-link" to="/about">
              {home.klbLink} <span aria-hidden="true">→</span>
            </Link>
          </div>
          <div className="aside-card">
            <p className="aside-label">Kenya Literature Bureau</p>
            <p>Transforming lives through publishing and printing solutions.</p>
          </div>
        </div>
      </section>

      <section className="section section-tint">
        <div className="container">
          <h2>Questions people ask</h2>
          <div className="faq-list">
            {home.faqs.map((faq) => (
              <details key={faq.question}>
                <summary>{faq.question}</summary>
                <p>{faq.answer}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <section className="section closing-cta">
        <div className="container">
          <h2>{home.closingHeading}</h2>
          <p>{home.closingText}</p>
          <Link className="button button-primary" to="/signin">
            Sign In
          </Link>
        </div>
      </section>
    </>
  );
}

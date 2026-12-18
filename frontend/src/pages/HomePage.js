import React from "react";
import { Link } from "react-router-dom";
import ContentFigure from "../components/common/ContentFigure";
import ScrollReveal from "../components/common/ScrollReveal";
import { home } from "../data/copy";
import { useSiteSettings } from "../context/SiteSettingsContext";

export default function HomePage() {
  const { settings } = useSiteSettings();
  return (
    <>
      <section className="hero">
        <div className="container hero-grid">
          <div className="hero-copy">
            <p className="eyebrow">{home.eyebrow}</p>
            <h1>{settings.home_heading || home.heading}</h1>
            <p className="hero-text">{settings.home_supporting || home.supporting}</p>
            <div className="button-row">
              <Link className="button button-primary" to="/signin">
                {settings.home_primary_cta || home.primaryCta}
              </Link>
              <Link className="button button-secondary" to="/learning-resources">
                {settings.home_secondary_cta || home.secondaryCta}
              </Link>
            </div>
            <div className="hero-proof" aria-label="KLB Learn experience">
              <span><strong>Learn</strong><small>Resources and activities</small></span>
              <span><strong>Practise</strong><small>Assignments and assessments</small></span>
              <span><strong>Progress</strong><small>Feedback and learning records</small></span>
            </div>
          </div>
          <div className="hero-media">
            <div className="hero-media-accent" aria-hidden="true" />
            <ContentFigure
              className="hero-figure"
              src={settings.hero_image_url || "/assets/images/menengai-high-school.jpg"}
              alt={settings.hero_image_url ? `${settings.organization_name} learning community` : "Learners at Menengai High School"}
              caption=""
              width={1024}
              height={683}
              loading="eager"
            />
            <div className="hero-float hero-float-resource">
              <span className="hero-float-icon" aria-hidden="true">K</span>
              <div><strong>Learning resources</strong><small>Organised by subject</small></div>
            </div>
            <div className="hero-float hero-float-progress">
              <span className="hero-float-icon" aria-hidden="true">✓</span>
              <div><strong>Track progress</strong><small>Feedback and activities</small></div>
            </div>
          </div>
        </div>
      </section>

      {settings.promotions?.length ? (
        <section className="public-promotions" aria-label="Featured learning updates">
          <div className="container promotion-grid">
            {settings.promotions.map((promotion) => (
              <article className="promotion-card" key={promotion.id}>
                {promotion.image_url ? (
                  <img src={promotion.image_url} alt="" loading="lazy" />
                ) : null}
                <div>
                  <h2>{promotion.title}</h2>
                  {promotion.subtitle ? <p>{promotion.subtitle}</p> : null}
                  {promotion.link ? (
                    <Link className="text-link" to={promotion.link}>
                      {promotion.link_label || "View details"}
                    </Link>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      <section className="learning-capabilities" aria-label="KLB Learn capabilities">
        <div className="container capability-grid">
          {[
            ["01", "Curated resources", "Organised learning content by level, subject and topic."],
            ["02", "Role-based workspaces", "Purpose-built journeys for learners, teachers and parents."],
            ["03", "Assessment and feedback", "Assignments, marking and progress visible in one place."],
            ["04", "Institutional control", "Govern users, records and publishing through authorised roles."],
          ].map(([number, title, text]) => (
            <article className="capability-item" key={number}>
              <span>{number}</span>
              <div><h3>{title}</h3><p>{text}</p></div>
            </article>
          ))}
        </div>
      </section>

      <section className="learning-categories" aria-labelledby="learning-categories-title">
        <div className="container">
          <div className="category-heading">
            <div>
              <p className="eyebrow">Explore KLB Learn</p>
              <h2 id="learning-categories-title">Find the right learning area</h2>
            </div>
            <Link className="text-link" to="/learning-resources">Browse all resources <span aria-hidden="true">→</span></Link>
          </div>
          <div className="category-grid">
            {[
              ["01", "Learning resources", "Textbooks, e-books and approved digital materials", "/learning-resources"],
              ["02", "Learner workspace", "Courses, activities, assignments and progress", "/for-learners"],
              ["03", "Teacher workspace", "Lessons, marking and learner support", "/for-teachers"],
              ["04", "School & TVET", "Institutional access and structured learning", "/for-schools"],
            ].map(([number, title, text, to]) => (
              <Link className="category-card" to={to} key={number}>
                <span className="category-number">{number}</span>
                <h3>{title}</h3>
                <p>{text}</p>
                <span className="category-arrow" aria-hidden="true">→</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-tint learning-platform">
        <div className="container">
          <div className="section-heading-major">
            <p className="eyebrow">Learning without scattered tools</p>
            <h2>{home.introHeading}</h2>
            <p className="lead">{home.introText}</p>
          </div>
          <div className="feature-card-grid">
            {home.features.map((feature) => (
              <ScrollReveal className="feature-card" key={feature.title}>
                <span className="feature-card-index" aria-hidden="true">KLB</span>
                <h3>{feature.title}</h3>
                <p>{feature.text}</p>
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
          <ContentFigure
            src="/assets/images/klb-printing-press.jpg"
            alt="Printing press at Kenya Literature Bureau"
            caption="Kenya Literature Bureau printing press."
            width={1280}
            height={853}
          />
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

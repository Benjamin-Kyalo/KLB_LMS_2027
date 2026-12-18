import React from "react";

export default function PageIntro({ title, text, eyebrow }) {
  return (
    <section className="page-intro" aria-labelledby="page-intro-title">
      {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
      <h1 id="page-intro-title">{title}</h1>
      {text ? <p className="page-intro-text">{text}</p> : null}
    </section>
  );
}

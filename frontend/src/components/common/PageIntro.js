import React from "react";

export default function PageIntro({ title, text, eyebrow }) {
  return (
    <div className="page-intro">
      {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
      <h1>{title}</h1>
      {text ? <p className="page-intro-text">{text}</p> : null}
    </div>
  );
}

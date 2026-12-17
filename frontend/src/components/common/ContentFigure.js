import React from "react";

export default function ContentFigure({ src, alt, caption, width, height, className = "", loading = "lazy" }) {
  return (
    <figure className={`content-figure ${className}`.trim()}>
      <img src={src} alt={alt} width={width} height={height} loading={loading} decoding="async" />
      {caption ? <figcaption>{caption}</figcaption> : null}
    </figure>
  );
}

import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";
import { ErrorPanel, LoadingBlock } from "../components/ui/Feedback";
import { api } from "../api/client";
import { resources } from "../data/copy";

export default function ResourceDetail() {
  const { id } = useParams();
  const [resource, setResource] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api
      .get(`/api/public/resources/${id}/`)
      .then((data) => {
        if (active) setResource(data);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  return (
    <>
      <PageIntro title={resource?.title || "Resource details"} text={resources.detailText} />
      <section className="section">
        <div className="container narrow">
          <p><Link className="text-link" to="/learning-resources">← Back to learning resources</Link></p>
          {loading ? <LoadingBlock label="Loading resource details…" lines={6} /> : null}
          {error ? <ErrorPanel title="Resource unavailable" message={error} /> : null}
          {resource ? (
            <article className="detail-card">
              <p className="eyebrow">{resource.resource_type_label || "Resource"}</p>
              <h2>{resource.title}</h2>
              {resource.description ? <p>{resource.description}</p> : null}
              <dl className="detail-list">
                <div><dt>Resource type</dt><dd>{resource.resource_type_label || "Not stated"}</dd></div>
                <div><dt>Learning level</dt><dd>{resource.level_label || resource.level || "Not stated"}</dd></div>
                <div><dt>Subject</dt><dd>{resource.subject_name || "Not stated"}</dd></div>
                <div><dt>Topic</dt><dd>{resource.topic || "Not stated"}</dd></div>
                <div><dt>Language</dt><dd>{resource.language || "Not stated"}</dd></div>
                <div><dt>Format</dt><dd>{resource.format || "Not stated"}</dd></div>
                <div><dt>Author or publisher</dt><dd>{resource.author_or_publisher || "Not stated"}</dd></div>
                <div><dt>Access conditions</dt><dd>{resource.access_conditions || "Check the resource record."}</dd></div>
              </dl>
              <h3>{resources.approvalLabel}</h3>
              <p>{resources.approvalText}</p>
              {resource.approval_information ? <p>{resource.approval_information}</p> : null}
              <p className="notice">This page shows the available record details and approval information. Open or download actions are shown only where an approved delivery method is configured.</p>
              <p className="caution">{resources.caution}</p>
            </article>
          ) : null}
        </div>
      </section>
    </>
  );
}

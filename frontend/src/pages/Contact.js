import React from "react";
import PageIntro from "../components/common/PageIntro";
import { contact } from "../data/copy";

export default function Contact() {
  return (
    <>
      <PageIntro title={contact.title} eyebrow={contact.heading} text={contact.intro} />
      <section className="section">
        <div className="container narrow">
          <dl className="detail-list">
            <div>
              <dt>{contact.addressLabel}</dt>
              <dd>{contact.address}</dd>
            </div>
            <div>
              <dt>Postal address</dt>
              <dd>{contact.postal}</dd>
            </div>
            <div>
              <dt>Telephone</dt>
              <dd>
                <a href="tel:+254203541196">{contact.telephone}</a>
              </dd>
            </div>
            <div>
              <dt>Mobile</dt>
              <dd>
                <a href="tel:+254711318188">{contact.mobile}</a>
              </dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>
                <a href={`mailto:${contact.email}`}>{contact.email}</a>
              </dd>
            </div>
            <div>
              <dt>Website</dt>
              <dd>
                <a href={contact.website} rel="noreferrer" target="_blank">
                  {contact.website}
                </a>
              </dd>
            </div>
          </dl>
          <p className="notice">{contact.accountSupport}</p>
        </div>
      </section>
    </>
  );
}

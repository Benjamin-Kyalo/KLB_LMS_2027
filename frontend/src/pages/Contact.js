import React, { useState } from "react";
import PageIntro from "../components/common/PageIntro";
import { contact } from "../data/copy";
import { api } from "../api/client";

export default function Contact() {
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    topic: "general",
    message: "",
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState("");

  const change = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const submit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    setErrors({});
    setSuccess("");
    try {
      const data = await api.post("/api/contact/", form);
      setSuccess(data.detail);
      setForm({ name: "", email: "", phone: "", topic: "general", message: "" });
    } catch (error) {
      if (error.data && typeof error.data === "object") setErrors(error.data);
      else setErrors({ form: [error.message] });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <PageIntro title={contact.title} eyebrow={contact.heading} text={contact.intro} />
      <section className="section contact-section">
        <div className="container contact-grid">
          <aside className="contact-intro-card">
            <p className="eyebrow">Get the right help</p>
            <h2>Who should you contact?</h2>
            <div className="contact-routes">
              <article>
                <span>01</span>
                <div><h3>Platform access</h3><p>Contact your school, teacher or institution administrator.</p></div>
              </article>
              <article>
                <span>02</span>
                <div><h3>Publications</h3><p>Contact KLB for information about books, resources or services.</p></div>
              </article>
              <article>
                <span>03</span>
                <div><h3>Technical support</h3><p>Use your account-support channel and share only the minimum necessary details.</p></div>
              </article>
            </div>
          </aside>

          <div className="contact-details">
            <form className="contact-card contact-form" onSubmit={submit} noValidate>
              <span className="contact-card-label">Send a message</span>
              <h2>Contact KLB</h2>
              {success ? <p className="notice is-success" role="status">{success}</p> : null}
              {errors.form ? <p className="notice is-error" role="alert">{errors.form.join(" ")}</p> : null}
              <div className="contact-form-grid">
                <label>
                  Full name
                  <input name="name" value={form.name} onChange={change} autoComplete="name" required />
                  {errors.name ? <span className="field-error">{errors.name.join(" ")}</span> : null}
                </label>
                <label>
                  Email address
                  <input name="email" type="email" value={form.email} onChange={change} autoComplete="email" required />
                  {errors.email ? <span className="field-error">{errors.email.join(" ")}</span> : null}
                </label>
                <label>
                  Phone number
                  <input name="phone" value={form.phone} onChange={change} autoComplete="tel" />
                </label>
                <label>
                  Topic
                  <select name="topic" value={form.topic} onChange={change}>
                    <option value="general">General enquiry</option>
                    <option value="account">Platform access</option>
                    <option value="publication">Publication or resource</option>
                    <option value="support">Technical support</option>
                  </select>
                </label>
                <label className="contact-form-full">
                  Message
                  <textarea name="message" value={form.message} onChange={change} rows={5} required />
                  {errors.message ? <span className="field-error">{errors.message.join(" ")}</span> : null}
                </label>
              </div>
              <button className="button button-primary" type="submit" disabled={submitting}>
                {submitting ? "Sending..." : "Send message"}
              </button>
            </form>

            <div className="contact-card contact-card-featured">
              <span className="contact-card-label">Email</span>
              <h2>General enquiries</h2>
              <a className="contact-primary-link" href={`mailto:${contact.email}`}>{contact.email}</a>
              <p>For publications, public services and general Kenya Literature Bureau enquiries.</p>
              <a className="button button-primary" href={`mailto:${contact.email}`}>Send an email</a>
            </div>

            <div className="contact-card-grid">
              <article className="contact-card">
                <span className="contact-card-label">Call</span>
                <h3>Telephone</h3>
                <a href="tel:+254203541196">{contact.telephone}</a>
                <p>Available for general KLB enquiries.</p>
              </article>
              <article className="contact-card">
                <span className="contact-card-label">Mobile</span>
                <h3>Direct line</h3>
                <a href="tel:+254711318188">{contact.mobile}</a>
                <p>Mobile number for KLB public enquiries.</p>
              </article>
              <article className="contact-card contact-card-wide">
                <span className="contact-card-label">Visit</span>
                <h3>{contact.addressLabel}</h3>
                <p className="contact-address">{contact.address}</p>
                <p className="contact-postal"><strong>Postal:</strong> {contact.postal}</p>
                <a className="text-link" href={contact.website} target="_blank" rel="noreferrer">Visit klb.co.ke <span aria-hidden="true">→</span></a>
              </article>
            </div>
          </div>
        </div>
        <div className="container">
          <p className="contact-support-note">{contact.accountSupport}</p>
        </div>
      </section>
    </>
  );
}

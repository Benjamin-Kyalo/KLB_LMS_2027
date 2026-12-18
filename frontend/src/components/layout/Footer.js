import React from "react";
import { Link } from "react-router-dom";
import { useSiteSettings } from "../../context/SiteSettingsContext";

const catalogueLinks = [
  { to: "/learning-resources", label: "Learning resources" },
  { to: "/for-learners", label: "For learners" },
  { to: "/for-teachers", label: "For teachers" },
  { to: "/for-schools", label: "For schools" },
  { to: "/for-parents", label: "For parents" },
  { to: "/for-tvet", label: "For TVET" },
];

const institutionLinks = [
  { to: "/about", label: "About KLB Learn" },
  { to: "/help-support", label: "Help and support" },
  { to: "/contact", label: "Contact KLB" },
  { to: "/signin", label: "Sign in" },
];

export default function Footer() {
  const { settings } = useSiteSettings();
  const year = new Date().getFullYear();
  const email = settings.support_email || "customercare@klb.co.ke";
  const phone = settings.support_phone || "";

  return (
    <footer className="site-footer" aria-label="Site footer">
      <div className="footer-cta-band">
        <div className="container footer-cta-inner">
          <div>
            <p className="footer-kicker">Kenya Literature Bureau</p>
            <h2 className="footer-cta-title">Learning resources and support in one trusted place.</h2>
            <p className="footer-cta-text">KLB Learn supports learners, teachers, schools, parents and training institutions with digital learning resources and course activities.</p>
          </div>
          <div className="footer-cta-actions">
            <Link className="button button-primary" to="/learning-resources">Explore resources</Link>
            <Link className="button button-secondary footer-cta-secondary" to="/contact">Contact KLB</Link>
          </div>
        </div>
      </div>

      <div className="container footer-main">
        <div className="footer-brand-block">
          <Link to="/" className="footer-brand-link" aria-label="KLB Learn home">
            <img className="footer-logo" src={settings.logo_url || "/assets/brand/klb-logo-full.png"} alt={settings.organization_name || "Kenya Literature Bureau"} />
            <div>
              <p className="footer-brand-name">{settings.brand_name || "KLB Learn"}</p>
              <p className="footer-brand-sub">Digital learning platform</p>
            </div>
          </Link>
          <p className="footer-about">{settings.footer_intro || "A digital learning platform from Kenya Literature Bureau PLC, bringing educational content and learning activities into one online environment."}</p>
          <div className="footer-contact-list">
            {email ? <a className="footer-contact-item" href={`mailto:${email}`}><span className="footer-contact-label">Email</span><span>{email}</span></a> : null}
            {phone ? <a className="footer-contact-item" href={`tel:${phone.replace(/\s/g, "")}`}><span className="footer-contact-label">Phone</span><span>{phone}</span></a> : null}
            <p className="footer-contact-item"><span className="footer-contact-label">Office</span><span>{settings.organization_name || "Kenya Literature Bureau PLC"}, Nairobi, Kenya</span></p>
          </div>
        </div>

        <nav className="footer-nav-col" aria-label="Catalogue links">
          <h2 className="footer-heading">Learning catalogue</h2>
          <ul className="footer-links">
            {catalogueLinks.map((item) => (
              <li key={item.to}><Link to={item.to}>{item.label}</Link></li>
            ))}
          </ul>
        </nav>

        <nav className="footer-nav-col" aria-label="Institution links">
          <h2 className="footer-heading">Institution</h2>
          <ul className="footer-links">
            {institutionLinks.map((item) => (
              <li key={item.to}><Link to={item.to}>{item.label}</Link></li>
            ))}
          </ul>
        </nav>

        <div className="footer-nav-col">
          <h2 className="footer-heading">Access and support</h2>
          <p className="footer-support-text">{settings.footer_institutional || "Access is provided through school, institution or KLB administrator arrangements. Use your approved account details to sign in."}</p>
          <div className="footer-note">
            <p className="footer-note-title">Need help?</p>
            <p>For account access, contact your school or institution administrator. For general enquiries, use the KLB contact page.</p>
          </div>
        </div>
      </div>

      <div className="footer-bottom">
        <div className="container footer-bottom-inner">
          <p className="footer-copy">Copyright {year} {settings.organization_name || "Kenya Literature Bureau PLC"}. All rights reserved.</p>
          <ul className="footer-bottom-links" aria-label="Legal and support links">
            <li><Link to="/help-support">Help and support</Link></li>
            <li><Link to="/contact">Contact</Link></li>
            <li><Link to="/about">About KLB Learn</Link></li>
          </ul>
        </div>
      </div>
    </footer>
  );
}

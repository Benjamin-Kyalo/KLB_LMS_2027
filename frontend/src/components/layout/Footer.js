import React from "react";
import { Link } from "react-router-dom";
import { site } from "../../data/copy";
import { useSiteSettings } from "../../context/SiteSettingsContext";

export default function Footer() {
  const { settings } = useSiteSettings();

  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div className="footer-brand">
          <img className="footer-logo" src={settings.logo_url || "/assets/brand/klb-logo-full.png"} alt={settings.organization_name} />
          <strong>{settings.brand_name}</strong>
          <p>{settings.footer_intro || site.footerIntro}</p>
        </div>
        <nav aria-label="Learning catalogue">
          <h2>Catalogue</h2>
          <ul className="footer-links">
            <li><Link to="/learning-resources">Learning resources</Link></li>
            <li><Link to="/for-learners">For learners</Link></li>
            <li><Link to="/for-teachers">For teachers</Link></li>
            <li><Link to="/for-schools">For schools</Link></li>
            <li><Link to="/for-tvet">For TVET</Link></li>
          </ul>
        </nav>
        <nav aria-label="Footer institution links">
          <h2>About KLB</h2>
          <ul className="footer-links">
            <li><Link to="/about">About KLB Learn</Link></li>
            <li><Link to="/for-parents">For parents</Link></li>
            <li><Link to="/help-support">Help and support</Link></li>
            <li><Link to="/contact">Contact KLB</Link></li>
          </ul>
        </nav>
        <div className="footer-institution">
          <h2>Institutional access</h2>
          <p>{settings.footer_institutional || site.footerInstitutional}</p>
          {settings.support_email ? <a href={`mailto:${settings.support_email}`}>{settings.support_email}</a> : null}
          {settings.support_phone ? <a href={`tel:${settings.support_phone.replace(/\s/g, "")}`}>{settings.support_phone}</a> : null}
          <p className="copyright">
            © {new Date().getFullYear()} {settings.organization_name}. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}

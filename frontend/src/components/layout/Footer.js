import React from "react";
import { Link } from "react-router-dom";
import { site } from "../../data/copy";

export default function Footer() {
  const footerLinks = site.navigation.filter((item) => item.to !== "/");

  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div>
          <img className="footer-logo" src="/assets/brand/klb-logo-full.png" alt="Kenya Literature Bureau" />
          <p>{site.footerIntro}</p>
        </div>
        <nav aria-label="Footer navigation">
          <h2>Explore</h2>
          <ul className="footer-links">
            {footerLinks.map((item) => (
              <li key={item.to}>
                <Link to={item.to}>{item.label}</Link>
              </li>
            ))}
            <li>
              <Link to="/contact">Contact KLB</Link>
            </li>
          </ul>
        </nav>
        <div>
          <h2>Institution</h2>
          <p>{site.footerInstitutional}</p>
          <p className="copyright">
            © {new Date().getFullYear()} Kenya Literature Bureau PLC. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}

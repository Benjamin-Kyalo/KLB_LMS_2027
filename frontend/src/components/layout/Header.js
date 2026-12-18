import React, { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { useSiteSettings } from "../../context/SiteSettingsContext";

const audienceLinks = [
  { to: "/for-learners", label: "Learners" },
  { to: "/for-teachers", label: "Teachers" },
  { to: "/for-schools", label: "Schools" },
  { to: "/for-parents", label: "Parents" },
  { to: "/for-tvet", label: "TVET" },
];

export default function Header() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [audienceOpen, setAudienceOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, portalPath, signOut } = useAuth();
  const { settings } = useSiteSettings();
  const navRef = useRef(null);
  const toggleRef = useRef(null);

  useEffect(() => {
    setMenuOpen(false);
    setAudienceOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!menuOpen && !audienceOpen) return undefined;
    const onKeyDown = (event) => {
      if (event.key === "Escape") {
        setAudienceOpen(false);
        setMenuOpen(false);
        toggleRef.current?.focus();
      }
    };
    const onPointerDown = (event) => {
      if (!navRef.current) return;
      if (navRef.current.contains(event.target) || toggleRef.current?.contains(event.target)) return;
      setAudienceOpen(false);
      if (window.innerWidth <= 1120) setMenuOpen(false);
    };
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("mousedown", onPointerDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("mousedown", onPointerDown);
    };
  }, [menuOpen, audienceOpen]);

  const go = (path) => {
    setMenuOpen(false);
    setAudienceOpen(false);
    navigate(path);
  };

  const navClass = ({ isActive }) => (isActive ? "site-nav-link is-active" : "site-nav-link");

  return (
    <header className={`site-header ${scrolled ? "is-scrolled" : ""}`}>
      <div className="site-header-top">
        <div className="container site-header-top-inner">
          <p className="site-header-top-text">
            <span className="site-header-top-brand">Kenya Literature Bureau</span>
            <span className="site-header-top-sep" aria-hidden="true">|</span>
            <span>Official digital learning platform</span>
          </p>
          <div className="site-header-top-links">
            <Link to="/help-support">Help and support</Link>
            <Link to="/contact">Contact</Link>
          </div>
        </div>
      </div>

      <div className="container site-header-main">
        <Link to="/" className="site-brand" aria-label="KLB Learn home">
          <img src={settings.logo_url || "/assets/brand/klb-logo-full.png"} alt={settings.organization_name || "Kenya Literature Bureau"} className="site-brand-logo" />
          <span className="site-brand-copy">
            <span className="site-brand-name">{settings.brand_name || "KLB Learn"}</span>
            <span className="site-brand-tag">Digital Learning Platform</span>
          </span>
        </Link>

        <button
          ref={toggleRef}
          type="button"
          className="site-menu-toggle"
          aria-expanded={menuOpen}
          aria-controls="site-primary-nav"
          aria-label={menuOpen ? "Close menu" : "Open menu"}
          onClick={() => {
            setMenuOpen((value) => !value);
            setAudienceOpen(false);
          }}
        >
          <span className="site-menu-toggle-icon" aria-hidden="true">
            <span />
            <span />
            <span />
          </span>
          <span>{menuOpen ? "Close" : "Menu"}</span>
        </button>

        <nav
          ref={navRef}
          id="site-primary-nav"
          className={`site-nav ${menuOpen ? "is-open" : ""}`}
          aria-label="Primary navigation"
        >
          <ul className="site-nav-list">
            <li><NavLink to="/" end className={navClass}>Home</NavLink></li>
            <li><NavLink to="/about" className={navClass}>About</NavLink></li>
            <li><NavLink to="/learning-resources" className={navClass}>Learning resources</NavLink></li>
            <li className={`site-nav-group ${audienceOpen ? "is-open" : ""}`}>
              <button
                type="button"
                className="site-nav-link site-nav-group-toggle"
                aria-expanded={audienceOpen}
                aria-haspopup="true"
                onClick={() => setAudienceOpen((value) => !value)}
              >
                Who it is for
                <svg className="site-nav-caret" viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" focusable="false">
                  <path d="M3 6l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
              <div className="site-nav-dropdown" aria-label="Audience pages">
                {audienceLinks.map((item) => (
                  <NavLink key={item.to} to={item.to} className={({ isActive }) => (isActive ? "site-nav-dropdown-link is-active" : "site-nav-dropdown-link")} onClick={() => { setMenuOpen(false); setAudienceOpen(false); }}>
                    {item.label}
                  </NavLink>
                ))}
              </div>
            </li>
            <li><NavLink to="/help-support" className={navClass}>Help and support</NavLink></li>
            <li><NavLink to="/contact" className={navClass}>Contact</NavLink></li>
          </ul>

          <div className="site-nav-actions">
            {user ? (
              <>
                <button type="button" className="site-nav-secondary" onClick={async () => { await signOut(); go("/"); }}>Sign out</button>
                <button type="button" className="button button-primary site-nav-cta" onClick={() => go(portalPath)}>My portal</button>
              </>
            ) : (
              <button type="button" className="button button-primary site-nav-cta" onClick={() => go("/signin")}>{settings.account_action_label || "Sign in"}</button>
            )}
          </div>
        </nav>
      </div>
    </header>
  );
}

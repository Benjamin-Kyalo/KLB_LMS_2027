import React, { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { site } from "../../data/copy";
import { useAuth } from "../../context/AuthContext";
import { useSiteSettings } from "../../context/SiteSettingsContext";

export default function Header() {
  const { settings } = useSiteSettings();
  const [menuOpen, setMenuOpen] = useState(false);
  const [audienceOpen, setAudienceOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, portalPath, signOut } = useAuth();
  const toggleRef = useRef(null);
  const navRef = useRef(null);

  useEffect(() => {
    setMenuOpen(false);
    setAudienceOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const onKeyDown = (event) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        setAudienceOpen(false);
        toggleRef.current?.focus();
      }
    };
    const onPointerDown = (event) => {
      if (!navRef.current || !toggleRef.current) return;
      if (navRef.current.contains(event.target) || toggleRef.current.contains(event.target)) return;
      setMenuOpen(false);
    };
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("mousedown", onPointerDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("mousedown", onPointerDown);
    };
  }, [menuOpen]);

  useEffect(() => {
    if (!audienceOpen) return undefined;
    const closeOutside = (event) => {
      if (navRef.current?.contains(event.target)) return;
      setAudienceOpen(false);
    };
    const closeOnEscape = (event) => {
      if (event.key === "Escape") {
        setAudienceOpen(false);
        navRef.current?.querySelector(".nav-audience-toggle")?.focus();
      }
    };
    document.addEventListener("mousedown", closeOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("mousedown", closeOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [audienceOpen]);

  return (
    <header className={`site-header ${scrolled ? "is-scrolled" : ""}`}>
      <div className="header-utility">
        <div className="container header-utility-inner">
          <span>{settings.organization_name}</span>
          <div className="header-utility-links">
            <Link to="/help-support">Help and support</Link>
            <Link to="/contact">Contact KLB</Link>
          </div>
        </div>
      </div>
      <div className="container header-inner">
        <Link to="/" className="brand" aria-label="KLB Learn home">
          <img src={settings.logo_url || "/assets/brand/klb-logo-full.png"} alt={settings.organization_name} />
          <span className="brand-copy">
            <strong>{settings.brand_name}</strong>
            <small>Digital learning</small>
          </span>
        </Link>

        <button
          ref={toggleRef}
          type="button"
          className="menu-toggle"
          aria-expanded={menuOpen}
          aria-controls="primary-navigation"
          aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
          onClick={() => setMenuOpen((open) => !open)}
        >
          <span aria-hidden="true">{menuOpen ? "Close" : "Menu"}</span>
        </button>

        <nav
          ref={navRef}
          id="primary-navigation"
          className={`primary-nav ${menuOpen ? "is-open" : ""}`}
          aria-label="Primary navigation"
        >
          <ul>
            <li>
              <NavLink to="/" end className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")} onClick={() => setMenuOpen(false)}>Home</NavLink>
            </li>
            <li>
              <NavLink to="/about" className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")} onClick={() => setMenuOpen(false)}>About</NavLink>
            </li>
            <li>
              <NavLink to="/learning-resources" className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")} onClick={() => setMenuOpen(false)}>Resources</NavLink>
            </li>
            <li className={`nav-audience ${audienceOpen ? "is-open" : ""}`}>
              <button
                type="button"
                className="nav-link nav-audience-toggle"
                aria-expanded={audienceOpen}
                aria-haspopup="true"
                onClick={() => setAudienceOpen((open) => !open)}
                onKeyDown={(event) => {
                  if (event.key === "ArrowDown") {
                    event.preventDefault();
                    setAudienceOpen(true);
                    window.requestAnimationFrame(() => {
                      navRef.current?.querySelector(".nav-audience-menu a")?.focus();
                    });
                  }
                }}
              >
                For you <span aria-hidden="true">⌄</span>
              </button>
              <ul className="nav-audience-menu" aria-label="Audience navigation">
                <li><Link to="/for-learners" onClick={() => { setAudienceOpen(false); setMenuOpen(false); }}>Learners</Link></li>
                <li><Link to="/for-teachers" onClick={() => { setAudienceOpen(false); setMenuOpen(false); }}>Teachers</Link></li>
                <li><Link to="/for-parents" onClick={() => { setAudienceOpen(false); setMenuOpen(false); }}>Parents</Link></li>
                <li><Link to="/for-schools" onClick={() => { setAudienceOpen(false); setMenuOpen(false); }}>Schools</Link></li>
                <li><Link to="/for-tvet" onClick={() => { setAudienceOpen(false); setMenuOpen(false); }}>TVET</Link></li>
              </ul>
            </li>
            <li>
              <NavLink to="/help-support" className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")} onClick={() => setMenuOpen(false)}>Help</NavLink>
            </li>
            <li>
              <NavLink to="/contact" className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")} onClick={() => setMenuOpen(false)}>Contact</NavLink>
            </li>
            <li className="nav-mobile-action">
              <button type="button" className="button button-primary nav-mobile-signin" onClick={() => { setMenuOpen(false); navigate(user ? portalPath : "/signin"); }}>
                {user ? "My portal" : settings.account_action_label}
              </button>
            </li>
            {user ? (
              <li className="nav-mobile-action">
                <button type="button" className="text-link nav-mobile-signout" onClick={async () => { await signOut(); setMenuOpen(false); navigate("/"); }}>
                  Sign out
                </button>
              </li>
            ) : null}
          </ul>
        </nav>

        <button
          type="button"
          className="button button-primary header-signin"
          onClick={() => navigate(user ? portalPath : "/signin")}
        >
          {user ? "My portal" : settings.account_action_label}
        </button>
      </div>
    </header>
  );
}

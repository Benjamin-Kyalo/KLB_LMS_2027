import React, { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { site } from "../../data/copy";
import { useAuth } from "../../context/AuthContext";
import { useSiteSettings } from "../../context/SiteSettingsContext";

export default function Header() {
  const { settings } = useSiteSettings();
  const [menuOpen, setMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, portalPath, signOut } = useAuth();
  const toggleRef = useRef(null);
  const navRef = useRef(null);

  useEffect(() => {
    setMenuOpen(false);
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

  return (
    <header className={`site-header ${scrolled ? "is-scrolled" : ""}`}>
      <div className="container header-inner">
        <Link to="/" className="brand" aria-label="KLB Learn home">
          <img src={settings.logo_url || "/assets/brand/klb-logo-full.png"} alt={settings.organization_name} />
          <span className="brand-name">{settings.brand_name}</span>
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
            {site.navigation.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
                  onClick={() => setMenuOpen(false)}
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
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

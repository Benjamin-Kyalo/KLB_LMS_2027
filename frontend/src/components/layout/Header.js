import React, { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { site } from "../../data/copy";
import { useAuth } from "../../context/AuthContext";

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

export default function Header() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, portalPath, signOut } = useAuth();
  const drawerRef = useRef(null);
  const toggleRef = useRef(null);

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
    const drawer = drawerRef.current;
    if (!drawer) return undefined;
    const previous = document.activeElement;
    const focusables = drawer.querySelectorAll(FOCUSABLE);
    if (focusables.length) focusables[0].focus();

    const onKeyDown = (event) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        toggleRef.current?.focus();
        return;
      }
      if (event.key !== "Tab") return;
      const items = Array.from(drawer.querySelectorAll(FOCUSABLE)).filter((element) => element.offsetParent !== null);
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    document.body.classList.add("nav-drawer-open");
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.body.classList.remove("nav-drawer-open");
      if (previous && typeof previous.focus === "function") previous.focus();
    };
  }, [menuOpen]);

  const navigateTo = (to) => {
    setMenuOpen(false);
    navigate(to);
  };

  return (
    <header className={`site-header ${scrolled ? "is-scrolled" : ""}`}>
      <div className="container header-inner">
        <Link to="/" className="brand" aria-label="KLB Learn home">
          <img src="/assets/brand/klb-logo-full.png" alt="Kenya Literature Bureau" />
          <span className="brand-name">KLB Learn</span>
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
          <span aria-hidden="true">{menuOpen ? "Close menu" : "Menu"}</span>
        </button>

        <nav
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
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <button
          type="button"
          className="button button-primary header-signin"
          onClick={() => navigate(user ? portalPath : "/signin")}
        >
          {user ? "My portal" : site.accountAction}
        </button>
      </div>

      {menuOpen ? (
        <div className="nav-drawer-backdrop" onClick={() => setMenuOpen(false)} aria-hidden="true" />
      ) : null}
      <div
        ref={drawerRef}
        className={`nav-drawer ${menuOpen ? "is-open" : ""}`}
        id="mobile-navigation-drawer"
        role="dialog"
        aria-modal="true"
        aria-label="Mobile navigation"
        aria-hidden={!menuOpen}
      >
        <div className="nav-drawer-head">
          <span className="brand-name">KLB Learn</span>
          <button type="button" className="nav-drawer-close" onClick={() => setMenuOpen(false)} aria-label="Close navigation menu">
            ?
          </button>
        </div>
        <nav aria-label="Mobile primary navigation">
          <ul className="nav-drawer-list">
            {site.navigation.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) => (isActive ? "is-active" : "")}
                  tabIndex={menuOpen ? 0 : -1}
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
            <li className="nav-drawer-account">
              <button type="button" tabIndex={menuOpen ? 0 : -1} onClick={() => navigateTo(user ? portalPath : "/signin")}>
                {user ? `My portal (${user.full_name})` : site.accountAction}
              </button>
            </li>
            {user ? (
              <li className="nav-drawer-account">
                <button
                  type="button"
                  tabIndex={menuOpen ? 0 : -1}
                  onClick={async () => {
                    await signOut();
                    setMenuOpen(false);
                    navigate("/");
                  }}
                >
                  Sign out
                </button>
              </li>
            ) : null}
          </ul>
        </nav>
      </div>
    </header>
  );
}

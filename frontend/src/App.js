import React, { useEffect } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import BackToTop from "./components/common/BackToTop";
import ProtectedRoute from "./components/common/ProtectedRoute";
import SkipLink from "./components/common/SkipLink";
import Footer from "./components/layout/Footer";
import Header from "./components/layout/Header";
import { useAuth } from "./context/AuthContext";
import AboutKLBLearn from "./pages/AboutKLBLearn";
import Contact from "./pages/Contact";
import ForLearners from "./pages/ForLearners";
import ForParents from "./pages/ForParents";
import ForSchools from "./pages/ForSchools";
import ForTVET from "./pages/ForTVET";
import ForTeachers from "./pages/ForTeachers";
import HelpSupport from "./pages/HelpSupport";
import HomePage from "./pages/HomePage";
import LearningResources from "./pages/LearningResources";
import ResourceDetail from "./pages/ResourceDetail";
import NotFound from "./pages/NotFound";
import PasswordRecovery from "./pages/auth/PasswordRecovery";
import ResetPassword from "./pages/auth/ResetPassword";
import SignIn from "./pages/auth/SignIn";
import Portal, { defaultPortalPath } from "./portals/Portal";
import { useSiteSettings } from "./context/SiteSettingsContext";
import InteractionEnhancements from "./components/common/InteractionEnhancements";

function PortalRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <p className="notice">Loading…</p>;
  return <Navigate to={user ? defaultPortalPath(user.role) : "/signin"} replace />;
}

function App() {
  const location = useLocation();
  const { settings } = useSiteSettings();
  const isPortal = location.pathname.startsWith("/portal");

  useEffect(() => {
    const onDocumentClick = (event) => {
      const link = event.target.closest('a[href^="#"]');
      if (!link) return;
      const id = link.getAttribute("href").slice(1);
      const target = document.getElementById(id);
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({
        behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "auto"
          : "smooth",
        block: "start",
      });
      window.history.replaceState(null, "", `#${id}`);
    };
    document.addEventListener("click", onDocumentClick);
    return () => document.removeEventListener("click", onDocumentClick);
  }, []);

  return (
    <>
      <InteractionEnhancements key={location.pathname} />
      <SkipLink />
      {!isPortal ? <Header /> : null}
      {!isPortal && (settings.marquee_enabled || settings.announcements?.length) && (
        settings.marquee_text || settings.announcements?.length
      ) ? (
        <div className="klb-marquee" role="region" aria-label="Announcements">
          <div className="klb-marquee-track">
            <span>
              {[settings.marquee_text, ...settings.announcements.map((item) => item.message || item.title)]
                .filter(Boolean)
                .join("    ")}
            </span>
            <span aria-hidden="true">
              {[settings.marquee_text, ...settings.announcements.map((item) => item.message || item.title)]
                .filter(Boolean)
                .join("    ")}
            </span>
          </div>
        </div>
      ) : null}
      <main id="main-content">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/about" element={<AboutKLBLearn />} />
          <Route path="/learning-resources" element={<LearningResources />} />
          <Route path="/learning-resources/:id" element={<ResourceDetail />} />
          <Route path="/for-schools" element={<ForSchools />} />
          <Route path="/for-teachers" element={<ForTeachers />} />
          <Route path="/for-learners" element={<ForLearners />} />
          <Route path="/for-parents" element={<ForParents />} />
          <Route path="/for-tvet" element={<ForTVET />} />
          <Route path="/help-support" element={<HelpSupport />} />
          <Route path="/contact" element={<Contact />} />
          <Route path="/signin" element={<SignIn />} />
          <Route path="/password-recovery" element={<PasswordRecovery />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/portal" element={<PortalRedirect />} />
          <Route
            path="/portal/learner/*"
            element={
              <ProtectedRoute roles={["learner"]}>
                <Portal role="learner" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/portal/teacher/*"
            element={
              <ProtectedRoute roles={["teacher"]}>
                <Portal role="teacher" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/portal/parent/*"
            element={
              <ProtectedRoute roles={["parent"]}>
                <Portal role="parent" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/portal/school/*"
            element={
              <ProtectedRoute roles={["school_admin"]}>
                <Portal role="school_admin" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/portal/admin/*"
            element={
              <ProtectedRoute roles={["admin"]}>
                <Portal role="admin" />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      {!isPortal ? <Footer /> : null}
      {!isPortal ? <BackToTop /> : null}
    </>
  );
}

export default App;

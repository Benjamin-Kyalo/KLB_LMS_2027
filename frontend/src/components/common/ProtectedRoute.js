import React from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function ProtectedRoute({ roles, children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <p className="notice">Loading…</p>;
  }
  if (!user) {
    return <Navigate to="/signin" state={{ from: location.pathname }} replace />;
  }
  if (roles && !roles.includes(user.role) && !user.is_superuser) {
    return (
      <div className="notice" role="alert">
        <p>
          You do not have permission to make this change. Contact the KLB Learn administrator if
          you believe you need access.
        </p>
        <Link className="button button-secondary" to="/">
          Return home
        </Link>
      </div>
    );
  }
  return children;
}

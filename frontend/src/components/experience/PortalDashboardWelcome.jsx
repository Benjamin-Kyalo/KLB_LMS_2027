import React from "react";
import { Link } from "react-router-dom";

const roleContent = {
  learner: {
    eyebrow: "Learner workspace",
    title: "Continue where learning left off",
    text: "Review assignments, open your courses and track the learning activities available to you.",
    actions: [["Open courses", "courses"], ["View assignments", "assignments"], ["Check progress", "progress"]],
  },
  teacher: {
    eyebrow: "Teaching workspace",
    title: "Plan lessons and support every learner",
    text: "Manage classes, prepare learning activities and respond to work waiting for review.",
    actions: [["Open classes", "classes"], ["Create lessons", "lessons"], ["Review marking", "marking"]],
  },
  parent: {
    eyebrow: "Family learning overview",
    title: "Stay informed about learning",
    text: "View only the learning information explicitly shared for learners linked to your account.",
    actions: [["View progress", "progress"], ["Assignments", "assignments"], ["Released results", "results"]],
  },
  school_admin: {
    eyebrow: "Institution workspace",
    title: "Keep your school organised",
    text: "Coordinate learners, teachers, courses and enrolments from one operational view.",
    actions: [["Manage learners", "learners"], ["Teaching staff", "teachers"], ["Enrolments", "enrolments"]],
  },
  admin: {
    eyebrow: "KLB administration",
    title: "Manage the learning ecosystem",
    text: "Control institutions, curriculum records, users, publishing access and public experience.",
    actions: [["Manage users", "users"], ["Update curriculum", "curriculum"], ["Brand & content", "appearance"]],
  },
};

export default function PortalDashboardWelcome({ role, name, base }) {
  const content = roleContent[role] || roleContent.admin;
  const firstName = String(name || "").trim().split(/\s+/)[0];

  return (
    <section className="klb-dashboard-welcome" aria-label="Workspace overview">
      <div className="klb-dashboard-welcome-copy">
        <p className="klb-dashboard-eyebrow">{content.eyebrow}</p>
        <h2>{firstName ? `Welcome back, ${firstName}` : content.title}</h2>
        <p>{content.text}</p>
      </div>
      <div className="klb-dashboard-actions">
        {content.actions.map(([label, slug], index) => (
          <Link
            key={slug}
            className={index === 0 ? "klb-action-primary" : "klb-action-secondary"}
            to={`${base}/${slug}`}
          >
            {label}
            <span aria-hidden="true">→</span>
          </Link>
        ))}
      </div>
    </section>
  );
}

import React, { useEffect, useMemo, useState } from "react";
import { Link, NavLink, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { api, download } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { portalCopy } from "../data/copy";
import { EmptyState, ErrorPanel, LoadingBlock, useToast } from "../components/ui/Feedback";
import { useDirtyGuard } from "../hooks/useUnsavedChanges";
import { AccountProfile, NotificationsBell, OnboardingBanner } from "./PortalFeatures";
import { AdminDashboardControls, CourseDetail, CurriculumTree, LearnerHome, MarkingQueue, ParentTimeline, SchoolWorkflow, ServerDataTable } from "./PortalWorkflows";
import PortalCommandBar from "../components/experience/PortalCommandBar";
import PortalDashboardWelcome from "../components/experience/PortalDashboardWelcome";
import { useSiteSettings } from "../context/SiteSettingsContext";
import "../project-clean.css";

const pair = (value, fallback) =>
  Array.isArray(value) ? { title: value[0], text: value[1] } : { title: fallback, text: value || "" };

const ROLE_CONFIG = {
  learner: {
    role: "learner",
    base: "/portal/learner",
    title: portalCopy.learner.dashboard,
    intro: portalCopy.learner.intro,
    nav: [
      ["dashboard", "My Dashboard"],
      ["subjects", "My Subjects"],
      ["courses", "My Courses"],
      ["resources", "Learning Resources"],
      ["library", "Digital Library"],
      ["assignments", "Assignments"],
      ["assessments", "Assessments"],
      ["results", "Results"],
      ["progress", "My Progress"],
      ["competencies", "Competencies"],
      ["achievements", "Achievements"],
      ["calendar", "Calendar"],
      ["discussions", "Discussions"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/learner/dashboard/",
      subjects: "/api/learner/subjects/",
      courses: "/api/learner/courses/",
      resources: "/api/learner/resources/",
      library: "/api/learner/resources/",
      assignments: "/api/learner/assignments/",
      assessments: "/api/learner/assessments/",
      results: "/api/learner/results/",
      progress: "/api/learner/progress/",
      competencies: "/api/learner/competencies/",
      achievements: "/api/learner/achievements/",
      calendar: "/api/calendar/",
      discussions: "/api/discussions/",
      profile: "/api/profile/",
    },
    copy: portalCopy.learner,
    summary: {
      my_courses: "My Courses",
      tasks_due: "Tasks Due",
      assessments: "Assessments",
      completed_activities: "Completed Activities",
    },
  },
  teacher: {
    role: "teacher",
    base: "/portal/teacher",
    title: portalCopy.teacher.dashboard,
    intro: portalCopy.teacher.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["classes", "My Classes"],
      ["subjects", "My Subjects"],
      ["lessons", "Lessons"],
      ["resources", "Learning Resources"],
      ["assignments", "Assignments"],
      ["assessments", "Assessments"],
      ["marking", "Marking"],
      ["progress", "Learner Progress"],
      ["reports", "Reports"],
      ["rubrics", "Rubrics"],
      ["calendar", "Calendar"],
      ["discussions", "Discussions"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/teacher/dashboard/",
      classes: "/api/teacher/classes/",
      subjects: "/api/teacher/subjects/",
      lessons: "/api/teacher/lessons/",
      resources: "/api/teacher/resources/",
      assignments: "/api/teacher/assignments/",
      assessments: "/api/teacher/assessments/",
      marking: "/api/teacher/marking/",
      progress: "/api/teacher/progress/",
      reports: "/api/teacher/reports/",
      rubrics: "/api/teacher/rubrics/",
      calendar: "/api/calendar/",
      discussions: "/api/discussions/",
      profile: "/api/profile/",
    },
    copy: portalCopy.teacher,
    summary: {
      my_classes: "My Classes",
      learners: "Learners",
      assignments_to_review: "Assignments to Review",
      upcoming_assessments: "Upcoming Assessments",
    },
  },
  school_admin: {
    role: "school_admin",
    base: "/portal/school",
    title: portalCopy.school.dashboard,
    intro: portalCopy.school.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["learners", "Learners"],
      ["teachers", "Teachers"],
      ["classes", "Classes"],
      ["subjects", "Subjects"],
      ["enrolments", "Enrolments"],
      ["reports", "Reports"],
      ["settings", "School Settings"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/school/dashboard/",
      learners: "/api/school/learners/?role=learner",
      teachers: "/api/school/learners/?role=teacher",
      classes: "/api/school/classes/",
      subjects: "/api/school/subjects/",
      enrolments: "/api/school/enrolments/",
      profile: "/api/profile/",
    },
    copy: portalCopy.school,
    summary: {
      learners: "Learners",
      teachers: "Teachers",
      classes: "Classes",
      subjects: "Subjects",
    },
  },
  admin: {
    role: "admin",
    base: "/portal/admin",
    title: portalCopy.admin.dashboard,
    intro: portalCopy.admin.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["institutions", "Institutions"],
      ["users", "Users and Roles"],
      ["curriculum", "Subjects / Curriculum"],
      ["courses", "Courses"],
      ["enrolments", "Enrolments"],
      ["library", "Digital Library"],
      ["content", "Learning Content"],
      ["assignments", "Assignments"],
      ["assessments", "Assessments"],
      ["results", "Results"],
      ["parent-links", "Parent Links"],
      ["logs", "Activity Logs"],
      ["appearance", "Brand & Public Content"],
      ["announcements", "Announcements"],
      ["promotions", "Promotional Slides"],
      ["contact-messages", "Contact Messages"],
      ["profile", "My Profile"],
    ],
    endpoints: {
      dashboard: "/api/admin/dashboard/",
      institutions: "/api/admin/institutions/",
      users: "/api/admin/users/",
      curriculum: "/api/admin/curriculum/",
      courses: "/api/admin/courses/",
      enrolments: "/api/admin/enrolments/",
      library: "/api/admin/digital-library/",
      content: "/api/admin/learning-content/",
      assignments: "/api/admin/assignments/",
      assessments: "/api/admin/assessments/",
      results: "/api/admin/results/",
      "parent-links": "/api/admin/parent-links/",
      logs: "/api/admin/activity-logs/",
      appearance: "/api/admin/site-settings/",
      announcements: "/api/admin/announcements/",
      promotions: "/api/admin/promotions/",
      "contact-messages": "/api/admin/contact-messages/",
      profile: "/api/profile/",
    },
    copy: portalCopy.admin,
    summary: {
      institutions: "Institutions",
      users: "Users",
      subjects: "Subjects",
      courses: "Courses",
      resources: "Resources",
      enrolments: "Enrolments",
      assignments: "Assignments",
      assessments: "Assessments",
      parent_links: "Parent Links",
      activity_logs: "Activity Logs",
    },
  },
  parent: {
    role: "parent",
    base: "/portal/parent",
    title: portalCopy.parent.dashboard,
    intro: portalCopy.parent.intro,
    nav: [
      ["dashboard", "Dashboard"],
      ["progress", "Learning Progress"],
      ["assignments", "Assignments"],
      ["results", "Results"],
      ["feedback", "Teacher Feedback"],
      ["profile", "My Profile"],
    ],
    endpoints: { dashboard: "/api/parent/dashboard/", profile: "/api/profile/" },
    copy: portalCopy.parent,
  },
};

const NAV_GROUPS = {
  learner: {
    dashboard: "Overview",
    subjects: "Learning", courses: "Learning", resources: "Learning", library: "Learning",
    competencies: "Learning",
    assignments: "Tasks and assessment", assessments: "Tasks and assessment", results: "Tasks and assessment",
    progress: "Progress", achievements: "Progress", calendar: "Community",
    discussions: "Community", profile: "Account",
  },
  teacher: {
    dashboard: "Overview",
    classes: "Teaching", subjects: "Teaching", lessons: "Teaching", resources: "Teaching",
    assignments: "Teaching", assessments: "Teaching", marking: "Teaching", rubrics: "Teaching",
    progress: "Learners", reports: "Learners", calendar: "Community",
    discussions: "Community", profile: "Account",
  },
  school_admin: {
    dashboard: "Overview",
    learners: "People", teachers: "People",
    classes: "Academics", subjects: "Academics", enrolments: "Academics",
    "teaching-assignments": "Academics", "learner-progress": "Academics",
    reports: "Insights", settings: "Administration", profile: "Account",
  },
  admin: {
    dashboard: "Overview",
    institutions: "Institution and access", users: "Institution and access",
    enrolments: "Institution and access", "parent-links": "Institution and access",
    curriculum: "Curriculum and content", courses: "Curriculum and content",
    content: "Curriculum and content", assignments: "Curriculum and content",
    assessments: "Curriculum and content", results: "Curriculum and content",
    library: "Resources",
    "activity-completions": "Learner records", submissions: "Learner records", "assessment-attempts": "Learner records",
    logs: "System", appearance: "Content and branding",
    announcements: "Content and branding", promotions: "Content and branding",
    "contact-messages": "Communication", profile: "System",
  },
  parent: {
    dashboard: "Overview",
    progress: "Learner", assignments: "Learner", results: "Learner", feedback: "Learner",
    profile: "Account",
  },
};

const STATIC_SCHOOL_SECTIONS = {
  reports: portalCopy.school.reports,
  settings: portalCopy.school.settings,
};

const ADMIN_RESOURCES = {
  institutions: {
    label: "Institution",
    endpoint: "/api/admin/institutions/",
    fields: [
      { name: "name", label: "Name", type: "text", required: true },
      { name: "code", label: "Code", type: "text", required: true },
      { name: "type", label: "Type", type: "select", options: [["school","School"],["tvet","TVET institution"],["klb","KLB"]], required: true },
      { name: "location", label: "Location", type: "text" },
      { name: "is_active", label: "Active", type: "checkbox", default: true },
    ],
    list: ["name","code","type","location","is_active"],
  },
  users: {
    label: "User",
    endpoint: "/api/admin/users/",
    fields: [
      { name: "full_name", label: "Full name", type: "text", required: true },
      { name: "email", label: "Email / username", type: "email", required: true },
      { name: "role", label: "Role", type: "select", options: [["admin","KLB administrator"],["school_admin","School administrator"],["teacher","Teacher"],["learner","Learner"],["parent","Parent or guardian"]], required: true },
      { name: "institution", label: "Institution", type: "ref", ref: "institutions", optionLabel: "name", optionValue: "id" },
      { name: "is_active", label: "Active", type: "checkbox", default: true },
      { name: "is_staff", label: "Staff access", type: "checkbox", default: false },
      { name: "password", label: "Password (set / reset)", type: "password", placeholder: "Leave blank to keep current password", createRequired: true },
    ],
    list: ["full_name","email","role_label","institution_name","is_active"],
  },
  curriculum: {
    label: "Subject",
    endpoint: "/api/admin/curriculum/",
    fields: [
      { name: "name", label: "Name", type: "text", required: true },
      { name: "code", label: "Code", type: "text", required: true },
      { name: "level", label: "Level", type: "select", options: [["pre_primary","Pre-Primary"],["primary","Primary"],["junior_school","Junior School"],["senior_school","Senior School"],["tvet","TVET"]], required: true },
      { name: "grade", label: "Grade / course", type: "text" },
      { name: "topic", label: "Topic", type: "text" },
      { name: "language", label: "Language", type: "text", default: "English" },
      { name: "is_active", label: "Active", type: "checkbox", default: true },
    ],
    list: ["name","code","level_label","grade","language","is_active"],
  },
  courses: {
    label: "Course",
    endpoint: "/api/admin/courses/",
    fields: [
      { name: "title", label: "Title", type: "text", required: true },
      { name: "description", label: "Description", type: "textarea" },
      { name: "subject", label: "Subject", type: "ref", ref: "curriculum", optionLabel: "name", optionValue: "id", required: true },
      { name: "institution", label: "Institution", type: "ref", ref: "institutions", optionLabel: "name", optionValue: "id" },
      { name: "level", label: "Level", type: "select", options: [["pre_primary","Pre-Primary"],["primary","Primary"],["junior_school","Junior School"],["senior_school","Senior School"],["tvet","TVET"]], required: true },
      { name: "is_published", label: "Published", type: "checkbox", default: false },
    ],
    list: ["title","subject_name","institution_name","level","is_published"],
  },
  enrolments: {
    label: "Enrolment",
    endpoint: "/api/admin/enrolments/",
    fields: [
      { name: "learner", label: "Learner", type: "ref", ref: "users", refFilter: (u) => u.role === "learner", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "course", label: "Course", type: "ref", ref: "courses", optionLabel: "title", optionValue: "id", required: true },
      { name: "status", label: "Status", type: "select", options: [["active","Active"],["completed","Completed"],["dropped","Dropped"]], default: "active" },
      { name: "progress_percentage", label: "Progress %", type: "number", default: 0 },
    ],
    list: ["learner_name","course","status","progress_percentage","enrolled_at"],
  },
  library: {
    label: "Resource",
    endpoint: "/api/admin/digital-library/",
    fields: [
      { name: "title", label: "Title", type: "text", required: true },
      { name: "description", label: "Description", type: "textarea" },
      { name: "resource_type", label: "Resource type", type: "select", options: [["textbook","Textbooks and course materials"],["ebook","E-books"],["interactive","Interactive materials"],["revision","Revision materials"],["reader","Readers"]], required: true },
      { name: "level", label: "Level", type: "select", options: [["","Not stated"],["pre_primary","Pre-Primary"],["primary","Primary"],["junior_school","Junior School"],["senior_school","Senior School"],["tvet","TVET"]] },
      { name: "subject", label: "Subject", type: "ref", ref: "curriculum", optionLabel: "name", optionValue: "id" },
      { name: "topic", label: "Topic", type: "text" },
      { name: "language", label: "Language", type: "text", default: "English" },
      { name: "format", label: "Format", type: "text" },
      { name: "author_or_publisher", label: "Author / publisher", type: "text" },
      { name: "access_conditions", label: "Access conditions", type: "textarea" },
      { name: "approval_information", label: "Approval information", type: "textarea" },
      { name: "is_published", label: "Published", type: "checkbox", default: false },
    ],
    list: ["title","resource_type_label","subject_name","level","is_published"],
  },
  "activity-completions": {
    label: "Activity completion",
    endpoint: "/api/admin/activity-completions/",
    archive: true,
    entity: "activity_completion",
    fields: [
      { name: "learner", label: "Learner", type: "ref", ref: "users", refFilter: (u) => u.role === "learner", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "activity", label: "Activity", type: "ref", ref: "content", optionLabel: "title", optionValue: "id", required: true },
    ],
    list: ["learner_name","activity_title","course_title","completed_at","is_archived"],
  },
  submissions: {
    label: "Learner submission",
    endpoint: "/api/admin/submissions/",
    archive: true,
    entity: "student_assignment",
    fields: [
      { name: "learner", label: "Learner", type: "ref", ref: "users", refFilter: (u) => u.role === "learner", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "assignment", label: "Assignment", type: "ref", ref: "assignments", optionLabel: "title", optionValue: "id", required: true },
      { name: "status", label: "Status", type: "select", options: [["not_started","Not started"],["in_progress","In progress"],["submitted","Submitted"],["graded","Graded"],["returned","Returned"]], default: "submitted" },
      { name: "submission_text", label: "Submission text", type: "textarea" },
      { name: "grade", label: "Grade", type: "number" },
      { name: "feedback", label: "Feedback", type: "textarea" },
    ],
    list: ["learner_name","assignment","status","grade","submitted_at","reviewed_at","is_archived"],
  },
  "assessment-attempts": {
    label: "Assessment attempt",
    endpoint: "/api/admin/assessment-attempts/",
    archive: true,
    entity: "student_assessment",
    fields: [
      { name: "learner", label: "Learner", type: "ref", ref: "users", refFilter: (u) => u.role === "learner", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "assessment", label: "Assessment", type: "ref", ref: "assessments", optionLabel: "title", optionValue: "id", required: true },
      { name: "status", label: "Status", type: "select", options: [["not_started","Not started"],["in_progress","In progress"],["submitted","Submitted"],["graded","Graded"]], default: "submitted" },
      { name: "response_text", label: "Response", type: "textarea" },
      { name: "score", label: "Score", type: "number" },
      { name: "feedback", label: "Feedback", type: "textarea" },
      { name: "attempt_number", label: "Attempt number", type: "number", default: 1 },
    ],
    list: ["learner_name","assessment","status","score","attempt_number","submitted_at","is_archived"],
  },
  content: {
    label: "Learning activity",
    endpoint: "/api/admin/learning-content/",
    fields: [
      { name: "course", label: "Course", type: "ref", ref: "courses", optionLabel: "title", optionValue: "id", required: true },
      { name: "title", label: "Title", type: "text", required: true },
      { name: "activity_type", label: "Activity type", type: "select", options: [["lesson","Lesson"],["reading","Reading"],["video","Video"],["interactive","Interactive"]], required: true },
      { name: "instructions", label: "Instructions", type: "textarea" },
      { name: "order_number", label: "Order number", type: "number", default: 0 },
      { name: "resource", label: "Resource", type: "ref", ref: "library", optionLabel: "title", optionValue: "id" },
      { name: "is_published", label: "Published", type: "checkbox", default: false },
    ],
    list: ["title","course_title","activity_type_label","order_number","is_published"],
  },
  assignments: {
    label: "Assignment",
    endpoint: "/api/admin/assignments/",
    fields: [
      { name: "course", label: "Course", type: "ref", ref: "courses", optionLabel: "title", optionValue: "id", required: true },
      { name: "teacher", label: "Teacher", type: "ref", ref: "users", refFilter: (u) => u.role === "teacher" || u.role === "admin", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "title", label: "Title", type: "text", required: true },
      { name: "instructions", label: "Instructions", type: "textarea" },
      { name: "due_date", label: "Due date", type: "date", required: true },
      { name: "max_marks", label: "Max marks", type: "number", default: 100 },
      { name: "is_published", label: "Published", type: "checkbox", default: false },
    ],
    list: ["title","course_title","teacher_name","due_date","max_marks","is_published"],
  },
  assessments: {
    label: "Assessment",
    endpoint: "/api/admin/assessments/",
    fields: [
      { name: "course", label: "Course", type: "ref", ref: "courses", optionLabel: "title", optionValue: "id", required: true },
      { name: "teacher", label: "Teacher", type: "ref", ref: "users", refFilter: (u) => u.role === "teacher" || u.role === "admin", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "title", label: "Title", type: "text", required: true },
      { name: "instructions", label: "Instructions", type: "textarea" },
      { name: "due_date", label: "Due date", type: "date", required: true },
      { name: "max_marks", label: "Max marks", type: "number", default: 100 },
      { name: "attempt_limit", label: "Attempt limit", type: "number", default: 1 },
      { name: "is_published", label: "Published", type: "checkbox", default: false },
    ],
    list: ["title","course_title","teacher_name","due_date","max_marks","is_published"],
  },
  results: {
    label: "Result",
    endpoint: "/api/admin/results/",
    fields: [
      { name: "learner", label: "Learner", type: "ref", ref: "users", refFilter: (u) => u.role === "learner", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "course", label: "Course", type: "ref", ref: "courses", optionLabel: "title", optionValue: "id", required: true },
      { name: "title", label: "Title", type: "text", required: true },
      { name: "score", label: "Score", type: "number" },
      { name: "feedback", label: "Feedback", type: "textarea" },
      { name: "released", label: "Released", type: "checkbox", default: false },
    ],
    list: ["learner_name","course_title","title","score","released","created_at"],
  },
  "parent-links": {
    label: "Parent link",
    endpoint: "/api/admin/parent-links/",
    fields: [
      { name: "parent", label: "Parent / guardian", type: "ref", ref: "users", refFilter: (u) => u.role === "parent", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "learner", label: "Learner", type: "ref", ref: "users", refFilter: (u) => u.role === "learner", optionLabel: "full_name", optionValue: "id", required: true },
      { name: "relationship", label: "Relationship", type: "select", options: [["mother","Mother"],["father","Father"],["guardian","Guardian"],["grandparent","Grandparent"]], required: true },
      { name: "is_active", label: "Active", type: "checkbox", default: true },
    ],
    list: ["parent_name","learner_name","relationship","is_active","created_at"],
  },
  announcements: {
    label: "Announcement",
    endpoint: "/api/admin/announcements/",
    fields: [
      { name: "title", label: "Title", type: "text", required: true },
      { name: "message", label: "Announcement text", type: "textarea", required: true },
      { name: "link", label: "Link", type: "text", placeholder: "/learning-resources" },
      { name: "link_label", label: "Link label", type: "text", placeholder: "View resources" },
      { name: "starts_at", label: "Starts", type: "datetime-local" },
      { name: "ends_at", label: "Ends", type: "datetime-local" },
      { name: "is_active", label: "Active", type: "checkbox", default: true },
    ],
    list: ["title","message","link_label","is_active","created_at"],
  },
  promotions: {
    label: "Promotional slide",
    endpoint: "/api/admin/promotions/",
    fields: [
      { name: "title", label: "Title", type: "text", required: true },
      { name: "subtitle", label: "Description", type: "textarea" },
      { name: "image", label: "Image", type: "file", createRequired: true },
      { name: "link", label: "Link", type: "text", placeholder: "/learning-resources" },
      { name: "link_label", label: "Button label", type: "text", placeholder: "View details" },
      { name: "order_number", label: "Display order", type: "number", default: 0 },
      { name: "is_active", label: "Active", type: "checkbox", default: true },
    ],
    list: ["title","subtitle","order_number","is_active","created_at"],
  },
  "contact-messages": {
    label: "Contact message",
    endpoint: "/api/admin/contact-messages/",
    allowCreate: false,
    fields: [
      { name: "name", label: "Name", type: "text" },
      { name: "email", label: "Email", type: "email" },
      { name: "phone", label: "Phone", type: "text" },
      { name: "topic", label: "Topic", type: "text" },
      { name: "message", label: "Message", type: "textarea" },
      { name: "status", label: "Status", type: "select", options: [["new","New"],["reviewing","Reviewing"],["resolved","Resolved"],["closed","Closed"]], default: "new" },
      { name: "replied_at", label: "Replied at", type: "text", placeholder: "Optional timestamp" },
    ],
    list: ["name","email","topic","status","created_at","replied_at"],
  },
  logs: {
    label: "Activity log",
    endpoint: "/api/admin/activity-logs/",
    fields: [
      { name: "action", label: "Action", type: "text", required: true },
      { name: "details", label: "Details (JSON)", type: "textarea", json: true, placeholder: '{"key":"value"}' },
    ],
    list: ["created_at","actor_name","action","details"],
    allowEdit: false,
    allowCreate: false,
    allowDelete: false,
  },
};

function parsePortalLocation(pathname, base) {
  const remainder = pathname.slice(base.length).replace(/^\/+|\/+$/g, "");
  if (!remainder) return { section: "dashboard", id: null };
  const [section, id] = remainder.split("/");
  return { section: section || "dashboard", id: id || null };
}
function normaliseRows(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}
function buildQuery(params) {
  const search = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value) search.set(key, value);
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}
function titleForSection(config, section) {
  if (section === "dashboard") return config.title;
  if (section === "profile") return pair(portalCopy.learner.profile, "My Profile").title;
  const entry = config.copy[section] || config.copy[section.replace(/-/g, "_")];
  if (entry) return pair(entry, section).title;
  return section.replace(/[-_]/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}
function textForSection(config, section) {
  if (section === "dashboard") return config.intro;
  if (section === "profile") return pair(portalCopy.learner.profile, "My Profile").text;
  const entry = config.copy[section] || config.copy[section.replace(/-/g, "_")];
  if (entry) return pair(entry, section).text;
  return "";
}
function labelFromKey(key, labels, index = 0) {
  if (labels) {
    if (Array.isArray(labels) && labels[index]) return labels[index];
    if (!Array.isArray(labels) && Object.prototype.hasOwnProperty.call(labels, key)) return labels[key];
  }
  return key.replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}
function hasSummaryLabel(key, labels) {
  if (!labels || Array.isArray(labels)) return true;
  return Object.prototype.hasOwnProperty.call(labels, key);
}
function displayValue(value) {
  if (value === null || value === undefined || value === "") return "Not available";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") {
    try { return JSON.stringify(value); } catch { return String(value); }
  }
  return String(value);
}
function formatDate(value) {
  if (!value) return "Not available";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleString();
}

const SUMMARY_LINKS = {
  admin: {
    institutions: "institutions",
    users: "users",
    subjects: "curriculum",
    courses: "courses",
    resources: "library",
    published_resources: "library",
    published_courses: "courses",
    enrolments: "enrolments",
    assignments: "assignments",
    assessments: "assessments",
    parent_links: "parent-links",
    activity_logs: "logs",
  },
  learner: {
    my_courses: "courses",
    tasks_due: "assignments",
    assessments: "assessments",
    completed_activities: "progress",
  },
  teacher: {
    my_classes: "classes",
    learners: "progress",
    assignments_to_review: "marking",
    upcoming_assessments: "assessments",
  },
  school_admin: {
    learners: "learners",
    teachers: "teachers",
    classes: "classes",
    subjects: "subjects",
    enrolments: "enrolments",
  },
  parent: {
    linked_learners: "dashboard",
  },
};

const DETAIL_LINKS = {
  admin: { recent_activity: "logs", work_to_review: "assignments", upcoming_work: "assignments" },
  learner: { upcoming_work: "assignments", recent_activity: "progress", work_to_review: "assignments" },
  teacher: { upcoming_work: "assessments", recent_activity: "progress", work_to_review: "marking" },
  school_admin: { upcoming_work: "classes", recent_activity: "enrolments", work_to_review: "enrolments" },
  parent: { upcoming_work: "assignments", recent_activity: "progress", work_to_review: "assignments" },
};

function RecordList({ rows, onEdit, onDelete, resource, rowLink }) {
  const navigate = useNavigate();
  if (!rows.length) return null;
  const hidden = new Set(["assignment_detail", "assessment_detail", "course_detail", "submission_file", "password"]);
  const preferred = resource?.list;
  const keys = (preferred && preferred.filter((k) => k in rows[0])) || Object.keys(rows[0]).filter((key) => !hidden.has(key));
  const hasActions = Boolean(onEdit || onDelete);
  return (
    <div className="data-table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            {keys.map((key) => <th key={key}>{labelFromKey(key)}</th>)}
            {hasActions ? <th>Actions</th> : null}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => {
            const link = typeof rowLink === "function" ? rowLink(row) : rowLink;
            const clickable = Boolean(link || onEdit);
            const openRow = () => {
              if (link) { navigate(link); return; }
              if (onEdit) onEdit(row);
            };
            return (
              <tr key={row.id || index} className={clickable ? "row-clickable" : ""} onClick={clickable ? openRow : undefined}>
                {keys.map((key, i) => (
                  <td key={key}>
                    {i === 0 && link ? (
                      <Link className="table-link" to={link} onClick={(e) => e.stopPropagation()}>{key === "status" ? <span className={`status-pill is-${String(row[key]).replace(/\s+/g, "_")}`}>{displayValue(row[key])}</span> : key.includes("date") || key.includes("_at") ? formatDate(row[key]) : displayValue(row[key])}</Link>
                    ) : i === 0 && onEdit ? (
                      <button type="button" className="table-link table-link-button" onClick={(e) => { e.stopPropagation(); onEdit(row); }}>{key === "status" ? <span className={`status-pill is-${String(row[key]).replace(/\s+/g, "_")}`}>{displayValue(row[key])}</span> : key.includes("date") || key.includes("_at") ? formatDate(row[key]) : displayValue(row[key])}</button>
                    ) : key === "status" ? (
                      <span className={`status-pill is-${String(row[key]).replace(/\s+/g, "_")}`}>{displayValue(row[key])}</span>
                    ) : key.includes("date") || key.includes("_at") ? formatDate(row[key]) : displayValue(row[key])}
                  </td>
                ))}
                {hasActions ? (
                  <td className="table-actions">
                    {onEdit ? <button type="button" className="button button-secondary button-small" onClick={(e) => { e.stopPropagation(); onEdit(row); }}>Edit</button> : null}
                    {onDelete ? <button type="button" className="button button-danger button-small" onClick={(e) => { e.stopPropagation(); onDelete(row); }}>Delete</button> : null}
                  </td>
                ) : null}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

const CHART_COLORS = ["#435ebe", "#57caeb", "#5ddab4", "#ff7976", "#f6c343"];

function ChartPanel({ title, action, children }) {
  return (
    <section className="portal-panel chart-panel">
      <div className="panel-head">
        <h3>{title}</h3>
        {action || null}
      </div>
      {children}
    </section>
  );
}

function HorizontalBars({ items }) {
  const max = Math.max(...items.map((item) => item.value), 1);
  return (
    <div className="bar-chart">
      {items.map((item, index) => {
        const row = (
          <>
            <span className="bar-label">{item.label}</span>
            <span className="bar-track">
              <span className="bar-fill" style={{ width: `${Math.round((item.value / max) * 100)}%`, background: CHART_COLORS[index % CHART_COLORS.length] }} />
            </span>
            <strong className="bar-value">{item.value}</strong>
          </>
        );
        return item.to ? (
          <Link key={item.label} to={item.to} className="bar-row bar-row-link">{row}</Link>
        ) : (
          <div key={item.label} className="bar-row">{row}</div>
        );
      })}
    </div>
  );
}

function OverviewChart({ data, labels, base, role }) {
  const linkMap = SUMMARY_LINKS[role] || {};
  const items = Object.entries(data)
    .filter(([key, value]) => typeof value === "number" && hasSummaryLabel(key, labels))
    .map(([key, value]) => {
      const section = linkMap[key];
      return {
        label: labelFromKey(key, labels),
        value,
        to: section ? (section === "dashboard" ? base : `${base}/${section}`) : null,
      };
    });
  if (!items.length) return null;
  return (
    <ChartPanel title="Overview">
      <HorizontalBars items={items} />
    </ChartPanel>
  );
}

function ColumnChart({ items }) {
  const max = Math.max(...items.map((item) => item.count), 1);
  return (
    <div className="column-chart" role="img" aria-label="Activity in the last seven days">
      {items.map((item) => (
        <div className="column-item" key={item.date}>
          <span className="column-value">{item.count}</span>
          <div className="column-track">
            <span className="column-fill" style={{ height: `${Math.round((item.count / max) * 100)}%` }} />
          </div>
          <span className="column-label">{item.label}</span>
        </div>
      ))}
    </div>
  );
}

function DonutChart({ items, total }) {
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;
  return (
    <div className="donut-wrap">
      <svg className="donut-svg" viewBox="0 0 140 140" role="img" aria-label="Users by role">
        <circle cx="70" cy="70" r={radius} fill="none" stroke="#edf0f7" strokeWidth="18" />
        {items.map((item, index) => {
          if (!item.value) return null;
          const length = (item.value / total) * circumference;
          const dash = `${length} ${circumference - length}`;
          const circle = (
            <circle
              key={item.label}
              cx="70"
              cy="70"
              r={radius}
              fill="none"
              stroke={CHART_COLORS[index % CHART_COLORS.length]}
              strokeWidth="18"
              strokeDasharray={dash}
              strokeDashoffset={-offset}
              transform="rotate(-90 70 70)"
            />
          );
          offset += length;
          return circle;
        })}
        <text x="70" y="66" textAnchor="middle" className="donut-total">{total}</text>
        <text x="70" y="84" textAnchor="middle" className="donut-caption">users</text>
      </svg>
      <ul className="donut-legend">
        {items.map((item, index) => (
          <li key={item.label}>
            <Link to={item.to} className="chart-legend-link">
              <span className="chart-dot" style={{ background: CHART_COLORS[index % CHART_COLORS.length] }} />
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

function StatusSplitChart({ groups }) {
  return (
    <div className="status-chart">
      {groups.map((group) => {
        const total = group.published + group.draft;
        const publishedPct = total ? Math.round((group.published / total) * 100) : 0;
        return (
          <Link to={group.to} key={group.label} className="status-row">
            <div className="status-row-head">
              <span className="status-row-label">{group.label}</span>
              <span className="status-row-meta">{group.published} published / {group.draft} draft</span>
            </div>
            <span className="status-track" aria-hidden="true">
              <span className="status-fill" style={{ width: `${publishedPct}%` }} />
            </span>
          </Link>
        );
      })}
    </div>
  );
}

function AdminCharts({ data, base }) {
  const userItems = (data.users_by_role || []).map((item) => ({
    label: item.label,
    value: item.count,
    to: `${base}/users`,
  }));
  const totalUsers = userItems.reduce((sum, item) => sum + item.value, 0);
  const trendItems = data.activity_trend || [];
  const statusGroups = [
    {
      label: "Courses",
      published: data.published_courses || 0,
      draft: Math.max((data.courses || 0) - (data.published_courses || 0), 0),
      to: `${base}/courses`,
    },
    {
      label: "Library resources",
      published: data.published_resources || 0,
      draft: Math.max((data.resources || 0) - (data.published_resources || 0), 0),
      to: `${base}/library`,
    },
  ];
  return (
    <div className="chart-grid">
      <ChartPanel title="Activity (last 7 days)" action={<Link className="text-link" to={`${base}/logs`}>View logs</Link>}>
        {trendItems.length ? <ColumnChart items={trendItems} /> : <p className="muted">No activity data yet.</p>}
      </ChartPanel>
      <ChartPanel title="Users by role" action={<Link className="text-link" to={`${base}/users`}>View users</Link>}>
        {userItems.length ? <DonutChart items={userItems} total={totalUsers} /> : <p className="muted">No user data yet.</p>}
      </ChartPanel>
      <ChartPanel title="Content status" action={<Link className="text-link" to={`${base}/courses`}>View courses</Link>}>
        <StatusSplitChart groups={statusGroups} />
      </ChartPanel>
    </div>
  );
}

function DashboardSummary({ data, labels, base, role }) {
  const entries = Object.entries(data).filter(
    ([key, value]) => typeof value === "number" && hasSummaryLabel(key, labels)
  );
  if (!entries.length) return null;
  const linkMap = SUMMARY_LINKS[role] || {};
  return (
    <div className="summary-grid">
      {entries.map(([key, value], index) => {
        const section = linkMap[key];
        const to = section ? (section === "dashboard" ? base : `${base}/${section}`) : base;
        const label = labelFromKey(key, labels);
        return (
          <Link className="summary-card summary-card-link" key={key} to={to}>
            <div className="summary-card-row">
              <div className={`summary-icon summary-icon-${(index % 4) + 1}`} aria-hidden="true">
                <span>{String(label).slice(0, 1)}</span>
              </div>
              <div className="summary-card-body">
                <span className="summary-label">{label}</span>
                <strong className="summary-value">{value}</strong>
              </div>
            </div>
          </Link>
        );
      })}
    </div>
  );
}

function DashboardDetails({ data, base, role }) {
  const sections = [
    ["upcoming_work", "What's coming up"],
    ["recent_activity", "Recent learning activity"],
    ["work_to_review", "Work to review"],
  ];
  const linkMap = DETAIL_LINKS[role] || {};
  return (
    <>
      {sections.map(([key, heading]) => {
        if (!Array.isArray(data[key]) || !data[key].length) return null;
        const section = linkMap[key];
        const to = section ? (section === "dashboard" ? base : `${base}/${section}`) : null;
        return (
          <section className="portal-panel" key={key}>
            <div className="panel-head">
              <h3>{heading}</h3>
              {to ? <Link className="text-link" to={to}>View all</Link> : null}
            </div>
            <RecordList rows={data[key]} rowLink={to} />
          </section>
        );
      })}
      {data.detail ? <p className="notice">{data.detail}</p> : null}
    </>
  );
}
function initialFormValue(field) {
  if (field.type === "checkbox") return field.default ?? false;
  if (field.type === "number") return field.default ?? "";
  return field.default ?? "";
}
function buildInitial(resource, row) {
  const out = {};
  for (const field of resource.fields) {
    if (row && row[field.name] !== undefined && row[field.name] !== null) {
      if (field.type === "checkbox") out[field.name] = Boolean(row[field.name]);
      else if (field.json) out[field.name] = typeof row[field.name] === "string" ? row[field.name] : JSON.stringify(row[field.name], null, 2);
      else out[field.name] = row[field.name];
    } else {
      out[field.name] = initialFormValue(field);
    }
  }
  return out;
}
function payloadFor(resource, form, isEdit) {
  const payload = {};
  for (const field of resource.fields) {
    let value = form[field.name];
    if (field.type === "file") continue;
    if (field.type === "password") {
      if (value) payload[field.name] = value;
      else if (field.createRequired && !isEdit) payload[field.name] = value;
      continue;
    }
    if (field.type === "number") {
      payload[field.name] = value === "" || value === null ? null : Number(value);
      continue;
    }
    if (field.json) {
      if (value === "" || value === null) { payload[field.name] = {}; continue; }
      try { payload[field.name] = JSON.parse(value); } catch { throw new Error(`Field "${field.label}" must be valid JSON.`); }
      continue;
    }
    if (field.type === "ref") {
      payload[field.name] = value === "" ? null : Number(value);
      continue;
    }
    payload[field.name] = value === "" ? "" : value;
  }
  return payload;
}

function AdminManager({ resourceKey }) {
  const resource = ADMIN_RESOURCES[resourceKey];
  const [rows, setRows] = useState([]);
  const [refs, setRefs] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editing, setEditing] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(() => buildInitial(resource, null));
  const [saving, setSaving] = useState(false);
  const [query, setQuery] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const refKeys = [...new Set(resource.fields.filter((f) => f.type === "ref").map((f) => f.ref))];
      const [main, ...refResults] = await Promise.all([
        api.get(resource.endpoint),
        ...refKeys.map((key) => api.get(ADMIN_RESOURCES[key].endpoint)),
      ]);
      setRows(normaliseRows(main));
      const nextRefs = {};
      refKeys.forEach((key, i) => { nextRefs[key] = normaliseRows(refResults[i]); });
      setRefs(nextRefs);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setEditing(null);
    setShowForm(false);
    setForm(buildInitial(resource, null));
    setNotice("");
    setQuery("");
    load();
  }, [resourceKey]);

  const openCreate = () => { setEditing(null); setForm(buildInitial(resource, null)); setShowForm(true); setError(""); setNotice(""); };
  const openEdit = (row) => { setEditing(row); setForm(buildInitial(resource, row)); setShowForm(true); setError(""); setNotice(""); window.scrollTo({ top: 0, behavior: "smooth" }); };
  const closeForm = () => { setEditing(null); setShowForm(false); setForm(buildInitial(resource, null)); };

  const onChange = (field, value) => setForm((prev) => ({ ...prev, [field.name]: value }));

  const save = async (event) => {
    event.preventDefault();
    setSaving(true); setError(""); setNotice("");
    try {
      if (
        !editing &&
        resource.fields.some(
          (field) => field.createRequired && field.type === "file" && !(form[field.name] instanceof File)
        )
      ) {
        throw new Error("Choose an image before creating this record.");
      }
      const payload = payloadFor(resource, form, Boolean(editing));
      const hasFiles = resource.fields.some((field) => field.type === "file" && form[field.name] instanceof File);
      let requestPayload = payload;
      if (hasFiles) {
        requestPayload = new FormData();
        Object.entries(payload).forEach(([key, value]) => {
          if (value !== null && value !== undefined) requestPayload.append(key, typeof value === "boolean" ? String(value) : value);
        });
        resource.fields.forEach((field) => {
          if (field.type === "file" && form[field.name] instanceof File) {
            requestPayload.append(field.name, form[field.name]);
          }
        });
      }
      if (editing) {
        await api.patch(`${resource.endpoint}${editing.id}/`, requestPayload);
        setNotice(`${resource.label} updated.`);
      } else {
        await api.post(resource.endpoint, requestPayload);
        setNotice(`${resource.label} created.`);
      }
      closeForm();
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const remove = async (row) => {
    const label = row.title || row.name || row.full_name || row.action || `#${row.id}`;
    if (!window.confirm(`Delete ${resource.label.toLowerCase()} "${label}"? This cannot be undone.`)) return;
    setError(""); setNotice("");
    try {
      await api.delete(`${resource.endpoint}${row.id}/`);
      setNotice(`${resource.label} deleted.`);
      if (editing?.id === row.id) closeForm();
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const filtered = rows.filter((row) => {
    if (!query.trim()) return true;
    const q = query.toLowerCase();
    return Object.values(row).some((v) => String(v ?? "").toLowerCase().includes(q));
  });

  return (
    <div className="admin-manager">
      <div className="manager-toolbar">
        <div>
          <p className="manager-count">{rows.length} record{rows.length === 1 ? "" : "s"}</p>
        </div>
        <div className="manager-toolbar-actions">
          <label className="manager-search">
            <span className="sr-only">Search records</span>
            <input type="search" placeholder={`Search ${resource.label.toLowerCase()}s…`} value={query} onChange={(e) => setQuery(e.target.value)} />
          </label>
          {resource.allowCreate === false ? null : (
            <button type="button" className="button button-primary" onClick={openCreate}>Add {resource.label.toLowerCase()}</button>
          )}
        </div>
      </div>

      {notice ? <p className="notice is-success" role="status">{notice}</p> : null}
      {error ? <p className="notice is-error" role="alert">{error}</p> : null}

      {showForm ? (
        <form className="admin-form portal-panel" onSubmit={save}>
          <div className="panel-head">
            <div>
              <p className="eyebrow">{editing ? "Edit record" : "New record"}</p>
              <h3>{editing ? `Edit ${resource.label.toLowerCase()}` : `Add ${resource.label.toLowerCase()}`}</h3>
            </div>
          </div>
          <div className="admin-form-grid">
            {resource.fields.map((field) => {
              if (field.type === "file") {
                return (
                  <label key={field.name} className="admin-field">
                    <span>{field.label}</span>
                    <input
                      type="file"
                      accept="image/*"
                      required={Boolean(field.createRequired && !editing)}
                      onChange={(event) => onChange(field, event.target.files?.[0] || null)}
                    />
                  </label>
                );
              }
              if (field.type === "checkbox") {
                return (
                  <label key={field.name} className="checkbox-row admin-field">
                    <input type="checkbox" checked={Boolean(form[field.name])} onChange={(e) => onChange(field, e.target.checked)} />
                    <span>{field.label}</span>
                  </label>
                );
              }
              const common = {
                id: `f-${resourceKey}-${field.name}`,
                value: form[field.name] ?? "",
                onChange: (e) => onChange(field, e.target.value),
                required: Boolean(field.required || (field.createRequired && !editing)),
                placeholder: field.placeholder || "",
              };
              let control;
              if (field.type === "textarea") control = <textarea {...common} rows={field.json ? 5 : 4} />;
              else if (field.type === "select") {
                control = (
                  <select {...common}>
                    <option value="">Select…</option>
                    {field.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </select>
                );
              } else if (field.type === "ref") {
                const options = (refs[field.ref] || []).filter((r) => (field.refFilter ? field.refFilter(r) : true));
                control = (
                  <select {...common}>
                    <option value="">Select…</option>
                    {options.map((r) => <option key={r[field.optionValue]} value={r[field.optionValue]}>{r[field.optionLabel] || r.name || r.title || `#${r.id}`}</option>)}
                  </select>
                );
              } else {
                control = <input {...common} type={field.type === "number" ? "number" : field.type === "date" ? "date" : field.type === "datetime-local" ? "datetime-local" : field.type === "password" ? "password" : field.type === "email" ? "email" : "text"} step={field.type === "number" ? "any" : undefined} />;
              }
              return (
                <label key={field.name} className={`admin-field ${field.type === "textarea" ? "admin-field-full" : ""}`}>
                  <span>{field.label}{field.required || (field.createRequired && !editing) ? " *" : ""}</span>
                  {control}
                </label>
              );
            })}
          </div>
          <div className="portal-actions">
            <button type="submit" className="button button-primary" disabled={saving}>{saving ? "Saving…" : editing ? "Save changes" : `Create ${resource.label.toLowerCase()}`}</button>
            <button type="button" className="button button-secondary" onClick={closeForm} disabled={saving}>Cancel</button>
          </div>
        </form>
      ) : null}

      <section className="portal-panel">
        <div className="panel-head">
          <h3>{resource.label} records</h3>
          {loading ? <span className="muted">Loading…</span> : null}
        </div>
        {!loading && !filtered.length ? (
          <div className="empty-state">
            <h3>{rows.length ? "No matching records" : `No ${resource.label.toLowerCase()} records yet`}</h3>
            <p>{rows.length ? "Try a different search." : `Use "Add ${resource.label.toLowerCase()}" to create the first record.`}</p>
          </div>
        ) : (
          <RecordList rows={filtered} resource={resource} onEdit={resource.allowEdit === false ? null : openEdit} onDelete={resource.allowDelete === false ? null : remove} />
        )}
      </section>
    </div>
  );
}
function LearnerAssignments({ rows, refresh }) {
  const [drafts, setDrafts] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);
  const submit = async (row, action) => {
    setError(""); setBusy(`${row.id}-${action}`);
    const form = new FormData();
    form.append("action", action);
    form.append("submission_text", drafts[row.id] || "");
    const file = document.getElementById(`assignment-file-${row.id}`)?.files?.[0];
    if (file) form.append("submission_file", file);
    try { await api.post(`/api/learner/assignments/${row.assignment}/`, form); await refresh(); }
    catch (requestError) { setError(requestError.message); } finally { setBusy(null); }
  };
  const locked = (status) => ["submitted", "returned", "graded"].includes(status);
  return (
    <div className="submission-list">
      {error ? <p className="notice is-error" role="alert">{error}</p> : null}
      {rows.map((row) => {
        const detail = row.assignment_detail || {};
        return (
          <article key={row.id} className="portal-panel">
            <div>
              <p className="eyebrow">{detail.course_title || "Assignment"}</p>
              <h3>{detail.title || "Assignment"}</h3>
              <p>{detail.instructions}</p>
              <p>Due: {displayValue(detail.due_date)}  |  Status: <span className={`status-pill is-${row.status}`}>{displayValue(row.status)}</span></p>
              {row.feedback ? <p><strong>Feedback:</strong> {row.feedback}</p> : null}
            </div>
            <div className="inline-form">
              <label htmlFor={`assignment-text-${row.id}`}>Your response</label>
              <textarea id={`assignment-text-${row.id}`} value={drafts[row.id] ?? row.submission_text ?? ""} onChange={(e) => setDrafts((p) => ({ ...p, [row.id]: e.target.value }))} disabled={locked(row.status)} />
              <label htmlFor={`assignment-file-${row.id}`}>Attachment (optional)</label>
              <input id={`assignment-file-${row.id}`} type="file" disabled={locked(row.status)} />
              <div className="portal-actions">
                <button className="button button-secondary button-small" type="button" disabled={locked(row.status) || busy === `${row.id}-draft`} onClick={() => submit(row, "draft")}>Save draft</button>
                <button className="button button-primary button-small" type="button" disabled={locked(row.status) || busy === `${row.id}-submit`} onClick={() => submit(row, "submit")}>Submit assignment</button>
              </div>
            </div>
          </article>
        );
      })}
    </div>
  );
}

function TeacherMarking({ rows, refresh }) {
  const [grades, setGrades] = useState({});
  const [feedback, setFeedback] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);
  const save = async (row, returnToLearner) => {
    setError(""); setBusy(`${row.id}-${returnToLearner ? "return" : "save"}`);
    try {
      await api.post(`/api/teacher/marking/${row.id}/`, { grade: grades[row.id] ?? row.grade ?? "", feedback: feedback[row.id] ?? row.feedback ?? "", return_to_learner: returnToLearner });
      await refresh();
    } catch (e) { setError(e.message); } finally { setBusy(null); }
  };
  if (!rows.length) return <div className="empty-state"><h3>No submissions are waiting for marking.</h3><p><Link className="text-link" to="/portal/teacher/assignments">View assignments</Link></p></div>;
  return (
    <div className="submission-list">
      {error ? <p className="notice is-error" role="alert">{error}</p> : null}
      {rows.map((row) => (
        <article key={row.id} className="portal-panel">
          <div>
            <p className="eyebrow">{row.assignment_detail?.course_title || "Submission"}</p>
            <h3>{row.assignment_detail?.title || "Assignment"}</h3>
            <p>Learner: {displayValue(row.learner_name || row.learner)}</p>
            <p>{row.submission_text}</p>
            {row.submission_file_url ? <p><a href={row.submission_file_url} target="_blank" rel="noreferrer">Open attachment</a></p> : null}
          </div>
          <div className="inline-form">
            <label htmlFor={`grade-${row.id}`}>Result</label>
            <input id={`grade-${row.id}`} type="number" step="0.01" value={grades[row.id] ?? row.grade ?? ""} onChange={(e) => setGrades((p) => ({ ...p, [row.id]: e.target.value }))} />
            <label htmlFor={`feedback-${row.id}`}>Feedback for learner</label>
            <textarea id={`feedback-${row.id}`} value={feedback[row.id] ?? row.feedback ?? ""} onChange={(e) => setFeedback((p) => ({ ...p, [row.id]: e.target.value }))} />
            <div className="portal-actions">
              <button className="button button-secondary button-small" type="button" disabled={busy === `${row.id}-save`} onClick={() => save(row, false)}>Save assessment</button>
              <button className="button button-primary button-small" type="button" disabled={busy === `${row.id}-return`} onClick={() => save(row, true)}>Return to learner</button>
            </div>
          </div>
        </article>
      ))}
    </div>
  );
}

function SectionView({ config, section, routeId, dashboardPeriod, setDashboardPeriod }) {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const endpoint = config.endpoints[section];
  const staticEntry = STATIC_SCHOOL_SECTIONS[section];

  useEffect(() => {
    if (!endpoint || section === "profile" || (section === "courses" && routeId) || section === "marking" || section === "teaching-assignments" || section === "learner-progress") {
      setData(null);
      setError("");
      return undefined;
    }
    let active = true;
    setData(null); setError("");
    const params = section === "dashboard" && dashboardPeriod ? dashboardPeriod : undefined;
    api.get(endpoint, params).then((result) => { if (active) setData(result); }).catch((e) => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [endpoint, refreshKey, section, routeId, dashboardPeriod?.start, dashboardPeriod?.end]);

  const title = titleForSection(config, section);
  const text = textForSection(config, section);
  const rows = normaliseRows(data);
  const refresh = () => setRefreshKey((v) => v + 1);

  const role = config.role;
  const sectionLink = (slug) => (slug === "dashboard" ? config.base : `${config.base}/${slug}`);
  let content;
  if (staticEntry) {
    const entry = pair(staticEntry, "");
    content = <section className="portal-panel"><p>{entry.text}</p><p className="notice">No records are displayed here. Manage this area through the approved KLB administration process.</p></section>;
  } else if (error) content = <p className="notice is-error" role="alert">{error}</p>;
  else if (section === "profile") content = <AccountProfile />;
  else if (!data) content = <div className="portal-panel"><p className="muted">Loading…</p></div>;
  else if (section === "dashboard") {
    const charts = role === "admin"
      ? <AdminCharts data={data} base={config.base} />
      : <OverviewChart data={data} labels={config.summary} base={config.base} role={role} />;
    content = (
      <>
        <PortalDashboardWelcome role={role} name={user?.full_name} base={config.base} />
        <DashboardSummary data={data} labels={config.summary} base={config.base} role={role} />
        {charts}
        <DashboardDetails data={data} base={config.base} role={role} />
      </>
    );
  }
  else if (section === "assignments" && role === "learner") content = rows.length ? <LearnerAssignments rows={rows} refresh={refresh} /> : <div className="empty-state"><h3>You have no tasks due</h3><p>There are no outstanding tasks shown for your account at the moment.</p><p><Link className="text-link" to={config.base}>Go to dashboard</Link></p></div>;
  else if (section === "marking") content = <TeacherMarking rows={rows} refresh={refresh} />;
  else if (section === "results" && role === "learner") content = rows.length ? <RecordList rows={rows} rowLink={sectionLink("results")} /> : <div className="empty-state"><h3>{portalCopy.learner.resultsEmpty}</h3><p>{portalCopy.learner.resultNote}</p></div>;
  else if (section === "reports" && role === "teacher" && data?.reports) content = (<section className="portal-panel"><p className="notice">{data.detail}</p><p className="caution">{data.privacy_note}</p></section>);
  else if (rows.length) {
    const rowLink = role === "teacher" && section === "classes" ? sectionLink("lessons")
      : role === "teacher" && section === "subjects" ? sectionLink("lessons")
      : role === "teacher" && section === "assignments" ? sectionLink("marking")
      : role === "teacher" && section === "progress" ? sectionLink("progress")
      : role === "learner" && section === "courses" ? sectionLink("assignments")
      : role === "learner" && section === "subjects" ? sectionLink("courses")
      : role === "school_admin" ? sectionLink(section === "teachers" ? "classes" : "enrolments")
      : sectionLink(section);
    content = <section className="portal-panel"><RecordList rows={rows} rowLink={rowLink} /></section>;
  }
  else content = <div className="empty-state"><h3>Nothing to show</h3><p>There are no records available in this section at the moment.</p><p><Link className="text-link" to={config.base}>Go to dashboard</Link></p></div>;

  return (
    <>
      <div className="portal-page-head">
        <div>
          <h2>{title}</h2>
          {text ? <p className="lead portal-lead">{text}</p> : null}
        </div>
      </div>
      {content}
      {section === "library" ? <p className="caution">The presence of a resource on KLB Learn does not, by itself, mean that it has been approved for every curriculum, grade or subject. Check the individual resource details.</p> : null}
    </>
  );
}

function BrandContentManager() {
  const { settings, setSettings } = useSiteSettings();
  const toast = useToast();
  const [form, setForm] = useState({
    brand_name: settings.brand_name || "",
    organization_name: settings.organization_name || "",
    account_action_label: settings.account_action_label || "Sign In",
    home_heading: settings.home_heading || "",
    home_supporting: settings.home_supporting || "",
    home_primary_cta: settings.home_primary_cta || "Sign In",
    home_secondary_cta: settings.home_secondary_cta || "Explore Learning Resources",
    footer_intro: settings.footer_intro || "",
    footer_institutional: settings.footer_institutional || "",
    support_email: settings.support_email || "",
    support_phone: settings.support_phone || "",
    marquee_text: settings.marquee_text || "",
    marquee_enabled: Boolean(settings.marquee_enabled),
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setForm((current) => ({
      ...current,
      brand_name: settings.brand_name || "",
      organization_name: settings.organization_name || "",
      account_action_label: settings.account_action_label || "Sign In",
      home_heading: settings.home_heading || "",
      home_supporting: settings.home_supporting || "",
      home_primary_cta: settings.home_primary_cta || "Sign In",
      home_secondary_cta: settings.home_secondary_cta || "Explore Learning Resources",
      footer_intro: settings.footer_intro || "",
      footer_institutional: settings.footer_institutional || "",
      support_email: settings.support_email || "",
      support_phone: settings.support_phone || "",
      marquee_text: settings.marquee_text || "",
      marquee_enabled: Boolean(settings.marquee_enabled),
    }));
  }, [settings]);

  const change = (event) => {
    const { name, value, type, checked } = event.target;
    setForm((current) => ({ ...current, [name]: type === "checkbox" ? checked : value }));
  };

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      const payload = new FormData();
      Object.entries(form).forEach(([key, value]) => payload.append(key, typeof value === "boolean" ? String(value) : value));
      ["logo", "favicon", "hero_image"].forEach((name) => {
        const input = document.getElementById(`site-setting-${name}`);
        if (input?.files?.[0]) payload.append(name, input.files[0]);
      });
      const data = await api.patch("/api/admin/site-settings/", payload);
      setSettings((current) => ({ ...current, ...data }));
      toast.success("Brand and public content updated.");
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="site-settings-layout">
      <form className="admin-form portal-panel" onSubmit={submit}>
        <div className="panel-head">
          <div>
            <p className="eyebrow">Public website</p>
            <h3>Brand and public content</h3>
          </div>
        </div>
        <div className="admin-form-grid">
          <label className="admin-field"><span>Platform name</span><input name="brand_name" value={form.brand_name} onChange={change} required /></label>
          <label className="admin-field"><span>Organisation name</span><input name="organization_name" value={form.organization_name} onChange={change} required /></label>
          <label className="admin-field"><span>Sign-in button text</span><input name="account_action_label" value={form.account_action_label} onChange={change} /></label>
          <label className="admin-field admin-field-full"><span>Homepage heading</span><input name="home_heading" value={form.home_heading} onChange={change} /></label>
          <label className="admin-field admin-field-full"><span>Homepage introduction</span><textarea name="home_supporting" value={form.home_supporting} onChange={change} rows={3} /></label>
          <label className="admin-field"><span>Primary button text</span><input name="home_primary_cta" value={form.home_primary_cta} onChange={change} /></label>
          <label className="admin-field"><span>Secondary button text</span><input name="home_secondary_cta" value={form.home_secondary_cta} onChange={change} /></label>
          <label className="admin-field"><span>Support email</span><input name="support_email" type="email" value={form.support_email} onChange={change} /></label>
          <label className="admin-field"><span>Support phone</span><input name="support_phone" value={form.support_phone} onChange={change} /></label>
          <label className="admin-field admin-field-full"><span>Footer introduction</span><textarea name="footer_intro" value={form.footer_intro} onChange={change} rows={3} /></label>
          <label className="admin-field admin-field-full"><span>Footer institutional text</span><textarea name="footer_institutional" value={form.footer_institutional} onChange={change} rows={3} /></label>
          <label className="admin-field admin-field-full"><span>Announcement marquee text</span><textarea name="marquee_text" value={form.marquee_text} onChange={change} rows={2} /></label>
          <label className="checkbox-row admin-field admin-field-full"><input name="marquee_enabled" type="checkbox" checked={form.marquee_enabled} onChange={change} /><span>Show announcement marquee on public pages</span></label>
        </div>
        <div className="admin-form-grid admin-media-grid">
          <label className="admin-field"><span>Full logo</span><input id="site-setting-logo" type="file" accept="image/*,.svg" /><small className="muted">Header and footer logo</small></label>
          <label className="admin-field"><span>Favicon</span><input id="site-setting-favicon" type="file" accept="image/*,.svg" /></label>
          <label className="admin-field"><span>Public hero image</span><input id="site-setting-hero_image" type="file" accept="image/*" /></label>
        </div>
        <div className="current-brand-assets">
          {settings.logo_url ? <img src={settings.logo_url} alt="Current logo" /> : null}
          {settings.hero_image_url ? <img src={settings.hero_image_url} alt="Current public hero" /> : null}
        </div>
        <div className="portal-actions"><button className="button button-primary" type="submit" disabled={saving}>{saving ? "Saving..." : "Save brand and content"}</button></div>
      </form>
    </div>
  );
}

function AdminSectionView({ config, section, routeId, dashboardPeriod, setDashboardPeriod }) {
  const resource = ADMIN_RESOURCES[section];
  if (section === "dashboard") return <SectionView config={config} section={section} routeId={routeId} dashboardPeriod={dashboardPeriod} setDashboardPeriod={setDashboardPeriod} />;
  if (section === "profile") return <AccountProfile />;
  if (section === "appearance") {
    return (
      <>
        <div className="portal-page-head">
          <div><h2>Brand and Public Content</h2><p className="lead portal-lead">Manage the platform name, logos, announcement marquee and public footer.</p></div>
        </div>
        <BrandContentManager />
      </>
    );
  }
  if (!resource) return <SectionView config={config} section={section} routeId={routeId} dashboardPeriod={dashboardPeriod} setDashboardPeriod={setDashboardPeriod} />;
  const title = titleForSection(config, section);
  const text = textForSection(config, section);
  return (
    <>
      <div className="portal-page-head">
        <div>
          <h2>{title}</h2>
          {text ? <p className="lead portal-lead">{text}</p> : null}
        </div>
      </div>
      {resourceKeyWarnings(section)}
      <AdminManager key={section} resourceKey={section} />
    </>
  );
}

function resourceKeyWarnings(section) {
  if (section === "users") return <p className="caution">Apply the principle of least privilege when assigning user roles and access. Set a strong password when creating an account.</p>;
  if (section === "library") return <p className="caution">Do not publish a resource until its ownership or licence, metadata, intended audience and any required approval information have been checked.</p>;
  if (section === "parent-links") return <p className="caution">Parent links are explicit, administrator-created records. Parent visibility is never enabled automatically for an adult learner.</p>;
  if (section === "results") return <p className="caution">Only release results when the responsible teacher or institution has confirmed they are ready to be shared.</p>;
  return null;
}

function ParentContent({ config }) {
  const [learnerId, setLearnerId] = useState(null);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const location = useLocation();
  const section = sectionFromLocation(location.pathname, config.base);

  useEffect(() => {
    let active = true;
    setData(null); setError("");
    const endpoint = section === "dashboard" ? config.endpoints.dashboard : section === "profile" ? config.endpoints.profile : learnerId ? `/api/parent/learners/${learnerId}/${section}/` : null;
    if (!endpoint) return undefined;
    api.get(endpoint).then((result) => {
      if (!active) return;
      setData(result);
      if (section === "dashboard" && !learnerId && result.learners?.length) setLearnerId(result.learners[0].id);
    }).catch((e) => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [config, section, learnerId]);

  const title = titleForSection(config, section);
  const text = textForSection(config, section);
  const rows = normaliseRows(data);

  let content;
  if (error) content = <p className="notice is-error" role="alert">{error}</p>;
  else if (!data) content = <div className="portal-panel"><p className="muted">Loading…</p></div>;
  else if (section === "dashboard") {
    content = (
      <>
        <div className="portal-panel">
          <div className="panel-head"><h3>{portalCopy.parent.learnersText}</h3></div>
          {data.learners?.length ? (
            <div className="child-record">
              {data.learners.map((learner) => (
                <p key={learner.id}>
                  <Link
                    className={`child-select ${learnerId === learner.id ? "is-active" : ""}`}
                    to={`${config.base}/progress`}
                    onClick={() => setLearnerId(learner.id)}
                  >
                    <span className="child-name">{learner.name}</span>
                    <span className="child-meta">{learner.relationship}  |  View progress</span>
                  </Link>
                </p>
              ))}
            </div>
          ) : <div className="empty-state"><h3>{portalCopy.parent.emptyLearners}</h3></div>}
        </div>
        <DashboardDetails data={data} base={config.base} role={config.role} />
      </>
    );
  } else if (section === "profile") content = <section className="portal-panel"><RecordList rows={[data]} /></section>;
  else if (!learnerId) content = <div className="empty-state"><h3>{portalCopy.parent.emptyLearners}</h3><p><Link className="text-link" to={config.base}>Return to the parent dashboard</Link></p></div>;
  else if (section === "results" && !rows.length) content = <div className="empty-state"><h3>{portalCopy.parent.noReleasedResults}</h3></div>;
  else if (rows.length) content = <section className="portal-panel"><RecordList rows={rows} /></section>;
  else content = <div className="empty-state"><h3>Nothing to show</h3><p>{portalCopy.parent.contactGuidance}</p></div>;

  return (
    <>
      <div className="portal-page-head"><div><h2>{title}</h2>{text ? <p className="lead portal-lead">{text}</p> : null}</div></div>
      {content}
      <p className="caution">{portalCopy.parent.accessMessage}</p>
    </>
  );
}

export default function Portal({ role }) {
  const config = ROLE_CONFIG[role];
  const { user, signOut } = useAuth();
  const { settings } = useSiteSettings();
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [navQuery, setNavQuery] = useState("");
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [dashboardPeriod, setDashboardPeriod] = useState({
    start: searchParams.get("start") || "",
    end: searchParams.get("end") || "",
  });
  const { section, id: routeId } = useMemo(() => parsePortalLocation(location.pathname, config.base), [config.base, location.pathname]);
  const workspaceLabel = {
    admin: "Administration",
    learner: "Learner portal",
    teacher: "Teacher portal",
    school_admin: "School administration",
    parent: "Parent portal",
  }[role] || user?.role_label || "Portal";

  const navGroups = useMemo(() => {
    const groupMap = NAV_GROUPS[role] || {};
    const groups = [];
    config.nav.forEach(([slug, label]) => {
      const groupLabel = groupMap[slug] || "Portal";
      let group = groups.find((entry) => entry.label === groupLabel);
      if (!group) {
        group = { label: groupLabel, items: [] };
        groups.push(group);
      }
      group.items.push({
        slug,
        label,
        to: slug === "dashboard" ? config.base : `${config.base}/${slug}`,
      });
    });
    return groups;
  }, [config, role]);

  const activeGroupLabel = useMemo(
    () => navGroups.find((group) => group.items.some((item) => item.slug === section))?.label || null,
    [navGroups, section]
  );
  const [expandedGroups, setExpandedGroups] = useState(() => (activeGroupLabel ? { [activeGroupLabel]: true } : {}));

  useEffect(() => {
    if (!activeGroupLabel) return;
    setExpandedGroups((prev) => (prev[activeGroupLabel] ? prev : { ...prev, [activeGroupLabel]: true }));
  }, [activeGroupLabel]);

  const searching = Boolean(navQuery.trim());
  const toggleGroup = (label) => {
    if (searching) return;
    setExpandedGroups((prev) => ({ ...prev, [label]: !prev[label] }));
  };

  const filteredNavGroups = useMemo(() => {
    const query = navQuery.trim().toLowerCase();
    if (!query) return navGroups;
    return navGroups
      .map((group) => {
        const groupMatches = group.label.toLowerCase().includes(query);
        return {
          ...group,
          items: groupMatches ? group.items : group.items.filter((item) => item.label.toLowerCase().includes(query)),
        };
      })
      .filter((group) => group.items.length);
  }, [navGroups, navQuery]);
  const firstNavMatch = filteredNavGroups[0]?.items[0];

  const onSearchSubmit = (event) => {
    event.preventDefault();
    if (firstNavMatch) {
      navigate(firstNavMatch.to);
      setNavQuery("");
    }
  };

  const onSignOut = async () => { await signOut(); navigate("/signin", { replace: true }); };
  const isAdmin = role === "admin";

  useEffect(() => { setMobileSidebarOpen(false); }, [location.pathname]);

  return (
    <div className={`portal-shell ${isAdmin ? "portal-shell-admin" : ""} ${mobileSidebarOpen ? "portal-shell-nav-open" : ""}`}>
      <aside className="portal-sidebar" id="klb-portal-sidebar">
        <div className="portal-sidebar-brand">
          <p className="portal-brand-mark">KLB</p>
          <div>
            <h2>{settings.brand_name}</h2>
            <p className="portal-sidebar-sub">{workspaceLabel}</p>
          </div>
        </div>

        <form className="sidebar-search" role="search" onSubmit={onSearchSubmit}>
          <span className="sidebar-search-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-3.5-3.5" />
            </svg>
          </span>
          <label className="sr-only" htmlFor="portal-nav-search">Search dashboard sections</label>
          <input
            id="portal-nav-search"
            type="search"
            placeholder="Search dashboard…"
            value={navQuery}
            onChange={(e) => setNavQuery(e.target.value)}
            autoComplete="off"
          />
          {navQuery ? (
            <button type="button" className="sidebar-search-clear" onClick={() => setNavQuery("")} aria-label="Clear dashboard search">×</button>
          ) : null}
        </form>

        <nav className="portal-nav" aria-label="Portal navigation">
          {filteredNavGroups.length ? filteredNavGroups.map((group) => {
            const groupId = `nav-group-${group.label.replace(/[^a-z0-9]+/gi, "-").toLowerCase()}`;
            const isOpen = searching || Boolean(expandedGroups[group.label]);
            return (
              <div className={`nav-group ${isOpen ? "is-open" : ""}`} key={group.label}>
                <button
                  type="button"
                  className="nav-group-toggle"
                  aria-expanded={isOpen}
                  aria-controls={groupId}
                  onClick={() => toggleGroup(group.label)}
                >
                  <span className="nav-group-label">{group.label}</span>
                  <svg className="nav-group-chevron" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <polyline points="6 9 12 15 18 9" />
                  </svg>
                </button>
                {isOpen ? (
                  <div className="nav-group-items" id={groupId}>
                    {group.items.map((item) => (
                      <NavLink
                        key={item.slug}
                        to={item.to}
                        end
                        className={({ isActive }) => (isActive ? "is-active" : "")}
                        onClick={() => setNavQuery("")}
                      >
                        <span className="nav-dot" aria-hidden="true"></span>
                        <span>{item.label}</span>
                      </NavLink>
                    ))}
                  </div>
                ) : null}
              </div>
            );
          }) : (
            <p className="sidebar-search-empty" role="status">No sections match "{navQuery.trim()}".</p>
          )}
        </nav>
      </aside>
      {mobileSidebarOpen ? (
        <button
          type="button"
          className="portal-sidebar-backdrop"
          aria-label="Close navigation menu"
          onClick={() => setMobileSidebarOpen(false)}
        />
      ) : null}

      <div className="portal-main">
                <div className="klb-topbar-stack">
          <PortalCommandBar
            role={role}
            user={user}
            onSignOut={onSignOut}
            onToggleSidebar={() => setMobileSidebarOpen((open) => !open)}
            utilitySlot={<NotificationsBell />}
            brandName={settings.brand_name}
          />
        </div>
        <OnboardingBanner />

        {role === "parent"
          ? <ParentContent config={config} />
          : isAdmin
            ? <AdminSectionView config={config} section={section} routeId={routeId} dashboardPeriod={dashboardPeriod} setDashboardPeriod={setDashboardPeriod} />
            : <SectionView config={config} section={section} routeId={routeId} dashboardPeriod={dashboardPeriod} setDashboardPeriod={setDashboardPeriod} />}
      </div>
    </div>
  );
}

export function defaultPortalPath(role) {
  return ROLE_CONFIG[role]?.base || "/portal";
}

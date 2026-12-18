from django.urls import path

from . import views

urlpatterns = [
    # API root and account
    path("", views.api_root, name="api-root"),
    path("auth/signin/", views.signin, name="signin"),
    path("auth/signout/", views.signout, name="signout"),
    path("auth/session/", views.session, name="session"),
    path("auth/password-recovery/", views.password_recovery, name="password-recovery"),
    path("auth/password-reset/validate/", views.password_reset_validate, name="password-reset-validate"),
    path("auth/password-reset/confirm/", views.password_reset_confirm, name="password-reset-confirm"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("profile/onboarding/", views.OnboardingView.as_view(), name="profile-onboarding"),
    path("account/security/", views.AccountSecurityView.as_view(), name="account-security"),
    path("account/security/sessions/<int:pk>/revoke/", views.AccountSessionRevokeView.as_view(), name="account-session-revoke"),
    path("account/security/signout-all/", views.SignOutAllView.as_view(), name="account-signout-all"),
    path("account/security/change-password/", views.ChangePasswordView.as_view(), name="account-change-password"),

    # Notifications / action centre
    path("notifications/", views.NotificationListView.as_view(), name="notifications"),
    path("notifications/read-all/", views.NotificationReadAllView.as_view(), name="notifications-read-all"),
    path("notifications/<int:pk>/read/", views.NotificationReadView.as_view(), name="notification-read"),

    # Global search and saved filters
    path("search/", views.GlobalSearchView.as_view(), name="global-search"),
    path("recent-items/", views.RecentItemRecordView.as_view(), name="recent-item-record"),
    path("recent-items/clear/", views.RecentItemClearView.as_view(), name="recent-item-clear"),
    path("saved-filters/", views.SavedFilterListCreateView.as_view(), name="saved-filters"),
    path("saved-filters/<int:pk>/", views.SavedFilterDetailView.as_view(), name="saved-filter-detail"),

    # Public catalogue
    path("public/resources/", views.PublicResourcesView.as_view(), name="public-resources"),
    path("public/resources/<int:pk>/", views.PublicResourceDetailView.as_view(), name="public-resource-detail"),
    path("public/subjects/", views.PublicSubjectsView.as_view(), name="public-subjects"),

    # Learner portal
    path("learner/dashboard/", views.LearnerDashboardView.as_view(), name="learner-dashboard"),
    path("learner/subjects/", views.LearnerSubjectsView.as_view(), name="learner-subjects"),
    path("learner/courses/", views.LearnerCoursesView.as_view(), name="learner-courses"),
    path("learner/courses/<int:pk>/", views.LearnerCourseDetailView.as_view(), name="learner-course-detail"),
    path("learner/resources/", views.LearnerResourcesView.as_view(), name="learner-resources"),
    path("learner/assignments/", views.LearnerAssignmentsView.as_view(), name="learner-assignments"),
    path("learner/assignments/<int:pk>/", views.LearnerAssignmentDetailView.as_view(), name="learner-assignment-detail"),
    path("learner/assessments/", views.LearnerAssessmentsView.as_view(), name="learner-assessments"),
    path("learner/assessments/<int:pk>/", views.LearnerAssessmentDetailView.as_view(), name="learner-assessment-detail"),
    path("learner/results/", views.LearnerResultsView.as_view(), name="learner-results"),
    path("learner/progress/", views.LearnerProgressView.as_view(), name="learner-progress"),
    path("learner/activities/<int:pk>/complete/", views.ActivityCompleteView.as_view(), name="activity-complete"),

    # Teacher portal
    path("teacher/dashboard/", views.TeacherDashboardView.as_view(), name="teacher-dashboard"),
    path("teacher/classes/", views.TeacherClassesView.as_view(), name="teacher-classes"),
    path("teacher/subjects/", views.TeacherSubjectsView.as_view(), name="teacher-subjects"),
    path("teacher/lessons/", views.TeacherLessonsView.as_view(), name="teacher-lessons"),
    path("teacher/resources/", views.TeacherResourcesView.as_view(), name="teacher-resources"),
    path("teacher/assignments/", views.TeacherAssignmentsView.as_view(), name="teacher-assignments"),
    path("teacher/assessments/", views.TeacherAssessmentsView.as_view(), name="teacher-assessments"),
    path("teacher/marking/", views.TeacherMarkingView.as_view(), name="teacher-marking"),
    path("teacher/marking/bulk/", views.TeacherMarkingBulkView.as_view(), name="teacher-marking-bulk"),
    path("teacher/marking/<int:pk>/", views.TeacherMarkingView.as_view(), name="teacher-marking-detail"),
    path("teacher/feedback-templates/", views.FeedbackTemplateListCreateView.as_view(), name="teacher-feedback-templates"),
    path("teacher/feedback-templates/<int:pk>/", views.FeedbackTemplateDetailView.as_view(), name="teacher-feedback-template-detail"),
    path("teacher/progress/", views.TeacherProgressView.as_view(), name="teacher-progress"),
    path("teacher/reports/", views.TeacherReportsView.as_view(), name="teacher-reports"),

    # Parent and guardian portal
    path("parent/dashboard/", views.ParentDashboardView.as_view(), name="parent-dashboard"),
    path("parent/learners/<int:learner_id>/<str:section>/", views.ParentLearnerDataView.as_view(), name="parent-learner-data"),

    # School administration portal
    path("school/dashboard/", views.SchoolDashboardView.as_view(), name="school-dashboard"),
    path("school/learners/", views.SchoolUsersView.as_view(), name="school-learners"),
    path("school/teachers/", views.SchoolUsersView.as_view(), name="school-teachers"),
    path("school/classes/", views.SchoolClassesView.as_view(), name="school-classes"),
    path("school/subjects/", views.SubjectListView.as_view(), name="school-subjects"),
    path("school/enrolments/", views.SchoolEnrollmentsView.as_view(), name="school-enrolments"),
    path("school/enrolments/<int:pk>/", views.SchoolEnrollmentDetailView.as_view(), name="school-enrolment-detail"),
    path("school/teaching-assignments/", views.SchoolTeachingAssignmentsView.as_view(), name="school-teaching-assignments"),
    path("school/teaching-assignments/<int:pk>/", views.SchoolTeachingAssignmentDetailView.as_view(), name="school-teaching-assignment-detail"),
    path("school/progress/", views.SchoolLearnerProgressView.as_view(), name="school-progress"),

    # KLB administration portal
    path("admin/dashboard/", views.AdminDashboardView.as_view(), name="admin-dashboard"),
    path("admin/dashboard/export/", views.AdminDashboardExportView.as_view(), name="admin-dashboard-export"),
    path("admin/curriculum-tree/", views.AdminCurriculumTreeView.as_view(), name="admin-curriculum-tree"),
    path("admin/bulk/<str:entity>/", views.AdminBulkActionView.as_view(), name="admin-bulk-action"),

    path("admin/institutions/", views.AdminInstitutionsView.as_view(), name="admin-institutions"),
    path("admin/institutions/<int:pk>/", views.AdminInstitutionDetailView.as_view(), name="admin-institution-detail"),
    path("admin/users/", views.AdminUsersView.as_view(), name="admin-users"),
    path("admin/users/<int:pk>/", views.AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("admin/curriculum/", views.AdminCurriculumView.as_view(), name="admin-curriculum"),
    path("admin/curriculum/<int:pk>/", views.AdminCurriculumDetailView.as_view(), name="admin-curriculum-detail"),
    path("admin/digital-library/", views.AdminDigitalLibraryView.as_view(), name="admin-digital-library"),
    path("admin/digital-library/<int:pk>/", views.AdminDigitalLibraryDetailView.as_view(), name="admin-digital-library-detail"),
    path("admin/courses/", views.AdminCoursesView.as_view(), name="admin-courses"),
    path("admin/courses/<int:pk>/", views.AdminCourseDetailView.as_view(), name="admin-course-detail"),
    path("admin/enrolments/", views.AdminEnrollmentsView.as_view(), name="admin-enrolments"),
    path("admin/enrolments/<int:pk>/", views.AdminEnrollmentDetailView.as_view(), name="admin-enrolment-detail"),
    path("admin/learning-content/", views.AdminLearningContentView.as_view(), name="admin-learning-content"),
    path("admin/learning-content/<int:pk>/", views.AdminLearningContentDetailView.as_view(), name="admin-learning-content-detail"),
    path("admin/assignments/", views.AdminAssignmentsView.as_view(), name="admin-assignments"),
    path("admin/assignments/<int:pk>/", views.AdminAssignmentDetailView.as_view(), name="admin-assignment-detail"),
    path("admin/assessments/", views.AdminAssessmentsView.as_view(), name="admin-assessments"),
    path("admin/assessments/<int:pk>/", views.AdminAssessmentDetailView.as_view(), name="admin-assessment-detail"),
    path("admin/results/", views.AdminResultsView.as_view(), name="admin-results"),
    path("admin/results/<int:pk>/", views.AdminResultDetailView.as_view(), name="admin-result-detail"),
    path("admin/parent-links/", views.AdminParentLinksView.as_view(), name="admin-parent-links"),
    path("admin/parent-links/<int:pk>/", views.AdminParentLinkDetailView.as_view(), name="admin-parent-link-detail"),
    path("admin/activity-completions/", views.AdminActivityCompletionView.as_view(), name="admin-activity-completions"),
    path("admin/activity-completions/<int:pk>/", views.AdminActivityCompletionDetailView.as_view(), name="admin-activity-completion-detail"),
    path("admin/activity-completions/<int:pk>/restore/", views.AdminActivityCompletionRestoreView.as_view(), name="admin-activity-completion-restore"),
    path("admin/submissions/", views.AdminSubmissionView.as_view(), name="admin-submissions"),
    path("admin/submissions/<int:pk>/", views.AdminSubmissionDetailView.as_view(), name="admin-submission-detail"),
    path("admin/submissions/<int:pk>/restore/", views.AdminSubmissionRestoreView.as_view(), name="admin-submission-restore"),
    path("admin/assessment-attempts/", views.AdminAssessmentAttemptView.as_view(), name="admin-assessment-attempts"),
    path("admin/assessment-attempts/<int:pk>/", views.AdminAssessmentAttemptDetailView.as_view(), name="admin-assessment-attempt-detail"),
    path("admin/assessment-attempts/<int:pk>/restore/", views.AdminAssessmentAttemptRestoreView.as_view(), name="admin-assessment-attempt-restore"),
    path("admin/activity-logs/", views.AdminActivityLogsView.as_view(), name="admin-activity-logs"),
    path("admin/activity-logs/<int:pk>/", views.AdminActivityLogDetailView.as_view(), name="admin-activity-log-detail"),
]

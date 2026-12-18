"""Focused tests for the accepted platform improvements."""

import hashlib
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from learning.models import (
    Activity,
    ActivityCompletion,
    Achievement,
    Announcement,
    CalendarEvent,
    Course,
    CourseCompetency,
    ContactMessage,
    CurriculumCompetency,
    Discussion,
    FeedbackTemplate,
    LearnerAchievement,
    Notification,
    ParentLink,
    Promotion,
    SavedFilter,
    SiteSetting,
    StudentAssessment,
    StudentAssignment,
    Subject,
    TeachingAssignment,
)
from users.models import Institution, User, UserSession


class FeatureTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.institution = Institution.objects.create(
            name="Feature Test School", code="FEAT001", type=Institution.Type.SCHOOL
        )
        self.subject = Subject.objects.create(
            name="English", code="ENG", level="junior_school", grade="Grade 7"
        )
        self.learner = User.objects.create_user(
            email="learner@example.com",
            full_name="Learner One",
            password="LearnerPass123",
            role=User.Role.LEARNER,
            institution=self.institution,
        )
        self.teacher = User.objects.create_user(
            email="teacher@example.com",
            full_name="Teacher One",
            password="TeacherPass123",
            role=User.Role.TEACHER,
            institution=self.institution,
        )
        self.parent = User.objects.create_user(
            email="parent@example.com",
            full_name="Parent One",
            password="ParentPass123",
            role=User.Role.PARENT,
        )
        self.admin = User.objects.create_superuser(
            email="admin@example.com", full_name="Admin One", password="AdminPass123"
        )

    def authenticate(self, email="learner@example.com", password="LearnerPass123"):
        response = self.client.post(
            "/api/auth/signin/", {"email": email, "password": password}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.current_token = response.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.current_token}")
        return response.data

    def test_public_catalogue_filters_and_detail(self):
        from learning.models import Course, Resource

        course = Course.objects.create(
            title="English Grade 7",
            subject=self.subject,
            institution=self.institution,
            level="junior_school",
            is_published=True,
        )
        resource = Resource.objects.create(
            title="English course book",
            description="Reading and writing",
            resource_type=Resource.ResourceType.TEXTBOOK,
            level="junior_school",
            subject=self.subject,
            is_published=True,
        )
        Resource.objects.create(
            title="Hidden draft",
            resource_type=Resource.ResourceType.TEXTBOOK,
            is_published=False,
        )
        response = self.client.get(
            "/api/public/resources/",
            {"search": "course", "level": "junior_school", "subject": self.subject.pk},
        )
        self.assertEqual(response.status_code, 200)
        rows = response.data["results"] if isinstance(response.data, dict) else response.data
        self.assertEqual([row["id"] for row in rows], [resource.pk])

        detail = self.client.get(f"/api/public/resources/{resource.pk}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["title"], resource.title)
        self.assertEqual(self.client.get("/api/public/resources/99999/").status_code, 404)
        subjects = self.client.get("/api/public/subjects/")
        self.assertTrue(any(row["id"] == self.subject.pk for row in subjects.data))

    @override_settings(EMAIL_HOST="smtp.example.test", DEFAULT_FROM_EMAIL="no-reply@example.test")
    def test_password_reset_token_single_use_expiry_and_rate_limit(self):
        from learning.models import PasswordRecoveryAttempt, PasswordResetToken

        # Request an email and capture the generated raw token from the message body.
        response = self.client.post(
            "/api/auth/password-recovery/", {"identifier": self.learner.email}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["delivery_configured"])
        self.assertEqual(len(mail.outbox), 1)
        raw_token = ""
        for word in mail.outbox[0].body.split():
            if "token=" in word:
                raw_token = word.split("token=", 1)[1].strip()
                break
        self.assertTrue(raw_token)
        self.assertEqual(
            PasswordResetToken.objects.filter(user=self.learner, used_at__isnull=True).count(), 1
        )

        validation = self.client.get("/api/auth/password-reset/validate/", {"token": raw_token})
        self.assertTrue(validation.data["valid"])

        wrong = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"token": raw_token, "new_password": "SomethingNew123!", "confirm_password": "Different123!"},
            format="json",
        )
        self.assertEqual(wrong.status_code, 400)

        confirm = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"token": raw_token, "new_password": "SomethingNew123!", "confirm_password": "SomethingNew123!"},
            format="json",
        )
        self.assertEqual(confirm.status_code, 200)
        self.learner.refresh_from_db()
        self.assertTrue(self.learner.check_password("SomethingNew123!"))

        reuse = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"token": raw_token, "new_password": "AnotherNew123!", "confirm_password": "AnotherNew123!"},
            format="json",
        )
        self.assertEqual(reuse.status_code, 400)

        expired = PasswordResetToken.objects.create(
            user=self.learner,
            token_hash=hashlib.sha256(b"expired-token").hexdigest(),
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        expired_response = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"token": "expired-token", "new_password": "AnotherNew123!", "confirm_password": "AnotherNew123!"},
            format="json",
        )
        self.assertEqual(expired_response.status_code, 400)
        self.assertIn("expired", expired_response.data["detail"].lower())

        PasswordRecoveryAttempt.objects.all().delete()
        for _ in range(4):
            self.client.post(
                "/api/auth/password-recovery/", {"identifier": self.learner.email}, format="json"
            )
        limited = self.client.post(
            "/api/auth/password-recovery/", {"identifier": self.learner.email}, format="json"
        )
        self.assertEqual(limited.status_code, 429)

    def test_sessions_security_and_profile_validation(self):
        first = self.authenticate()
        second = self.client.post(
            "/api/auth/signin/",
            {"email": self.learner.email, "password": "LearnerPass123", "remember": True},
            format="json",
        )
        self.assertEqual(second.status_code, 200)
        second_token = second.data["token"]

        security = self.client.get("/api/account/security/")
        self.assertEqual(security.status_code, 200)
        self.assertEqual(UserSession.objects.filter(user=self.learner).count(), 2)
        self.assertTrue(any(row["current"] for row in security.data["sessions"]))

        other = UserSession.objects.filter(user=self.learner).exclude(key=self.current_token).first()
        revoke = self.client.post(f"/api/account/security/sessions/{other.pk}/revoke/")
        self.assertEqual(revoke.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {second_token}")
        self.assertEqual(self.client.get("/api/auth/session/").status_code, 401)

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.current_token}")
        duplicate = self.client.patch("/api/profile/", {"email": self.teacher.email}, format="json")
        self.assertEqual(duplicate.status_code, 400)
        update = self.client.patch(
            "/api/profile/", {"full_name": "Learner Updated"}, format="json"
        )
        self.assertEqual(update.status_code, 200)
        self.assertEqual(update.data["user"]["initials"], "LU")

        change = self.client.post(
            "/api/account/security/change-password/",
            {
                "current_password": "LearnerPass123",
                "new_password": "ChangedPass123!",
                "confirm_password": "ChangedPass123!",
            },
            format="json",
        )
        self.assertEqual(change.status_code, 200)
        self.learner.refresh_from_db()
        self.assertTrue(self.learner.check_password("ChangedPass123!"))

        signout_all = self.client.post("/api/account/security/signout-all/")
        self.assertEqual(signout_all.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/session/").status_code, 401)

    def test_notifications_and_action_centre(self):
        self.authenticate()
        Notification.objects.create(
            recipient=self.learner,
            title="Review your work",
            message="A teacher shared feedback.",
            link="/portal/learner/assignments",
            category=Notification.Category.LEARNING,
        )
        listing = self.client.get("/api/notifications/")
        self.assertEqual(listing.data["unread_count"], 1)
        self.assertIsInstance(listing.data["actions"], list)
        self.assertEqual(self.client.get("/api/notifications/?unread=1").data["unread_count"], 1)
        notification_id = listing.data["results"][0]["id"]
        read = self.client.post(f"/api/notifications/{notification_id}/read/")
        self.assertEqual(read.data["unread_count"], 0)
        self.assertEqual(self.client.get("/api/notifications/").data["unread_count"], 0)

    def test_global_search_and_recent_items(self):
        self.authenticate("admin@example.com", "AdminPass123")
        response = self.client.get("/api/search/", {"q": "Eng"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(row["type"] == "subject" for row in response.data["results"]))
        record = self.client.post(
            "/api/recent-items/",
            {
                "type": "course",
                "id": 1,
                "title": "English",
                "subtitle": "Class",
                "link": "/portal/admin/courses/1",
            },
            format="json",
        )
        self.assertEqual(record.status_code, 200)
        recent = self.client.get("/api/search/", {"q": ""})
        self.assertEqual(len(recent.data["recent"]), 1)
        saved = self.client.post(
            "/api/saved-filters/",
            {"entity": "users", "name": "My users", "query": "role=learner"},
            format="json",
        )
        self.assertEqual(saved.status_code, 201)
        filters = self.client.get("/api/saved-filters/", {"entity": "users"})
        self.assertEqual(len(filters.data), 1)
        self.assertEqual(self.client.delete(f"/api/saved-filters/{saved.data['id']}/").status_code, 204)

    @override_settings(EMAIL_HOST="")
    def test_teacher_marking_draft_bulk_and_feedback_templates(self):
        from learning.models import Assignment, Course

        course = Course.objects.create(
            title="English",
            subject=self.subject,
            institution=self.institution,
            is_published=True,
        )
        assignment = Assignment.objects.create(
            course=course,
            teacher=self.teacher,
            title="Essay",
            due_date=timezone.localdate() + timedelta(days=2),
            max_marks=20,
            is_published=True,
        )
        submission = StudentAssignment.objects.create(
            learner=self.learner, assignment=assignment, status=StudentAssignment.Status.SUBMITTED
        )
        template = FeedbackTemplate.objects.create(
            teacher=self.teacher, title="Clear structure", text="Keep your paragraphs focused."
        )
        self.authenticate("teacher@example.com", "TeacherPass123")
        templates = self.client.get("/api/teacher/feedback-templates/")
        self.assertEqual(len(templates.data), 1)
        self.assertEqual(templates.data[0]["id"], template.pk)

        draft = self.client.post(
            f"/api/teacher/marking/{submission.pk}/",
            {"draft": True, "grade": 12, "feedback": "Draft only"},
            format="json",
        )
        self.assertEqual(draft.status_code, 200)
        submission.refresh_from_db()
        self.assertEqual(submission.status, StudentAssignment.Status.SUBMITTED)
        self.assertEqual(submission.feedback_draft, "Draft only")

        bulk = self.client.post(
            "/api/teacher/marking/bulk/",
            {"ids": [submission.pk], "action": "grade", "grade": 15, "feedback": "Well done"},
            format="json",
        )
        self.assertEqual(bulk.status_code, 200)
        submission.refresh_from_db()
        self.assertEqual(submission.status, StudentAssignment.Status.GRADED)
        self.assertEqual(str(submission.grade), "15.00")

        filtered = self.client.get("/api/teacher/marking/", {"status": "graded"})
        self.assertEqual(len(filtered.data), 1)
        self.assertEqual(len(self.client.get("/api/teacher/marking/", {"status": "submitted"}).data), 0)

    def test_admin_archive_restore_and_audit_diff(self):
        from learning.models import Assignment, AuditLog, Course

        course = Course.objects.create(
            title="English",
            subject=self.subject,
            institution=self.institution,
            is_published=True,
        )
        assignment = Assignment.objects.create(
            course=course, teacher=self.teacher, title="Essay", due_date=timezone.localdate()
        )
        submission = StudentAssignment.objects.create(learner=self.learner, assignment=assignment)
        self.authenticate("admin@example.com", "AdminPass123")

        archived = self.client.delete(f"/api/admin/submissions/{submission.pk}/")
        self.assertEqual(archived.status_code, 200)
        submission.refresh_from_db()
        self.assertTrue(submission.is_archived)
        self.assertEqual(self.client.get("/api/admin/submissions/").data["count"], 0)
        archived_list = self.client.get("/api/admin/submissions/", {"archived": "1"})
        self.assertEqual(archived_list.data["count"], 1)

        restored = self.client.post(f"/api/admin/submissions/{submission.pk}/restore/")
        self.assertEqual(restored.status_code, 200)
        submission.refresh_from_db()
        self.assertFalse(submission.is_archived)

        patched = self.client.patch(
            f"/api/admin/submissions/{submission.pk}/", {"feedback": "Checked"}, format="json"
        )
        self.assertEqual(patched.status_code, 200)
        log = AuditLog.objects.filter(entity_type="student_assignment", action__startswith="Updated").first()
        self.assertIsNotNone(log)
        self.assertIn("feedback", log.details.get("changes", {}))

        impact = self.client.get(f"/api/admin/courses/{course.pk}/")
        self.assertIn("impact", impact.data)
        tree = self.client.get("/api/admin/curriculum-tree/")
        self.assertEqual(len(tree.data["results"]), 1)

        bulk = self.client.post(
            "/api/admin/bulk/student_assignment/",
            {"ids": [submission.pk], "action": "archive"},
            format="json",
        )
        self.assertEqual(bulk.status_code, 200)
        submission.refresh_from_db()
        self.assertTrue(submission.is_archived)

        export = self.client.get("/api/admin/submissions/?export=csv&archived=1")
        self.assertEqual(export.status_code, 200)
        self.assertIn("text/csv", export["Content-Type"])

    def test_parent_access_restrictions_and_timeline(self):
        from learning.models import Assignment, Course, Result

        course = Course.objects.create(
            title="English",
            subject=self.subject,
            institution=self.institution,
            is_published=True,
        )
        assignment = Assignment.objects.create(
            course=course,
            teacher=self.teacher,
            title="Essay",
            due_date=timezone.localdate(),
            is_published=True,
        )
        submission = StudentAssignment.objects.create(
            learner=self.learner,
            assignment=assignment,
            status=StudentAssignment.Status.GRADED,
            submitted_at=timezone.now(),
            reviewed_at=timezone.now(),
            feedback="Good work",
        )
        Result.objects.create(
            learner=self.learner,
            course=course,
            title="Term result",
            score=85,
            released=True,
            released_at=timezone.now(),
        )
        blocked = self.client.post(
            "/api/auth/signin/", {"email": self.parent.email, "password": "ParentPass123"}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {blocked.data['token']}")
        self.assertEqual(
            self.client.get(f"/api/parent/learners/{self.learner.pk}/timeline/").status_code, 403
        )

        ParentLink.objects.create(
            parent=self.parent, learner=self.learner, relationship=ParentLink.Relationship.GUARDIAN
        )
        dashboard = self.client.get("/api/parent/dashboard/")
        self.assertEqual(len(dashboard.data["learners"]), 1)
        timeline = self.client.get(f"/api/parent/learners/{self.learner.pk}/timeline/")
        self.assertEqual(timeline.status_code, 200)
        self.assertTrue(any(item["kind"] == "assignment" for item in timeline.data))
        self.assertTrue(any(item["kind"] == "result" for item in timeline.data))

    def test_school_admin_teacher_assignment_and_learner_progress(self):
        school_admin = User.objects.create_user(
            email="school@example.com",
            full_name="School Admin",
            password="SchoolPass123",
            role=User.Role.SCHOOL_ADMIN,
            institution=self.institution,
        )
        self.client.post(
            "/api/auth/signin/", {"email": school_admin.email, "password": "SchoolPass123"}, format="json"
        )
        signin = self.client.post(
            "/api/auth/signin/", {"email": school_admin.email, "password": "SchoolPass123"}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {signin.data['token']}")
        assignment = self.client.post(
            "/api/school/teaching-assignments/",
            {"teacher": self.teacher.pk, "course": 1, "is_active": True},
            format="json",
        )
        # course id is dynamic; retry with a real course if necessary.
        if assignment.status_code == 400:
            from learning.models import Course

            course = Course.objects.create(
                title="School class", subject=self.subject, institution=self.institution, is_published=True
            )
            assignment = self.client.post(
                "/api/school/teaching-assignments/",
                {"teacher": self.teacher.pk, "course": course.pk, "is_active": True},
                format="json",
            )
        self.assertEqual(assignment.status_code, 201, assignment.data)
        self.assertEqual(TeachingAssignment.objects.count(), 1)

        progress = self.client.get("/api/school/progress/")
        self.assertEqual(progress.status_code, 200)
        self.assertEqual(len(progress.data["results"]), 1)
        self.assertEqual(self.client.get("/api/school/teaching-assignments/").data[0]["teacher_name"], "Teacher One")

    def test_curriculum_calendar_discussions_and_achievements(self):
        from learning.models import Enrollment

        course = Course.objects.create(
            title="Competency Course",
            subject=self.subject,
            institution=self.institution,
            level="junior_school",
            is_published=True,
        )
        Enrollment.objects.create(learner=self.learner, course=course, status=Enrollment.Status.ACTIVE)
        competency = CurriculumCompetency.objects.create(
            subject=self.subject,
            code="ENG-G7-C1",
            title="Communicate effectively",
            level="junior_school",
            grade="Grade 7",
        )
        CourseCompetency.objects.create(course=course, competency=competency)

        achievement = Achievement.objects.create(
            code="first_activity",
            name="First step",
            description="Completed the first learning activity.",
        )
        LearnerAchievement.objects.create(learner=self.learner, achievement=achievement)
        CalendarEvent.objects.create(
            institution=self.institution,
            title="English class",
            start_at=timezone.now() + timedelta(days=1),
            audience=CalendarEvent.Audience.LEARNERS,
        )

        self.authenticate()
        competencies = self.client.get("/api/learner/competencies/")
        achievements = self.client.get("/api/learner/achievements/")
        calendar = self.client.get("/api/calendar/")
        discussion = self.client.post(
            "/api/discussions/",
            {"course": course.pk, "title": "Reading question", "body": "What is the main idea?"},
            format="json",
        )
        self.assertEqual(competencies.status_code, 200)
        self.assertEqual(competencies.data[0]["code"], "ENG-G7-C1")
        self.assertEqual(achievements.status_code, 200)
        self.assertEqual(achievements.data[0]["achievement_name"], "First step")
        self.assertEqual(calendar.status_code, 200)
        self.assertEqual(calendar.data[0]["title"], "English class")
        self.assertEqual(discussion.status_code, 201)

        post = self.client.post(
            "/api/discussions/posts/",
            {"discussion": discussion.data["id"], "body": "It is about teamwork."},
            format="json",
        )
        self.assertEqual(post.status_code, 201)

    def test_admin_announcements_and_promotions(self):
        Announcement.objects.create(
            title="Library update",
            message="New learning resources are available.",
            is_active=True,
        )
        public_announcements = self.client.get("/api/announcements/")
        self.assertEqual(public_announcements.status_code, 200)
        self.assertEqual(public_announcements.data[0]["title"], "Library update")

        self.authenticate(
            email="admin@example.com",
            password="AdminPass123",
        )
        created = self.client.post(
            "/api/admin/announcements/",
            {"title": "Term notice", "message": "Term dates have been updated.", "is_active": True},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        detail = self.client.patch(
            f"/api/admin/announcements/{created.data['id']}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(detail.status_code, 200)
        self.assertFalse(detail.data["is_active"])
        deleted = self.client.delete(f"/api/admin/announcements/{created.data['id']}/")
        self.assertEqual(deleted.status_code, 204)

        public_promotions = self.client.get("/api/promotions/")
        self.assertEqual(public_promotions.status_code, 200)

        promotion_image = SimpleUploadedFile(
            "promotion.png",
            b"\x89PNG\r\n\x1a\n",
            content_type="image/png",
        )
        promotion = self.client.post(
            "/api/admin/promotions/",
            {
                "title": "New catalogue",
                "subtitle": "Explore available learning resources.",
                "image": promotion_image,
                "link": "/learning-resources",
                "link_label": "Browse",
                "order_number": 1,
                "is_active": True,
            },
            format="multipart",
        )
        self.assertEqual(promotion.status_code, 201, promotion.data)
        self.assertEqual(Promotion.objects.count(), 1)

    def test_public_contact_submission(self):
        response = self.client.post(
            "/api/contact/",
            {
                "name": "Test Visitor",
                "email": "visitor@example.com",
                "phone": "254700000000",
                "topic": "general",
                "message": "Please provide information about the digital learning catalogue.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertEqual(ContactMessage.objects.get().email, "visitor@example.com")

    def test_public_and_admin_site_settings(self):
        public_before = self.client.get("/api/site-settings/")
        self.assertEqual(public_before.status_code, 200)
        self.assertEqual(public_before.data["brand_name"], "KLB Learn")

        self.authenticate(
            email="admin@example.com",
            password="AdminPass123",
        )
        updated = self.client.patch(
            "/api/admin/site-settings/",
            {
                "brand_name": "KLB Learning",
                "organization_name": "Kenya Literature Bureau PLC",
                "home_heading": "Learn, practise and progress",
                "marquee_enabled": True,
                "marquee_text": "New learning resources are now available.",
            },
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        setting = SiteSetting.current()
        self.assertEqual(setting.brand_name, "KLB Learning")
        self.assertTrue(setting.marquee_enabled)

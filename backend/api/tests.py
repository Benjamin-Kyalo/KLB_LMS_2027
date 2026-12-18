from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from learning.models import (
    Activity,
    Assessment,
    Assignment,
    Course,
    Enrollment,
    ParentLink,
    Resource,
    Subject,
)
from users.models import Institution, User


class KLBApiJourneyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.institution = Institution.objects.create(
            name="Test School", code="TEST001", type=Institution.Type.SCHOOL
        )
        self.subject = Subject.objects.create(
            name="Mathematics", code="MATH", level="junior_school", grade="Grade 7"
        )
        self.course = Course.objects.create(
            title="Grade 7 Mathematics",
            subject=self.subject,
            institution=self.institution,
            level="junior_school",
            is_published=True,
        )
        self.learner = User.objects.create_user(
            email="learner@example.com",
            full_name="Test Learner",
            password="LearnerPass123",
            role=User.Role.LEARNER,
            institution=self.institution,
        )
        self.teacher = User.objects.create_user(
            email="teacher@example.com",
            full_name="Test Teacher",
            password="TeacherPass123",
            role=User.Role.TEACHER,
            institution=self.institution,
        )
        self.parent = User.objects.create_user(
            email="parent@example.com",
            full_name="Test Parent",
            password="ParentPass123",
            role=User.Role.PARENT,
        )
        self.admin = User.objects.create_superuser(
            email="admin@example.com", full_name="Test Admin", password="AdminPass123"
        )
        Enrollment.objects.create(learner=self.learner, course=self.course)
        self.assignment = Assignment.objects.create(
            course=self.course,
            teacher=self.teacher,
            title="Practice work",
            instructions="Complete the exercise.",
            due_date=timezone.localdate() + timedelta(days=3),
            is_published=True,
        )
        Resource.objects.create(
            title="Grade 7 Mathematics textbook",
            resource_type=Resource.ResourceType.TEXTBOOK,
            level="junior_school",
            subject=self.subject,
            is_published=True,
        )

    def authenticate(self, email, password):
        response = self.client.post(
            "/api/auth/signin/", {"email": email, "password": password}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")

    def test_public_api_root_and_recovery(self):
        response = self.client.get("/api/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.post(
            "/api/auth/password-recovery/", {"identifier": "nobody@example.com"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # SMTP delivery is not configured in test/local environments; the API must be explicit.
        self.assertIn("not configured", response.data["detail"].lower())
        self.assertFalse(response.data.get("delivery_configured", True))

    def test_invalid_signin_uses_verified_message(self):
        response = self.client.post(
            "/api/auth/signin/", {"email": "learner@example.com", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("incorrect", response.data["detail"])

    def test_learner_journey(self):
        self.authenticate("learner@example.com", "LearnerPass123")
        dashboard = self.client.get("/api/learner/dashboard/")
        self.assertEqual(dashboard.status_code, status.HTTP_200_OK)
        self.assertEqual(dashboard.data["my_courses"], 1)
        self.assertEqual(dashboard.data["tasks_due"], 1)

        resources = self.client.get("/api/learner/resources/")
        rows = resources.data["results"] if isinstance(resources.data, dict) and "results" in resources.data else resources.data
        self.assertEqual(len(rows), 1)

        assignments = self.client.get("/api/learner/assignments/")
        self.assertEqual(len(assignments.data), 1)
        assignment_id = assignments.data[0]["assignment"]

        submitted = self.client.post(
            f"/api/learner/assignments/{assignment_id}/",
            {"submission_text": "Here is my work.", "action": "submit"},
            format="json",
        )
        self.assertEqual(submitted.status_code, status.HTTP_200_OK)
        self.assertEqual(submitted.data["submission"]["status"], "submitted")

    def test_teacher_cannot_access_learner_dashboard(self):
        self.authenticate("teacher@example.com", "TeacherPass123")
        response = self.client.get("/api/learner/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_marking_journey(self):
        from learning.models import StudentAssignment

        submission = StudentAssignment.objects.create(
            learner=self.learner,
            assignment=self.assignment,
            status=StudentAssignment.Status.SUBMITTED,
            submission_text="My answer",
        )
        self.authenticate("teacher@example.com", "TeacherPass123")
        response = self.client.get("/api/teacher/marking/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        marked = self.client.post(
            f"/api/teacher/marking/{submission.id}/",
            {"grade": "82.00", "feedback": "Clear work."},
            format="json",
        )
        self.assertEqual(marked.status_code, status.HTTP_200_OK)
        submission.refresh_from_db()
        self.assertEqual(submission.status, StudentAssignment.Status.GRADED)

    def test_parent_access_requires_explicit_link(self):
        self.authenticate("parent@example.com", "ParentPass123")
        denied = self.client.get(f"/api/parent/learners/{self.learner.id}/progress/")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        ParentLink.objects.create(
            parent=self.parent, learner=self.learner, relationship=ParentLink.Relationship.GUARDIAN
        )
        allowed = self.client.get(f"/api/parent/learners/{self.learner.id}/progress/")
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)

    def test_admin_can_manage_institutions(self):
        self.authenticate("admin@example.com", "AdminPass123")
        response = self.client.post(
            "/api/admin/institutions/",
            {"name": "Another School", "code": "TEST002", "type": "school"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_activity_completion_updates_progress(self):
        activity = Activity.objects.create(
            course=self.course,
            title="First lesson",
            activity_type=Activity.ActivityType.LESSON,
            is_published=True,
        )
        self.authenticate("learner@example.com", "LearnerPass123")
        response = self.client.post(f"/api/learner/activities/{activity.id}/complete/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        enrollment = Enrollment.objects.get(learner=self.learner, course=self.course)
        self.assertEqual(enrollment.progress_percentage, 100)

    def test_admin_dashboard_returns_chart_data(self):
        self.authenticate("admin@example.com", "AdminPass123")
        response = self.client.get("/api/admin/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in (
            "institutions",
            "users",
            "courses",
            "published_courses",
            "resources",
            "published_resources",
            "enrolments",
            "assignments",
            "assessments",
            "parent_links",
            "activity_logs",
        ):
            self.assertIn(key, response.data)
        self.assertEqual(len(response.data["users_by_role"]), 5)
        self.assertEqual(sum(row["count"] for row in response.data["users_by_role"]), 4)
        self.assertEqual(len(response.data["activity_trend"]), 7)
        self.assertIn("period", response.data)
        self.assertIn("recent_activity", response.data)
        self.assertEqual(
            response.data["users_by_role"][0]["role"], User.Role.ADMIN
        )

    def test_session_and_signout(self):
        self.authenticate("learner@example.com", "LearnerPass123")
        session = self.client.get("/api/auth/session/")
        self.assertTrue(session.data["authenticated"])
        signout = self.client.post("/api/auth/signout/")
        self.assertEqual(signout.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/auth/session/").status_code, status.HTTP_401_UNAUTHORIZED)

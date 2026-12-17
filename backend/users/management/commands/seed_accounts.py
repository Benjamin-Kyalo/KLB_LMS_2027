"""Create or update the local sign-in accounts described in the project .env file."""

import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from learning.models import (
    Activity,
    Assignment,
    Course,
    Enrollment,
    ParentLink,
    Resource,
    Subject,
)
from users.models import Institution

User = get_user_model()

ACCOUNTS = [
    {
        "prefix": "KLB_ADMIN",
        "role": User.Role.ADMIN,
        "full_name": "KLB Administrator",
        "path": "/portal/admin",
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "prefix": "SCHOOL_ADMIN",
        "role": User.Role.SCHOOL_ADMIN,
        "full_name": "School Administrator",
        "path": "/portal/school",
    },
    {
        "prefix": "TEACHER",
        "role": User.Role.TEACHER,
        "full_name": "Demo Teacher",
        "path": "/portal/teacher",
    },
    {
        "prefix": "STUDENT",
        "role": User.Role.LEARNER,
        "full_name": "Demo Student",
        "path": "/portal/learner",
    },
    {
        "prefix": "PARENT",
        "role": User.Role.PARENT,
        "full_name": "Demo Parent",
        "path": "/portal/parent",
    },
]


class Command(BaseCommand):
    help = "Seed local role accounts from the project .env file. Safe to run repeatedly."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sample-data",
            action="store_true",
            help="Also create clearly labelled local demo courses and records.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        institution, _ = Institution.objects.update_or_create(
            code="DEMO001",
            defaults={
                "name": "Demo School",
                "type": Institution.Type.SCHOOL,
                "location": "Nairobi, Kenya",
                "is_active": True,
            },
        )

        users = {}
        for account in ACCOUNTS:
            prefix = account["prefix"]
            username = os.environ.get(
                f"{prefix}_USERNAME", f"{prefix.lower().replace('_', '')}@klb.local"
            )
            password = os.environ.get(f"{prefix}_PASSWORD", "ChangeMe@2026")
            path = os.environ.get(f"{prefix}_PATH", account["path"])

            defaults = {
                "full_name": account["full_name"],
                "role": account["role"],
                "institution": institution,
                "is_active": True,
                "is_staff": account.get("is_staff", False),
                "is_superuser": account.get("is_superuser", False),
            }
            user, _ = User.objects.update_or_create(email=username, defaults=defaults)
            user.set_password(password)
            user.save(update_fields=["password", "full_name", "role", "institution", "is_active", "is_staff", "is_superuser"])
            users[account["role"]] = user

            self.stdout.write(
                self.style.SUCCESS(
                    f"{account['full_name']}: {username} / {password} -> http://localhost:3000/signin then {path}"
                )
            )

        parent = users[User.Role.PARENT]
        student = users[User.Role.LEARNER]
        ParentLink.objects.update_or_create(
            parent=parent,
            learner=student,
            defaults={
                "relationship": ParentLink.Relationship.GUARDIAN,
                "is_active": True,
                "created_by": users[User.Role.ADMIN],
            },
        )

        if options["sample_data"]:
            self._create_sample_data(users, institution)
            self.stdout.write(self.style.SUCCESS("Local demo learning records created."))

        self.stdout.write(
            self.style.SUCCESS("Role accounts are ready. Run the frontend with npm start.")
        )

    def _create_sample_data(self, users, institution):
        """Create local demo records only. These are not KLB published content."""
        subject, _ = Subject.objects.update_or_create(
            code="DEMO-MATH",
            defaults={
                "name": "Demo Mathematics",
                "level": "junior_school",
                "grade": "Grade 7",
                "topic": "Numbers",
                "language": "English",
                "is_active": True,
            },
        )
        course, _ = Course.objects.update_or_create(
            title="Demo Grade 7 Mathematics",
            subject=subject,
            institution=institution,
            defaults={
                "description": "Local demonstration course used to test learner and teacher journeys.",
                "level": "junior_school",
                "is_published": True,
            },
        )
        Enrollment.objects.update_or_create(
            learner=users[User.Role.LEARNER],
            course=course,
            defaults={"status": Enrollment.Status.ACTIVE},
        )
        resource, _ = Resource.objects.update_or_create(
            title="Demo mathematics resource",
            resource_type=Resource.ResourceType.TEXTBOOK,
            defaults={
                "description": "Local demonstration record for testing the digital library.",
                "level": "junior_school",
                "subject": subject,
                "topic": "Numbers",
                "language": "English",
                "format": "Digital record",
                "author_or_publisher": "Local demonstration record",
                "approval_information": "Demo record. Not a KLB publication and not approval information.",
                "is_published": True,
            },
        )
        activity, _ = Activity.objects.update_or_create(
            course=course,
            title="Demo activity one",
            defaults={
                "activity_type": Activity.ActivityType.LESSON,
                "instructions": "Open this activity to test completion tracking.",
                "order_number": 1,
                "resource": resource,
                "is_published": True,
            },
        )
        Assignment.objects.update_or_create(
            course=course,
            teacher=users[User.Role.TEACHER],
            title="Demo assignment one",
            defaults={
                "instructions": "Use this local record to test draft submission and marking.",
                "due_date": timezone.localdate() + timedelta(days=7),
                "max_marks": 100,
                "is_published": True,
            },
        )

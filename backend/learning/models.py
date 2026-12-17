"""Core KLB LMS learning records."""

from django.conf import settings
from django.db import models


class Level(models.TextChoices):
    PRE_PRIMARY = "pre_primary", "Pre-Primary"
    PRIMARY = "primary", "Primary"
    JUNIOR_SCHOOL = "junior_school", "Junior School"
    SENIOR_SCHOOL = "senior_school", "Senior School"
    TVET = "tvet", "TVET"


class Subject(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, unique=True)
    level = models.CharField(max_length=20, choices=Level.choices)
    grade = models.CharField(max_length=60, blank=True)
    topic = models.CharField(max_length=120, blank=True)
    language = models.CharField(max_length=60, default="English")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "code"]

    def __str__(self):
        return self.name


class Course(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="courses")
    institution = models.ForeignKey(
        "users.Institution",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="courses",
    )
    level = models.CharField(max_length=20, choices=Level.choices)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class Resource(models.Model):
    class ResourceType(models.TextChoices):
        TEXTBOOK = "textbook", "Textbooks and course materials"
        EBOOK = "ebook", "E-books"
        INTERACTIVE = "interactive", "Interactive materials"
        REVISION = "revision", "Revision materials"
        READER = "reader", "Readers"

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    resource_type = models.CharField(max_length=20, choices=ResourceType.choices)
    level = models.CharField(max_length=20, choices=Level.choices, blank=True)
    subject = models.ForeignKey(
        Subject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resources",
    )
    topic = models.CharField(max_length=120, blank=True)
    language = models.CharField(max_length=60, default="English")
    format = models.CharField(max_length=60, blank=True)
    author_or_publisher = models.CharField(max_length=255, blank=True)
    access_conditions = models.TextField(blank=True)
    approval_information = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class Enrollment(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        DROPPED = "dropped", "Dropped"

    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    progress_percentage = models.PositiveIntegerField(default=0)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["learner", "course"], name="unique_learner_course")
        ]

    def __str__(self):
        return f"{self.learner.full_name} - {self.course.title}"


class Activity(models.Model):
    class ActivityType(models.TextChoices):
        LESSON = "lesson", "Lesson"
        READING = "reading", "Reading"
        VIDEO = "video", "Video"
        INTERACTIVE = "interactive", "Interactive"

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="activities")
    title = models.CharField(max_length=255)
    activity_type = models.CharField(max_length=20, choices=ActivityType.choices)
    instructions = models.TextField(blank=True)
    order_number = models.PositiveIntegerField(default=0)
    resource = models.ForeignKey(
        Resource, on_delete=models.SET_NULL, null=True, blank=True, related_name="activities"
    )
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order_number", "id"]

    def __str__(self):
        return self.title


class ActivityCompletion(models.Model):
    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activity_completions"
    )
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="completions")
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["learner", "activity"], name="unique_activity_completion")
        ]

    def __str__(self):
        return f"{self.learner.full_name} - {self.activity.title}"


class Assignment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="assignments")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assignments_created"
    )
    title = models.CharField(max_length=255)
    instructions = models.TextField(blank=True)
    due_date = models.DateField()
    max_marks = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "id"]

    def __str__(self):
        return self.title


class StudentAssignment(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not Started"
        IN_PROGRESS = "in_progress", "In Progress"
        SUBMITTED = "submitted", "Submitted"
        RETURNED = "returned", "Returned"
        GRADED = "graded", "Graded"

    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assignment_submissions"
    )
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    submission_text = models.TextField(blank=True)
    submission_file = models.FileField(upload_to="assignment-submissions/", blank=True)
    grade = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["learner", "assignment"], name="unique_assignment_submission")
        ]

    def __str__(self):
        return f"{self.learner.full_name} - {self.assignment.title}"


class Assessment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="assessments")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assessments_created"
    )
    title = models.CharField(max_length=255)
    instructions = models.TextField(blank=True)
    due_date = models.DateField()
    max_marks = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    attempt_limit = models.PositiveIntegerField(default=1)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "id"]

    def __str__(self):
        return self.title


class StudentAssessment(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not Started"
        IN_PROGRESS = "in_progress", "In Progress"
        SUBMITTED = "submitted", "Submitted"
        MARKED = "marked", "Marked"

    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assessment_attempts"
    )
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="attempts")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    response_text = models.TextField(blank=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    attempt_number = models.PositiveIntegerField(default=1)
    submitted_at = models.DateTimeField(null=True, blank=True)
    marked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at", "id"]

    def __str__(self):
        return f"{self.learner.full_name} - {self.assessment.title}"


class Result(models.Model):
    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="results"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="results")
    title = models.CharField(max_length=255)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    released = models.BooleanField(default=False)
    released_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.learner.full_name} - {self.title}"


class ParentLink(models.Model):
    """Explicit, authorised parent-to-learner link. Never created automatically."""

    class Relationship(models.TextChoices):
        MOTHER = "mother", "Mother"
        FATHER = "father", "Father"
        GUARDIAN = "guardian", "Guardian"
        GRANDPARENT = "grandparent", "Grandparent"

    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parent_links_as_parent"
    )
    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parent_links_as_learner"
    )
    relationship = models.CharField(max_length=20, choices=Relationship.choices)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="parent_links_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["parent", "learner"], name="unique_parent_learner_link")
        ]

    def __str__(self):
        return f"{self.parent.full_name} - {self.learner.full_name}"


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    action = models.CharField(max_length=120)
    details = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} ({self.created_at:%Y-%m-%d %H:%M})"

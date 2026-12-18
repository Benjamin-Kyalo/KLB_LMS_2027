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
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    archived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="archived_activity_completions",
    )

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
    feedback_draft = models.TextField(blank=True)
    grade_draft = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    draft_saved_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    archived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="archived_assignment_submissions",
    )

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
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    archived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="archived_assessment_attempts",
    )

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
    entity_type = models.CharField(max_length=60, blank=True, db_index=True)
    entity_id = models.CharField(max_length=64, blank=True)
    before = models.JSONField(default=dict, blank=True)
    after = models.JSONField(default=dict, blank=True)
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.CharField(max_length=64, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} ({self.created_at:%Y-%m-%d %H:%M})"


class FeedbackTemplate(models.Model):
    """Reusable teacher feedback wording, owned by one teacher."""

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feedback_templates"
    )
    title = models.CharField(max_length=120)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title", "id"]
        constraints = [
            models.UniqueConstraint(fields=["teacher", "title"], name="unique_teacher_feedback_title")
        ]

    def __str__(self):
        return f"{self.teacher.full_name} - {self.title}"


class Notification(models.Model):
    class Category(models.TextChoices):
        ACTION = "action", "Action needed"
        LEARNING = "learning", "Learning"
        ACCOUNT = "account", "Account"
        SYSTEM = "system", "System"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications_sent",
    )
    title = models.CharField(max_length=180)
    message = models.TextField(blank=True)
    link = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.SYSTEM)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["recipient", "is_read"])]

    def __str__(self):
        return f"{self.recipient.full_name} - {self.title}"


class SavedFilter(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_filters"
    )
    entity = models.CharField(max_length=60)
    name = models.CharField(max_length=120)
    query = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "entity", "name"], name="unique_saved_filter")
        ]

    def __str__(self):
        return f"{self.user.email} - {self.entity} - {self.name}"


class RecentItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recent_items"
    )
    item_type = models.CharField(max_length=30)
    item_id = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True)
    link = models.CharField(max_length=255)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item_type", "item_id"], name="unique_recent_item"
            )
        ]

    def __str__(self):
        return f"{self.user.email} - {self.item_type}:{self.item_id}"


class PasswordRecoveryAttempt(models.Model):
    """Records recovery requests for rate limiting without storing raw identifiers."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    identifier_hash = models.CharField(max_length=64, db_index=True)
    ip_address = models.CharField(max_length=64, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class PasswordResetToken(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token_hash = models.CharField(max_length=64, unique=True)
    requested_ip = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Password reset for {self.user.email}"


class ContactMessage(models.Model):
    class Topic(models.TextChoices):
        GENERAL = "general", "General enquiry"
        ACCOUNT = "account", "Platform access"
        PUBLICATION = "publication", "Publication or resource"
        SUPPORT = "support", "Technical support"

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    topic = models.CharField(max_length=20, choices=Topic.choices, default=Topic.GENERAL)
    message = models.TextField()
    status = models.CharField(max_length=20, default="new")
    created_at = models.DateTimeField(auto_now_add=True)
    replied_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.topic}"


class TeachingAssignment(models.Model):
    """Links a teacher to a class/course within an institution."""

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="teaching_assignments"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="teaching_assignments")
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teaching_assignments_made",
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-assigned_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["teacher", "course"], name="unique_teaching_assignment")
        ]

    def __str__(self):
        return f"{self.teacher.full_name} - {self.course.title}"


class CurriculumCompetency(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="competencies")
    code = models.CharField(max_length=50)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    level = models.CharField(max_length=20, choices=Level.choices)
    grade = models.CharField(max_length=60, blank=True)
    strand = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["subject", "grade", "code"]
        constraints = [
            models.UniqueConstraint(fields=["subject", "code"], name="unique_subject_competency_code")
        ]

    def __str__(self):
        return f"{self.code} - {self.title}"


class CourseCompetency(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="competencies")
    competency = models.ForeignKey(
        CurriculumCompetency, on_delete=models.CASCADE, related_name="course_links"
    )
    is_required = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["course", "competency"], name="unique_course_competency")
        ]


class Rubric(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="rubrics"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title", "id"]

    def __str__(self):
        return self.title


class RubricCriterion(models.Model):
    rubric = models.ForeignKey(Rubric, on_delete=models.CASCADE, related_name="criteria")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=4)
    order_number = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order_number", "id"]

    def __str__(self):
        return self.title


class AssignmentRubric(models.Model):
    assignment = models.OneToOneField(
        Assignment, on_delete=models.CASCADE, related_name="rubric_link"
    )
    rubric = models.ForeignKey(Rubric, on_delete=models.PROTECT, related_name="assignment_links")


class RubricMark(models.Model):
    submission = models.ForeignKey(
        StudentAssignment, on_delete=models.CASCADE, related_name="rubric_marks"
    )
    criterion = models.ForeignKey(RubricCriterion, on_delete=models.CASCADE)
    score = models.DecimalField(max_digits=5, decimal_places=2)
    comment = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["submission", "criterion"], name="unique_submission_rubric_criterion"
            )
        ]


class AcademicTerm(models.Model):
    institution = models.ForeignKey(
        "users.Institution", on_delete=models.CASCADE, related_name="academic_terms"
    )
    name = models.CharField(max_length=120)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ["-start_date", "name"]

    def __str__(self):
        return f"{self.institution.name} - {self.name}"


class CalendarEvent(models.Model):
    class Audience(models.TextChoices):
        ALL = "all", "Everyone"
        LEARNERS = "learners", "Learners"
        TEACHERS = "teachers", "Teachers"
        PARENTS = "parents", "Parents or guardians"
        STAFF = "staff", "School staff"

    institution = models.ForeignKey(
        "users.Institution", on_delete=models.CASCADE, related_name="calendar_events"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField(null=True, blank=True)
    audience = models.CharField(max_length=20, choices=Audience.choices, default=Audience.ALL)
    course = models.ForeignKey(
        Course, on_delete=models.SET_NULL, null=True, blank=True, related_name="calendar_events"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="calendar_events_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_at", "title"]


class Discussion(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="discussions")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussions_created"
    )
    title = models.CharField(max_length=255)
    body = models.TextField()
    is_pinned = models.BooleanField(default=False)
    is_locked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_pinned", "-created_at"]


class DiscussionPost(models.Model):
    discussion = models.ForeignKey(Discussion, on_delete=models.CASCADE, related_name="posts")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussion_posts"
    )
    body = models.TextField()
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class Achievement(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField()
    icon = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class LearnerAchievement(models.Model):
    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievements"
    )
    achievement = models.ForeignKey(
        Achievement, on_delete=models.CASCADE, related_name="learner_awards"
    )
    awarded_at = models.DateTimeField(auto_now_add=True)
    awarded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="achievement_awards",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "achievement"], name="unique_learner_achievement"
            )
        ]


class SiteSetting(models.Model):
    brand_name = models.CharField(max_length=120, default="KLB Learn")
    organization_name = models.CharField(max_length=255, default="Kenya Literature Bureau PLC")
    account_action_label = models.CharField(max_length=40, default="Sign In")
    home_heading = models.CharField(max_length=180, default="Learning resources. Practice. Progress.")
    home_supporting = models.TextField(
        default="A digital learning space for accessing educational resources and learning activities."
    )
    home_primary_cta = models.CharField(max_length=40, default="Sign In")
    home_secondary_cta = models.CharField(max_length=60, default="Explore Learning Resources")
    footer_intro = models.TextField(
        default="A digital learning platform for educational resources and learning activities."
    )
    footer_institutional = models.TextField(
        default="A digital learning service of Kenya Literature Bureau PLC."
    )
    support_email = models.EmailField(blank=True)
    support_phone = models.CharField(max_length=60, blank=True)
    marquee_text = models.CharField(max_length=500, blank=True)
    marquee_enabled = models.BooleanField(default=False)
    logo = models.FileField(upload_to="brand/", blank=True)
    favicon = models.FileField(upload_to="brand/", blank=True)
    hero_image = models.FileField(upload_to="brand/", blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site setting"
        verbose_name_plural = "Site settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def current(cls):
        return cls.objects.get_or_create(pk=1)[0]


class Announcement(models.Model):
    title = models.CharField(max_length=180)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    link_label = models.CharField(max_length=80, blank=True)
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Promotion(models.Model):
    title = models.CharField(max_length=180)
    subtitle = models.TextField(blank=True)
    image = models.FileField(upload_to="promotions/")
    link = models.CharField(max_length=255, blank=True)
    link_label = models.CharField(max_length=80, blank=True)
    order_number = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order_number", "-created_at"]

    def __str__(self):
        return self.title

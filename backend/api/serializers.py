import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from learning.models import (
    Achievement,
    Activity,
    ActivityCompletion,
    AcademicTerm,
    Announcement,
    AssignmentRubric,
    Assessment,
    Assignment,
    AuditLog,
    CalendarEvent,
    Course,
    CourseCompetency,
    CurriculumCompetency,
    ContactMessage,
    Discussion,
    DiscussionPost,
    Enrollment,
    FeedbackTemplate,
    LearnerAchievement,
    Notification,
    SiteSetting,
    ParentLink,
    Promotion,
    RecentItem,
    Resource,
    Result,
    Rubric,
    RubricCriterion,
    RubricMark,
    SavedFilter,
    StudentAssessment,
    StudentAssignment,
    Subject,
    TeachingAssignment,
)
from users.models import Institution

User = get_user_model()


def validate_account_password(value):
    try:
        validate_password(value)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages))
    return value


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ("id", "name", "code", "type", "location", "is_active")

    def validate_code(self, value):
        return value.strip().upper()


class UserSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    initials = serializers.SerializerMethodField()
    onboarding_completed = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "initials",
            "role",
            "role_label",
            "institution",
            "institution_name",
            "is_active",
            "date_joined",
            "last_login",
            "onboarding_completed",
        )
        read_only_fields = ("id", "date_joined", "last_login", "is_active")

    def get_initials(self, obj):
        parts = [part for part in re.split(r"\s+", obj.full_name.strip()) if part]
        if not parts:
            return obj.email[:1].upper()
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    def get_onboarding_completed(self, obj):
        return obj.onboarding_completed_at is not None


class ProfileUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(max_length=255)
    email = serializers.EmailField(max_length=254)

    class Meta:
        model = User
        fields = ("full_name", "email")

    def validate_full_name(self, value):
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise serializers.ValidationError("Enter your full name (at least 2 characters).")
        return cleaned

    def validate_email(self, value):
        email = value.strip().lower()
        queryset = User.objects.filter(email__iexact=email)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("An account with this email address already exists.")
        return email


class SubjectSerializer(serializers.ModelSerializer):
    level_label = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = Subject
        fields = (
            "id",
            "name",
            "code",
            "level",
            "level_label",
            "grade",
            "topic",
            "language",
            "is_active",
        )

    def validate_code(self, value):
        return value.strip().upper()


class CourseSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    level_label = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "description",
            "subject",
            "subject_name",
            "institution",
            "institution_name",
            "level",
            "level_label",
            "is_published",
            "created_at",
        )
        read_only_fields = ("created_at",)


class ResourceSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    resource_type_label = serializers.CharField(source="get_resource_type_display", read_only=True)
    level_label = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = Resource
        fields = (
            "id",
            "title",
            "description",
            "resource_type",
            "resource_type_label",
            "level",
            "level_label",
            "subject",
            "subject_name",
            "topic",
            "language",
            "format",
            "author_or_publisher",
            "access_conditions",
            "approval_information",
            "is_published",
            "created_at",
        )
        read_only_fields = ("created_at",)


class EnrollmentSerializer(serializers.ModelSerializer):
    course_detail = CourseSerializer(source="course", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Enrollment
        fields = (
            "id",
            "learner",
            "learner_name",
            "course",
            "course_title",
            "course_detail",
            "status",
            "progress_percentage",
            "enrolled_at",
        )
        read_only_fields = ("enrolled_at",)


class ActivitySerializer(serializers.ModelSerializer):
    activity_type_label = serializers.CharField(source="get_activity_type_display", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Activity
        fields = (
            "id",
            "course",
            "course_title",
            "title",
            "activity_type",
            "activity_type_label",
            "instructions",
            "order_number",
            "resource",
            "is_published",
            "created_at",
        )
        read_only_fields = ("created_at",)


class ActivityCompletionSerializer(serializers.ModelSerializer):
    activity_title = serializers.CharField(source="activity.title", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)
    course_title = serializers.CharField(source="activity.course.title", read_only=True)
    archived_by_name = serializers.CharField(source="archived_by.full_name", read_only=True)

    class Meta:
        model = ActivityCompletion
        fields = (
            "id",
            "learner",
            "learner_name",
            "activity",
            "activity_title",
            "course_title",
            "completed_at",
            "is_archived",
            "archived_at",
            "archived_by",
            "archived_by_name",
        )
        read_only_fields = ("completed_at", "is_archived", "archived_at", "archived_by", "archived_by_name")


class AssignmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)

    class Meta:
        model = Assignment
        fields = (
            "id",
            "course",
            "course_title",
            "title",
            "instructions",
            "due_date",
            "max_marks",
            "is_published",
            "teacher",
            "teacher_name",
            "created_at",
        )
        read_only_fields = ("teacher_name", "course_title", "created_at")


class StudentAssignmentSerializer(serializers.ModelSerializer):
    assignment_detail = AssignmentSerializer(source="assignment", read_only=True)
    submission_file_url = serializers.SerializerMethodField()
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)
    archived_by_name = serializers.CharField(source="archived_by.full_name", read_only=True)

    class Meta:
        model = StudentAssignment
        fields = (
            "id",
            "learner",
            "learner_name",
            "assignment",
            "assignment_detail",
            "status",
            "submission_text",
            "submission_file",
            "submission_file_url",
            "grade",
            "feedback",
            "feedback_draft",
            "grade_draft",
            "draft_saved_at",
            "submitted_at",
            "reviewed_at",
            "is_archived",
            "archived_at",
            "archived_by",
            "archived_by_name",
        )
        read_only_fields = (
            "is_archived",
            "archived_at",
            "archived_by",
            "archived_by_name",
            "draft_saved_at",
        )

    def get_submission_file_url(self, obj):
        request = self.context.get("request")
        if obj.submission_file and request:
            return request.build_absolute_uri(obj.submission_file.url)
        return None


class StudentAssignmentSubmitSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentAssignment
        fields = ("submission_text", "submission_file")


class AssessmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)

    class Meta:
        model = Assessment
        fields = (
            "id",
            "course",
            "course_title",
            "title",
            "instructions",
            "due_date",
            "max_marks",
            "attempt_limit",
            "is_published",
            "teacher",
            "teacher_name",
            "created_at",
        )
        read_only_fields = ("teacher_name", "course_title", "created_at")


class StudentAssessmentSerializer(serializers.ModelSerializer):
    assessment_detail = AssessmentSerializer(source="assessment", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)
    archived_by_name = serializers.CharField(source="archived_by.full_name", read_only=True)

    class Meta:
        model = StudentAssessment
        fields = (
            "id",
            "learner",
            "learner_name",
            "assessment",
            "assessment_detail",
            "status",
            "response_text",
            "score",
            "feedback",
            "attempt_number",
            "submitted_at",
            "marked_at",
            "is_archived",
            "archived_at",
            "archived_by",
            "archived_by_name",
        )
        read_only_fields = ("is_archived", "archived_at", "archived_by", "archived_by_name")


class ResultSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)

    class Meta:
        model = Result
        fields = (
            "id",
            "learner",
            "learner_name",
            "course",
            "course_title",
            "title",
            "score",
            "feedback",
            "released",
            "released_at",
            "created_at",
        )
        read_only_fields = ("created_at",)


class ParentLinkSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.full_name", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = ParentLink
        fields = (
            "id",
            "parent",
            "parent_name",
            "learner",
            "learner_name",
            "relationship",
            "is_active",
            "created_by",
            "created_by_name",
            "created_at",
        )
        read_only_fields = ("created_at", "created_by", "created_by_name")

    def validate_parent(self, value):
        if value.role != User.Role.PARENT:
            raise serializers.ValidationError("The linked account must have the parent or guardian role.")
        return value

    def validate_learner(self, value):
        if value.role != User.Role.LEARNER:
            raise serializers.ValidationError("The linked account must have the learner role.")
        return value


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.full_name", read_only=True)
    actor_email = serializers.CharField(source="actor.email", read_only=True)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "actor",
            "actor_name",
            "actor_email",
            "action",
            "entity_type",
            "entity_id",
            "before",
            "after",
            "details",
            "ip_address",
            "user_agent",
            "created_at",
        )
        read_only_fields = (
            "actor",
            "actor_name",
            "actor_email",
            "created_at",
            "ip_address",
            "user_agent",
        )


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("full_name", "role", "institution", "is_active")


class AdminUserWriteSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "role",
            "institution",
            "is_active",
            "is_staff",
            "password",
        )
        read_only_fields = ("id",)

    def validate_email(self, value):
        email = value.strip().lower()
        queryset = User.objects.filter(email__iexact=email)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("An account with this email address already exists.")
        return email

    def validate_full_name(self, value):
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise serializers.ValidationError("Enter a full name (at least 2 characters).")
        return cleaned

    def validate_password(self, value):
        if value:
            return validate_account_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password", "")
        user = User(**validated_data)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", "")
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class FeedbackTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeedbackTemplate
        fields = ("id", "title", "text", "created_at", "updated_at")
        read_only_fields = ("created_at", "updated_at")

    def validate_title(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Enter a short title for this reusable comment.")
        return cleaned[:120]

    def validate_text(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Enter the reusable feedback text.")
        return cleaned


class NotificationSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source="get_category_display", read_only=True)
    actor_name = serializers.CharField(source="actor.full_name", read_only=True)

    class Meta:
        model = Notification
        fields = (
            "id",
            "title",
            "message",
            "link",
            "category",
            "category_label",
            "actor_name",
            "is_read",
            "read_at",
            "created_at",
        )


class SavedFilterSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedFilter
        fields = ("id", "entity", "name", "query", "created_at")
        read_only_fields = ("created_at",)

    def validate_name(self, value):
        cleaned = " ".join(value.split())
        if not cleaned:
            raise serializers.ValidationError("Enter a name for the saved filter.")
        return cleaned[:120]

    def validate_entity(self, value):
        cleaned = value.strip()[:60]
        if not cleaned:
            raise serializers.ValidationError("A table name is required.")
        return cleaned


class RecentItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecentItem
        fields = ("id", "item_type", "item_id", "title", "subtitle", "link", "updated_at")


class TeachingAssignmentSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)
    teacher_email = serializers.CharField(source="teacher.email", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)
    institution_name = serializers.CharField(source="course.institution.name", read_only=True)
    assigned_by_name = serializers.CharField(source="assigned_by.full_name", read_only=True)

    class Meta:
        model = TeachingAssignment
        fields = (
            "id",
            "teacher",
            "teacher_name",
            "teacher_email",
            "course",
            "course_title",
            "institution_name",
            "assigned_by",
            "assigned_by_name",
            "assigned_at",
            "is_active",
        )
        read_only_fields = ("assigned_at", "assigned_by", "assigned_by_name")

    def validate(self, attrs):
        request = self.context.get("request")
        institution = getattr(getattr(request, "user", None), "institution", None)
        teacher = attrs.get("teacher", getattr(self.instance, "teacher", None))
        course = attrs.get("course", getattr(self.instance, "course", None))
        if teacher is None or course is None:
            return attrs
        if teacher.role != User.Role.TEACHER:
            raise serializers.ValidationError({"teacher": "Select an account with the teacher role."})
        if institution is not None:
            if teacher.institution_id != institution.id:
                raise serializers.ValidationError(
                    {"teacher": "Select a teacher from your institution."}
                )
            if course.institution_id != institution.id:
                raise serializers.ValidationError(
                    {"course": "Select a class that belongs to your institution."}
                )
        query = TeachingAssignment.objects.filter(teacher=teacher, course=course)
        if self.instance:
            query = query.exclude(pk=self.instance.pk)
        if query.exists():
            raise serializers.ValidationError("This teacher is already assigned to that class.")
        return attrs


class CurriculumCompetencySerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    level_label = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = CurriculumCompetency
        fields = (
            "id", "subject", "subject_name", "code", "title", "description",
            "level", "level_label", "grade", "strand", "is_active", "created_at",
        )
        read_only_fields = ("created_at",)


class RubricCriterionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RubricCriterion
        fields = ("id", "rubric", "title", "description", "max_score", "order_number")


class RubricSerializer(serializers.ModelSerializer):
    criteria = RubricCriterionSerializer(many=True, read_only=True)

    class Meta:
        model = Rubric
        fields = ("id", "title", "description", "criteria", "created_at", "updated_at")
        read_only_fields = ("created_at", "updated_at")


class RubricMarkSerializer(serializers.ModelSerializer):
    criterion_title = serializers.CharField(source="criterion.title", read_only=True)

    class Meta:
        model = RubricMark
        fields = ("id", "submission", "criterion", "criterion_title", "score", "comment")


class AcademicTermSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)

    class Meta:
        model = AcademicTerm
        fields = (
            "id", "institution", "institution_name", "name", "start_date", "end_date", "is_current",
        )


class CalendarEventSerializer(serializers.ModelSerializer):
    audience_label = serializers.CharField(source="get_audience_display", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = CalendarEvent
        fields = (
            "id", "institution", "title", "description", "start_at", "end_at",
            "audience", "audience_label", "course", "course_title", "created_by", "created_at",
        )
        read_only_fields = ("created_by", "created_at")


class DiscussionPostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)

    class Meta:
        model = DiscussionPost
        fields = ("id", "discussion", "author", "author_name", "body", "is_deleted", "created_at")
        read_only_fields = ("author", "is_deleted", "created_at")


class DiscussionSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)
    posts = DiscussionPostSerializer(many=True, read_only=True)

    class Meta:
        model = Discussion
        fields = (
            "id", "course", "course_title", "author", "author_name", "title", "body",
            "is_pinned", "is_locked", "posts", "created_at",
        )
        read_only_fields = ("author", "created_at")


class LearnerAchievementSerializer(serializers.ModelSerializer):
    achievement_name = serializers.CharField(source="achievement.name", read_only=True)
    achievement_description = serializers.CharField(source="achievement.description", read_only=True)
    achievement_icon = serializers.CharField(source="achievement.icon", read_only=True)

    class Meta:
        model = LearnerAchievement
        fields = (
            "id", "learner", "achievement", "achievement_name", "achievement_description",
            "achievement_icon", "awarded_at", "awarded_by",
        )
        read_only_fields = ("learner", "awarded_at", "awarded_by")


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = (
            "id", "name", "email", "phone", "topic", "message",
            "status", "created_at", "replied_at",
        )
        read_only_fields = ("name", "email", "phone", "topic", "message", "created_at")


class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcement
        fields = (
            "id", "title", "message", "link", "link_label", "is_active",
            "starts_at", "ends_at", "created_at",
        )
        read_only_fields = ("created_at",)


class PromotionSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Promotion
        fields = (
            "id", "title", "subtitle", "image", "image_url", "link",
            "link_label", "order_number", "is_active", "created_at",
        )
        read_only_fields = ("created_at",)

    def get_image_url(self, obj):
        if not obj.image:
            return ""
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url


class SiteSettingSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    favicon_url = serializers.SerializerMethodField()
    hero_image_url = serializers.SerializerMethodField()

    class Meta:
        model = SiteSetting
        fields = (
            "id", "brand_name", "organization_name", "account_action_label",
            "home_heading", "home_supporting", "home_primary_cta", "home_secondary_cta",
            "footer_intro", "footer_institutional", "support_email", "support_phone",
            "marquee_text", "marquee_enabled", "logo", "favicon", "hero_image",
            "logo_url", "favicon_url", "hero_image_url", "updated_at",
        )
        read_only_fields = ("id", "updated_at")

    def get_logo_url(self, obj):
        return self._file_url(obj.logo)

    def get_favicon_url(self, obj):
        return self._file_url(obj.favicon)

    def get_hero_image_url(self, obj):
        return self._file_url(obj.hero_image)

    def _file_url(self, value):
        if not value:
            return ""
        request = self.context.get("request")
        url = value.url
        return request.build_absolute_uri(url) if request else url

from django.contrib.auth import get_user_model
from rest_framework import serializers

from learning.models import (
    Activity,
    ActivityCompletion,
    Assessment,
    Assignment,
    AuditLog,
    Course,
    Enrollment,
    ParentLink,
    Resource,
    Result,
    StudentAssessment,
    StudentAssignment,
    Subject,
)
from users.models import Institution

User = get_user_model()


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ("id", "name", "code", "type", "location", "is_active")


class UserSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    role_label = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "role",
            "role_label",
            "institution",
            "institution_name",
            "is_active",
            "date_joined",
        )
        read_only_fields = ("id", "date_joined", "is_active")


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("full_name", "email")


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


class CourseSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    institution_name = serializers.CharField(source="institution.name", read_only=True)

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
            "is_published",
        )


class ResourceSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    resource_type_label = serializers.CharField(source="get_resource_type_display", read_only=True)

    class Meta:
        model = Resource
        fields = (
            "id",
            "title",
            "description",
            "resource_type",
            "resource_type_label",
            "level",
            "subject",
            "subject_name",
            "topic",
            "language",
            "format",
            "author_or_publisher",
            "access_conditions",
            "approval_information",
            "is_published",
        )


class EnrollmentSerializer(serializers.ModelSerializer):
    course_detail = CourseSerializer(source="course", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)

    class Meta:
        model = Enrollment
        fields = (
            "id",
            "learner",
            "learner_name",
            "course",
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
        )


class ActivityCompletionSerializer(serializers.ModelSerializer):
    activity_title = serializers.CharField(source="activity.title", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)

    class Meta:
        model = ActivityCompletion
        fields = ("id", "learner", "learner_name", "activity", "activity_title", "completed_at")
        read_only_fields = ("completed_at",)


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
        )
        read_only_fields = ("teacher_name", "course_title")


class StudentAssignmentSerializer(serializers.ModelSerializer):
    assignment_detail = AssignmentSerializer(source="assignment", read_only=True)
    submission_file_url = serializers.SerializerMethodField()
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)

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
            "submitted_at",
            "reviewed_at",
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
        )
        read_only_fields = ("teacher_name", "course_title")


class StudentAssessmentSerializer(serializers.ModelSerializer):
    assessment_detail = AssessmentSerializer(source="assessment", read_only=True)
    learner_name = serializers.CharField(source="learner.full_name", read_only=True)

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
        )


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
            "created_at",
        )
        read_only_fields = ("created_at",)


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.full_name", read_only=True)

    class Meta:
        model = AuditLog
        fields = ("id", "actor", "actor_name", "action", "details", "created_at")
        read_only_fields = ("created_at",)


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("full_name", "role", "institution", "is_active")


class AdminUserWriteSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=False)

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

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance

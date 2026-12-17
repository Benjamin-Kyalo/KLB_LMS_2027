from django.contrib import admin

from .models import (
    Activity,
    Assessment,
    Assignment,
    Course,
    Enrollment,
    ParentLink,
    Resource,
    Result,
    Subject,
)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "level", "grade", "topic", "is_active")
    list_filter = ("level", "is_active")
    search_fields = ("name", "code", "topic")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "institution", "level", "is_published")
    list_filter = ("level", "is_published")
    search_fields = ("title", "description")


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "resource_type", "level", "subject", "is_published")
    list_filter = ("resource_type", "level", "is_published")
    search_fields = ("title", "description", "author_or_publisher")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("learner", "course", "status", "progress_percentage")
    list_filter = ("status",)
    search_fields = ("learner__full_name", "course__title")


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "activity_type", "order_number", "is_published")
    list_filter = ("activity_type", "is_published")


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "teacher", "due_date", "is_published")
    list_filter = ("is_published",)


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "teacher", "due_date", "is_published")
    list_filter = ("is_published",)


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("learner", "course", "title", "score", "released")
    list_filter = ("released",)


@admin.register(ParentLink)
class ParentLinkAdmin(admin.ModelAdmin):
    list_display = ("parent", "learner", "relationship", "is_active", "created_by")
    list_filter = ("is_active", "relationship")

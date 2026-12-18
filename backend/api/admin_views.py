"""Admin CRUD, dashboard, audit, curriculum and table endpoints."""

import json
from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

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
from users.models import Institution, User

from .pagination import LargeTablePagination
from .serializers import (
    ActivityCompletionSerializer,
    ActivitySerializer,
    AssessmentSerializer,
    AssignmentSerializer,
    AuditLogSerializer,
    AdminUserWriteSerializer,
    CourseSerializer,
    EnrollmentSerializer,
    InstitutionSerializer,
    ParentLinkSerializer,
    ResourceSerializer,
    ResultSerializer,
    StudentAssessmentSerializer,
    StudentAssignmentSerializer,
    SubjectSerializer,
    UserSerializer,
)
from .services import csv_response, log_action, snapshot

PERMISSION_MESSAGE = (
    "You do not have permission to make this change. Contact the KLB Learn administrator "
    "if you believe you need access."
)


def require_roles(user, *roles):
    if user.is_superuser:
        return
    if user.role not in roles:
        raise PermissionDenied(PERMISSION_MESSAGE)


def _admin_log(request, action, details=None):
    from .services import log_event

    log_event(request, request.user, action, "admin", details=details or {})


def _parse_bool(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    return str(value).lower() in ("1", "true", "yes", "on")


def _date_range(request, default_days=30):
    end = parse_date(request.query_params.get("end") or "") or timezone.localdate()
    start = parse_date(request.query_params.get("start") or "") or (end - timedelta(days=default_days - 1))
    if start > end:
        start, end = end, start
    return start, end


def _apply_common_filters(queryset, request, search_fields=(), ordering_fields=None, default_ordering="-id"):
    ordering_fields = ordering_fields or []
    search = (request.query_params.get("search") or "").strip()
    if search and search_fields:
        q = Q()
        for field in search_fields:
            q |= Q(**{f"{field}__icontains": search})
        queryset = queryset.filter(q)

    ordering = (request.query_params.get("ordering") or default_ordering).strip()
    allowed = set(ordering_fields) | {f"-{f}" for f in ordering_fields}
    if ordering and allowed and ordering not in allowed:
        ordering = default_ordering
    if ordering:
        queryset = queryset.order_by(ordering)
    return queryset


def _impact_counts(entity, instance):
    pk = instance.pk
    counts = {}
    if entity == "institution":
        counts = {
            "users": User.objects.filter(institution=pk).count(),
            "courses": Course.objects.filter(institution=pk).count(),
            "teaching_assignments": Enrollment.objects.filter(course__institution=pk).count(),
        }
    elif entity == "user":
        counts = {
            "enrolments": Enrollment.objects.filter(learner=pk).count(),
            "submissions": StudentAssignment.objects.filter(learner=pk).count(),
            "assessment_attempts": StudentAssessment.objects.filter(learner=pk).count(),
            "activity_completions": ActivityCompletion.objects.filter(learner=pk).count(),
            "parent_links": ParentLink.objects.filter(Q(parent=pk) | Q(learner=pk)).count(),
            "audit_logs": AuditLog.objects.filter(actor=pk).count(),
        }
    elif entity == "subject":
        counts = {
            "courses": Course.objects.filter(subject=pk).count(),
            "resources": Resource.objects.filter(subject=pk).count(),
        }
    elif entity == "course":
        counts = {
            "enrolments": Enrollment.objects.filter(course=pk).count(),
            "activities": Activity.objects.filter(course=pk).count(),
            "assignments": Assignment.objects.filter(course=pk).count(),
            "assessments": Assessment.objects.filter(course=pk).count(),
            "results": Result.objects.filter(course=pk).count(),
        }
    elif entity == "resource":
        counts = {"activities_using_resource": Activity.objects.filter(resource=pk).count()}
    elif entity == "enrolment":
        counts = {}
    elif entity == "activity":
        counts = {"completions": ActivityCompletion.objects.filter(activity=pk).count()}
    elif entity == "assignment":
        counts = {"submissions": StudentAssignment.objects.filter(assignment=pk).count()}
    elif entity == "assessment":
        counts = {"attempts": StudentAssessment.objects.filter(assessment=pk).count()}
    elif entity == "result":
        counts = {}
    elif entity == "parent_link":
        counts = {}
    elif entity == "activity_completion":
        counts = {}
    elif entity == "student_assignment":
        counts = {}
    elif entity == "student_assessment":
        counts = {}
    counts["total_related"] = sum(int(v) for v in counts.values())
    return counts


class AdminTableMixin:
    permission_classes = [IsAuthenticated]
    pagination_class = LargeTablePagination
    search_fields = ()
    ordering_fields = ()
    default_ordering = "-id"
    entity_name = ""
    export_columns = ()

    def check_admin(self):
        require_roles(self.request.user, User.Role.ADMIN)

    def filter_queryset(self, queryset):
        return _apply_common_filters(
            queryset,
            self.request,
            search_fields=self.search_fields,
            ordering_fields=self.ordering_fields,
            default_ordering=self.default_ordering,
        )

    def list(self, request, *args, **kwargs):
        self.check_admin()
        queryset = self.filter_queryset(self.get_queryset())
        if request.query_params.get("export") == "csv":
            if not self.export_columns:
                raise ValidationError({"export": ["CSV export is not available for this table."]})
            rows = queryset[:5000]
            filename = f"klb-{self.entity_name or 'export'}.csv"
            return csv_response(filename, self.export_columns, rows)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class AdminArchiveMixin:
    """Archive/restore instead of permanent delete for learner record entities."""

    archive_entity = ""

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        if hasattr(instance, "is_archived"):
            instance.is_archived = True
            instance.archived_at = timezone.now()
            instance.archived_by = self.request.user
            instance.save(update_fields=["is_archived", "archived_at", "archived_by"])
            log_action(self.request, self.request.user, "Archived", self.archive_entity or self.entity_name, instance, before, snapshot(instance))
            return
        pk = instance.pk
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", self.archive_entity or self.entity_name, pk, before=before)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        if hasattr(instance, "is_archived"):
            return Response({"detail": "Record archived. You can restore it if needed.", "id": instance.pk, "archived": True})
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminRestoreView(APIView):
    permission_classes = [IsAuthenticated]
    model = None
    entity_name = ""
    serializer_class = None

    def post(self, request, pk):
        require_roles(request.user, User.Role.ADMIN)
        obj = get_object_or_404(self.model, pk=pk)
        before = snapshot(obj)
        if not getattr(obj, "is_archived", False):
            return Response({"detail": "This record is not archived."})
        obj.is_archived = False
        obj.archived_at = None
        obj.archived_by = None
        obj.save(update_fields=["is_archived", "archived_at", "archived_by"])
        log_action(request, request.user, "Restored", self.entity_name, obj, before, snapshot(obj))
        data = self.serializer_class(obj, context={"request": request}).data if self.serializer_class else {"id": obj.pk}
        return Response({"detail": "Record restored.", "record": data})


class AdminImpactView(APIView):
    permission_classes = [IsAuthenticated]
    model = None
    entity_name = ""

    def get(self, request, pk):
        require_roles(request.user, User.Role.ADMIN)
        obj = get_object_or_404(self.model, pk=pk)
        return Response({"entity": self.entity_name, "id": obj.pk, "impact": _impact_counts(self.entity_name, obj)})

class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.ADMIN)
        start, end = _date_range(request, default_days=7)
        today = timezone.localdate()
        role_counts = {
            row["role"]: row["count"]
            for row in User.objects.values("role").annotate(count=Count("id"))
        }
        users_by_role = [
            {"role": value, "label": label, "count": role_counts.get(value, 0)}
            for value, label in User.Role.choices
        ]
        activity_trend = []
        cursor = start
        while cursor <= end:
            activity_trend.append(
                {
                    "date": cursor.isoformat(),
                    "label": cursor.strftime("%d %b"),
                    "count": AuditLog.objects.filter(created_at__date=cursor).count(),
                }
            )
            cursor += timedelta(days=1)
        # limit trend to last 31 points for chart sanity
        if len(activity_trend) > 31:
            step = max(1, len(activity_trend) // 31)
            activity_trend = activity_trend[::step]

        recent_logs = AuditLog.objects.select_related("actor").filter(
            created_at__date__gte=start, created_at__date__lte=end
        )[:8]

        return Response(
            {
                "period": {"start": start.isoformat(), "end": end.isoformat()},
                "institutions": Institution.objects.count(),
                "users": User.objects.count(),
                "subjects": Subject.objects.count(),
                "courses": Course.objects.count(),
                "published_courses": Course.objects.filter(is_published=True).count(),
                "resources": Resource.objects.count(),
                "published_resources": Resource.objects.filter(is_published=True).count(),
                "enrolments": Enrollment.objects.count(),
                "assignments": Assignment.objects.count(),
                "assessments": Assessment.objects.count(),
                "parent_links": ParentLink.objects.count(),
                "activity_logs": AuditLog.objects.count(),
                "activity_completions": ActivityCompletion.objects.filter(is_archived=False).count(),
                "submissions": StudentAssignment.objects.filter(is_archived=False).count(),
                "assessment_attempts": StudentAssessment.objects.filter(is_archived=False).count(),
                "pending_reviews": StudentAssignment.objects.filter(
                    is_archived=False, status=StudentAssignment.Status.SUBMITTED
                ).count(),
                "users_by_role": users_by_role,
                "activity_trend": activity_trend,
                "recent_activity": AuditLogSerializer(recent_logs, many=True).data,
            }
        )


class AdminDashboardExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.ADMIN)
        start, end = _date_range(request, default_days=30)
        logs = AuditLog.objects.filter(created_at__date__gte=start, created_at__date__lte=end).select_related("actor")
        return csv_response(
            f"klb-dashboard-activity-{start.isoformat()}-to-{end.isoformat()}.csv",
            [
                ("Date/Time", "created_at"),
                ("Action", "action"),
                ("Actor", lambda r: r.actor.full_name if r.actor else ""),
                ("Actor email", lambda r: r.actor.email if r.actor else ""),
                ("Entity", "entity_type"),
                ("Entity ID", "entity_id"),
                ("IP address", "ip_address"),
            ],
            logs,
        )


class AdminCurriculumTreeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.ADMIN)
        subjects = Subject.objects.all().order_by("name").prefetch_related(
            "courses__activities", "courses__assignments", "courses__assessments", "resources"
        )
        tree = []
        for subject in subjects:
            courses = []
            for course in subject.courses.all().order_by("title"):
                courses.append(
                    {
                        "id": course.pk,
                        "title": course.title,
                        "is_published": course.is_published,
                        "level": course.level,
                        "institution_id": course.institution_id,
                        "activities": [
                            {"id": a.pk, "title": a.title, "is_published": a.is_published, "order_number": a.order_number}
                            for a in course.activities.all().order_by("order_number", "id")
                        ],
                        "assignments": [
                            {"id": a.pk, "title": a.title, "due_date": a.due_date.isoformat(), "is_published": a.is_published}
                            for a in course.assignments.all().order_by("-due_date", "-id")
                        ],
                        "assessments": [
                            {"id": a.pk, "title": a.title, "due_date": a.due_date.isoformat(), "is_published": a.is_published}
                            for a in course.assessments.all().order_by("-due_date", "-id")
                        ],
                    }
                )
            resources = [
                {"id": r.pk, "title": r.title, "resource_type": r.resource_type, "is_published": r.is_published}
                for r in subject.resources.all().order_by("title")
            ]
            tree.append(
                {
                    "id": subject.pk,
                    "name": subject.name,
                    "code": subject.code,
                    "level": subject.level,
                    "grade": subject.grade,
                    "is_active": subject.is_active,
                    "courses": courses,
                    "resources": resources,
                    "counts": {
                        "courses": len(courses),
                        "resources": len(resources),
                        "activities": sum(len(c["activities"]) for c in courses),
                        "assignments": sum(len(c["assignments"]) for c in courses),
                        "assessments": sum(len(c["assessments"]) for c in courses),
                    },
                }
            )
        return Response({"results": tree})


class AdminInstitutionsView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = InstitutionSerializer
    search_fields = ("name", "code", "type", "location")
    ordering_fields = ("name", "code", "type", "id")
    default_ordering = "name"
    entity_name = "institution"
    export_columns = [("Name", "name"), ("Code", "code"), ("Type", "type"), ("Location", "location"), ("Active", "is_active")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Institution.objects.all()
        active = _parse_bool(self.request.query_params.get("is_active"))
        if active is not None:
            qs = qs.filter(is_active=active)
        type_filter = (self.request.query_params.get("type") or "").strip()
        if type_filter:
            qs = qs.filter(type__icontains=type_filter)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "institution", obj, after=snapshot(obj))


class AdminInstitutionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = InstitutionSerializer
    permission_classes = [IsAuthenticated]
    queryset = Institution.objects.all()

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("institution", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "institution", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("institution", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "institution", pk, before=before, details={"impact": impact})


class AdminUsersView(AdminTableMixin, generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    search_fields = ("full_name", "email", "role", "institution__name")
    ordering_fields = ("full_name", "email", "role", "date_joined", "last_login", "id")
    default_ordering = "full_name"
    entity_name = "user"
    export_columns = [("Name", "full_name"), ("Email", "email"), ("Role", "role"), ("Institution", lambda r: r.institution.name if r.institution else ""), ("Active", "is_active"), ("Date joined", "date_joined"), ("Last login", "last_login")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = User.objects.all().select_related("institution")
        role = (self.request.query_params.get("role") or "").strip()
        if role:
            qs = qs.filter(role=role)
        active = _parse_bool(self.request.query_params.get("is_active"))
        if active is not None:
            qs = qs.filter(is_active=active)
        institution = self.request.query_params.get("institution")
        if institution:
            qs = qs.filter(institution_id=institution)
        return qs

    def get_serializer_class(self):
        return AdminUserWriteSerializer if self.request.method == "POST" else UserSerializer

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        user = serializer.save()
        log_action(self.request, self.request.user, "Created", "user", user, after=snapshot(user))


class AdminUserDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    queryset = User.objects.all().select_related("institution")

    def get_serializer_class(self):
        return AdminUserWriteSerializer if self.request.method in ("PUT", "PATCH") else UserSerializer

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = UserSerializer(obj).data
        data["impact"] = _impact_counts("user", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        user = serializer.save()
        log_action(self.request, self.request.user, "Updated", "user", user, before, snapshot(user))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        if instance == self.request.user:
            raise PermissionDenied("You cannot delete your own account while signed in.")
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("user", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "user", pk, before=before, details={"impact": impact})


class AdminCurriculumView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = SubjectSerializer
    search_fields = ("name", "code", "level", "grade", "topic", "language")
    ordering_fields = ("name", "code", "level", "grade", "id")
    default_ordering = "name"
    entity_name = "subject"
    export_columns = [("Name", "name"), ("Code", "code"), ("Level", "level"), ("Grade", "grade"), ("Topic", "topic"), ("Language", "language"), ("Active", "is_active")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Subject.objects.all()
        level = (self.request.query_params.get("level") or "").strip()
        if level:
            qs = qs.filter(level=level)
        active = _parse_bool(self.request.query_params.get("is_active"))
        if active is not None:
            qs = qs.filter(is_active=active)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "subject", obj, after=snapshot(obj))


class AdminCurriculumDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]
    queryset = Subject.objects.all()

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("subject", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "subject", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("subject", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "subject", pk, before=before, details={"impact": impact})

class AdminDigitalLibraryView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = ResourceSerializer
    search_fields = ("title", "description", "topic", "author_or_publisher", "subject__name")
    ordering_fields = ("title", "resource_type", "level", "created_at", "id")
    default_ordering = "title"
    entity_name = "resource"
    export_columns = [("Title", "title"), ("Type", "resource_type"), ("Subject", lambda r: r.subject.name if r.subject else ""), ("Level", "level"), ("Published", "is_published"), ("Topic", "topic")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Resource.objects.all().select_related("subject")
        for field in ("resource_type", "level", "subject"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        published = _parse_bool(self.request.query_params.get("is_published"))
        if published is not None:
            qs = qs.filter(is_published=published)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "resource", obj, after=snapshot(obj))


class AdminDigitalLibraryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [IsAuthenticated]
    queryset = Resource.objects.all().select_related("subject")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("resource", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "resource", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("resource", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "resource", pk, before=before, details={"impact": impact})


class AdminCoursesView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = CourseSerializer
    search_fields = ("title", "description", "subject__name", "institution__name", "level")
    ordering_fields = ("title", "created_at", "level", "id")
    default_ordering = "title"
    entity_name = "course"
    export_columns = [("Title", "title"), ("Subject", lambda r: r.subject.name if r.subject else ""), ("Institution", lambda r: r.institution.name if r.institution else ""), ("Level", "level"), ("Published", "is_published")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Course.objects.all().select_related("subject", "institution")
        for field in ("subject", "institution", "level"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        published = _parse_bool(self.request.query_params.get("is_published"))
        if published is not None:
            qs = qs.filter(is_published=published)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "course", obj, after=snapshot(obj))


class AdminCourseDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]
    queryset = Course.objects.all().select_related("subject", "institution")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("course", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "course", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("course", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "course", pk, before=before, details={"impact": impact})


class AdminEnrollmentsView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = EnrollmentSerializer
    search_fields = ("learner__full_name", "learner__email", "course__title")
    ordering_fields = ("enrolled_at", "status", "progress_percentage", "id")
    default_ordering = "-enrolled_at"
    entity_name = "enrolment"
    export_columns = [("Learner", lambda r: r.learner.full_name), ("Course", lambda r: r.course.title), ("Status", "status"), ("Progress %", "progress_percentage"), ("Enrolled at", "enrolled_at")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Enrollment.objects.all().select_related("learner", "course", "course__subject")
        for field in ("learner", "course", "status"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "enrolment", obj, after=snapshot(obj))


class AdminEnrollmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = Enrollment.objects.all().select_related("learner", "course")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("enrolment", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "enrolment", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "enrolment", pk, before=before)


class AdminLearningContentView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = ActivitySerializer
    search_fields = ("title", "instructions", "course__title")
    ordering_fields = ("order_number", "title", "created_at", "id")
    default_ordering = "order_number"
    entity_name = "activity"
    export_columns = [("Title", "title"), ("Course", lambda r: r.course.title), ("Type", "activity_type"), ("Order", "order_number"), ("Published", "is_published")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Activity.objects.all().select_related("course", "resource")
        for field in ("course", "activity_type"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        published = _parse_bool(self.request.query_params.get("is_published"))
        if published is not None:
            qs = qs.filter(is_published=published)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "activity", obj, after=snapshot(obj))


class AdminLearningContentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ActivitySerializer
    permission_classes = [IsAuthenticated]
    queryset = Activity.objects.all().select_related("course")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("activity", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "activity", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("activity", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "activity", pk, before=before, details={"impact": impact})

class AdminAssignmentsView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = AssignmentSerializer
    search_fields = ("title", "instructions", "course__title", "teacher__full_name")
    ordering_fields = ("due_date", "title", "created_at", "id")
    default_ordering = "-due_date"
    entity_name = "assignment"
    export_columns = [("Title", "title"), ("Course", lambda r: r.course.title), ("Teacher", lambda r: r.teacher.full_name if r.teacher else ""), ("Due date", "due_date"), ("Max marks", "max_marks"), ("Published", "is_published")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Assignment.objects.all().select_related("course", "teacher")
        for field in ("course", "teacher"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        published = _parse_bool(self.request.query_params.get("is_published"))
        if published is not None:
            qs = qs.filter(is_published=published)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "assignment", obj, after=snapshot(obj))


class AdminAssignmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = Assignment.objects.all().select_related("course", "teacher")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("assignment", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "assignment", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("assignment", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "assignment", pk, before=before, details={"impact": impact})


class AdminAssessmentsView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = AssessmentSerializer
    search_fields = ("title", "instructions", "course__title", "teacher__full_name")
    ordering_fields = ("due_date", "title", "created_at", "id")
    default_ordering = "-due_date"
    entity_name = "assessment"
    export_columns = [("Title", "title"), ("Course", lambda r: r.course.title), ("Teacher", lambda r: r.teacher.full_name if r.teacher else ""), ("Due date", "due_date"), ("Max marks", "max_marks"), ("Attempt limit", "attempt_limit"), ("Published", "is_published")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Assessment.objects.all().select_related("course", "teacher")
        for field in ("course", "teacher"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        published = _parse_bool(self.request.query_params.get("is_published"))
        if published is not None:
            qs = qs.filter(is_published=published)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "assessment", obj, after=snapshot(obj))


class AdminAssessmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AssessmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = Assessment.objects.all().select_related("course", "teacher")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("assessment", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "assessment", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        impact = _impact_counts("assessment", instance)
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "assessment", pk, before=before, details={"impact": impact})


class AdminResultsView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = ResultSerializer
    search_fields = ("title", "learner__full_name", "course__title", "feedback")
    ordering_fields = ("created_at", "released_at", "score", "id")
    default_ordering = "-created_at"
    entity_name = "result"
    export_columns = [("Learner", lambda r: r.learner.full_name), ("Course", lambda r: r.course.title if r.course else ""), ("Title", "title"), ("Score", "score"), ("Released", "released"), ("Released at", "released_at")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = Result.objects.all().select_related("learner", "course")
        for field in ("learner", "course"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        released = _parse_bool(self.request.query_params.get("released"))
        if released is not None:
            qs = qs.filter(released=released)
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "result", obj, after=snapshot(obj))


class AdminResultDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ResultSerializer
    permission_classes = [IsAuthenticated]
    queryset = Result.objects.all().select_related("learner", "course")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("result", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "result", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "result", pk, before=before)


class AdminParentLinksView(AdminTableMixin, generics.ListCreateAPIView):
    serializer_class = ParentLinkSerializer
    search_fields = ("parent__full_name", "parent__email", "learner__full_name", "learner__email", "relationship")
    ordering_fields = ("created_at", "relationship", "id")
    default_ordering = "-created_at"
    entity_name = "parent_link"
    export_columns = [("Parent", lambda r: r.parent.full_name), ("Learner", lambda r: r.learner.full_name), ("Relationship", "relationship"), ("Active", "is_active"), ("Created at", "created_at")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = ParentLink.objects.all().select_related("parent", "learner", "created_by")
        active = _parse_bool(self.request.query_params.get("is_active"))
        if active is not None:
            qs = qs.filter(is_active=active)
        for field in ("parent", "learner"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save(created_by=self.request.user)
        log_action(self.request, self.request.user, "Created", "parent_link", obj, after=snapshot(obj))


class AdminParentLinkDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ParentLinkSerializer
    permission_classes = [IsAuthenticated]
    queryset = ParentLink.objects.all().select_related("parent", "learner")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("parent_link", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "parent_link", obj, before, snapshot(obj))

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        instance.delete()
        log_action(self.request, self.request.user, "Deleted", "parent_link", pk, before=before)

class AdminActivityCompletionView(AdminTableMixin, generics.ListCreateAPIView, AdminArchiveMixin):
    serializer_class = ActivityCompletionSerializer
    search_fields = ("learner__full_name", "learner__email", "activity__title", "activity__course__title")
    ordering_fields = ("completed_at", "id")
    default_ordering = "-completed_at"
    entity_name = "activity_completion"
    archive_entity = "activity_completion"
    export_columns = [("Learner", lambda r: r.learner.full_name), ("Activity", lambda r: r.activity.title), ("Course", lambda r: r.activity.course.title), ("Completed at", "completed_at"), ("Archived", "is_archived")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = ActivityCompletion.objects.all().select_related("learner", "activity", "activity__course", "archived_by")
        archived = _parse_bool(self.request.query_params.get("archived"))
        if archived is True:
            qs = qs.filter(is_archived=True)
        elif archived is False or archived is None and self.request.query_params.get("include_archived") != "1":
            qs = qs.filter(is_archived=False)
        for field in ("learner", "activity"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "activity_completion", obj, after=snapshot(obj))


class AdminActivityCompletionDetailView(AdminArchiveMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ActivityCompletionSerializer
    permission_classes = [IsAuthenticated]
    queryset = ActivityCompletion.objects.all().select_related("learner", "activity", "archived_by")
    entity_name = "activity_completion"
    archive_entity = "activity_completion"

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("activity_completion", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "activity_completion", obj, before, snapshot(obj))


class AdminActivityCompletionRestoreView(AdminRestoreView):
    model = ActivityCompletion
    entity_name = "activity_completion"
    serializer_class = ActivityCompletionSerializer


class AdminSubmissionView(AdminTableMixin, generics.ListCreateAPIView, AdminArchiveMixin):
    serializer_class = StudentAssignmentSerializer
    search_fields = ("learner__full_name", "learner__email", "assignment__title", "assignment__course__title", "status")
    ordering_fields = ("submitted_at", "reviewed_at", "status", "grade", "id")
    default_ordering = "-submitted_at"
    entity_name = "student_assignment"
    archive_entity = "student_assignment"
    export_columns = [("Learner", lambda r: r.learner.full_name), ("Assignment", lambda r: r.assignment.title), ("Status", "status"), ("Grade", "grade"), ("Submitted at", "submitted_at"), ("Reviewed at", "reviewed_at"), ("Archived", "is_archived")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = StudentAssignment.objects.all().select_related("learner", "assignment", "assignment__course", "archived_by")
        archived = _parse_bool(self.request.query_params.get("archived"))
        if archived is True:
            qs = qs.filter(is_archived=True)
        elif archived is False or archived is None and self.request.query_params.get("include_archived") != "1":
            qs = qs.filter(is_archived=False)
        for field in ("learner", "assignment", "status"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "student_assignment", obj, after=snapshot(obj))


class AdminSubmissionDetailView(AdminArchiveMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StudentAssignmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = StudentAssignment.objects.all().select_related("learner", "assignment", "archived_by")
    entity_name = "student_assignment"
    archive_entity = "student_assignment"

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("student_assignment", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "student_assignment", obj, before, snapshot(obj))


class AdminSubmissionRestoreView(AdminRestoreView):
    model = StudentAssignment
    entity_name = "student_assignment"
    serializer_class = StudentAssignmentSerializer


class AdminAssessmentAttemptView(AdminTableMixin, generics.ListCreateAPIView, AdminArchiveMixin):
    serializer_class = StudentAssessmentSerializer
    search_fields = ("learner__full_name", "learner__email", "assessment__title", "assessment__course__title", "status")
    ordering_fields = ("submitted_at", "marked_at", "score", "status", "id")
    default_ordering = "-submitted_at"
    entity_name = "student_assessment"
    archive_entity = "student_assessment"
    export_columns = [("Learner", lambda r: r.learner.full_name), ("Assessment", lambda r: r.assessment.title), ("Status", "status"), ("Score", "score"), ("Attempt", "attempt_number"), ("Submitted at", "submitted_at"), ("Marked at", "marked_at"), ("Archived", "is_archived")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = StudentAssessment.objects.all().select_related("learner", "assessment", "assessment__course", "archived_by")
        archived = _parse_bool(self.request.query_params.get("archived"))
        if archived is True:
            qs = qs.filter(is_archived=True)
        elif archived is False or archived is None and self.request.query_params.get("include_archived") != "1":
            qs = qs.filter(is_archived=False)
        for field in ("learner", "assessment", "status"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Created", "student_assessment", obj, after=snapshot(obj))


class AdminAssessmentAttemptDetailView(AdminArchiveMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StudentAssessmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = StudentAssessment.objects.all().select_related("learner", "assessment", "archived_by")
    entity_name = "student_assessment"
    archive_entity = "student_assessment"

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        obj = self.get_object()
        data = self.get_serializer(obj).data
        data["impact"] = _impact_counts("student_assessment", obj)
        return Response(data)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_action(self.request, self.request.user, "Updated", "student_assessment", obj, before, snapshot(obj))


class AdminAssessmentAttemptRestoreView(AdminRestoreView):
    model = StudentAssessment
    entity_name = "student_assessment"
    serializer_class = StudentAssessmentSerializer


class AdminBulkActionView(APIView):
    """Generic bulk archive/restore/delete for supported admin entities."""

    permission_classes = [IsAuthenticated]

    MODEL_MAP = {
        "institution": (Institution, "institution", False),
        "user": (User, "user", False),
        "subject": (Subject, "subject", False),
        "resource": (Resource, "resource", False),
        "course": (Course, "course", False),
        "enrolment": (Enrollment, "enrolment", False),
        "activity": (Activity, "activity", False),
        "assignment": (Assignment, "assignment", False),
        "assessment": (Assessment, "assessment", False),
        "result": (Result, "result", False),
        "parent_link": (ParentLink, "parent_link", False),
        "activity_completion": (ActivityCompletion, "activity_completion", True),
        "student_assignment": (StudentAssignment, "student_assignment", True),
        "student_assessment": (StudentAssessment, "student_assessment", True),
    }

    def post(self, request, entity):
        require_roles(request.user, User.Role.ADMIN)
        config = self.MODEL_MAP.get(entity)
        if not config:
            raise ValidationError({"entity": ["Unsupported table."]})
        model, entity_name, archivable = config
        action = request.data.get("action")
        ids = request.data.get("ids") or []
        if action not in ("archive", "restore", "delete"):
            raise ValidationError({"action": ["Choose archive, restore or delete."]})
        if not isinstance(ids, list) or not ids:
            raise ValidationError({"ids": ["Select at least one record."]})
        objects = list(model.objects.filter(pk__in=ids))
        if len(objects) != len(set(int(i) for i in ids)):
            raise ValidationError({"ids": ["One or more selected records could not be found."]})
        if action in ("archive", "restore") and not archivable:
            raise ValidationError({"action": ["Archive/restore is not available for this table. Use delete with care."]})
        if action == "delete" and archivable:
            raise ValidationError({"action": ["This table uses archive/restore instead of permanent delete."]})

        count = 0
        for obj in objects:
            if entity_name == "user" and obj.pk == request.user.pk:
                raise ValidationError({"ids": ["You cannot delete your own account while signed in."]})
            before = snapshot(obj)
            if action == "archive":
                if not obj.is_archived:
                    obj.is_archived = True
                    obj.archived_at = timezone.now()
                    obj.archived_by = request.user
                    obj.save(update_fields=["is_archived", "archived_at", "archived_by"])
                    log_action(request, request.user, "Archived", entity_name, obj, before, snapshot(obj))
                    count += 1
            elif action == "restore":
                if obj.is_archived:
                    obj.is_archived = False
                    obj.archived_at = None
                    obj.archived_by = None
                    obj.save(update_fields=["is_archived", "archived_at", "archived_by"])
                    log_action(request, request.user, "Restored", entity_name, obj, before, snapshot(obj))
                    count += 1
            else:
                pk = obj.pk
                impact = _impact_counts(entity_name, obj)
                obj.delete()
                log_action(request, request.user, "Deleted", entity_name, pk, before=before, details={"impact": impact})
                count += 1
        return Response({"detail": f"{count} record(s) updated.", "count": count, "action": action})


class AdminActivityLogsView(AdminTableMixin, generics.ListAPIView):
    serializer_class = AuditLogSerializer
    search_fields = ("action", "entity_type", "entity_id", "actor__full_name", "actor__email", "ip_address")
    ordering_fields = ("created_at", "action", "entity_type", "id")
    default_ordering = "-created_at"
    entity_name = "audit_log"
    export_columns = [("Date/Time", "created_at"), ("Actor", lambda r: r.actor.full_name if r.actor else ""), ("Actor email", lambda r: r.actor.email if r.actor else ""), ("Action", "action"), ("Entity", "entity_type"), ("Entity ID", "entity_id"), ("IP address", "ip_address")]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        qs = AuditLog.objects.all().select_related("actor")
        actor = self.request.query_params.get("actor")
        if actor:
            qs = qs.filter(actor_id=actor)
        action = (self.request.query_params.get("action") or "").strip()
        if action:
            qs = qs.filter(action__icontains=action)
        entity_type = (self.request.query_params.get("entity_type") or "").strip()
        if entity_type:
            qs = qs.filter(entity_type=entity_type)
        start = parse_date(self.request.query_params.get("start") or "")
        end = parse_date(self.request.query_params.get("end") or "")
        if start:
            qs = qs.filter(created_at__date__gte=start)
        if end:
            qs = qs.filter(created_at__date__lte=end)
        return qs


class AdminActivityLogDetailView(generics.RetrieveAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    queryset = AuditLog.objects.all().select_related("actor")

    def retrieve(self, request, *args, **kwargs):
        require_roles(request.user, User.Role.ADMIN)
        return super().retrieve(request, *args, **kwargs)

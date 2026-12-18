"""Global search, recent items and saved table filters."""

from django.db.models import Q
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from learning.models import (
    Assessment,
    Assignment,
    Course,
    Enrollment,
    ParentLink,
    RecentItem,
    Resource,
    SavedFilter,
)
from users.models import Institution, User

from .serializers import RecentItemSerializer, SavedFilterSerializer

PERMISSION_MESSAGE = (
    "You do not have permission to make this change. Contact the KLB Learn administrator "
    "if you believe you need access."
)


def require_roles(user, *roles):
    if user.is_superuser:
        return
    if user.role not in roles:
        raise PermissionDenied(PERMISSION_MESSAGE)


def _save_recent(user, item_type, item_id, title, subtitle, link):
    if not user or not getattr(user, "is_authenticated", False):
        return
    RecentItem.objects.update_or_create(
        user=user,
        item_type=item_type,
        item_id=str(item_id),
        defaults={"title": title[:255], "subtitle": (subtitle or "")[:255], "link": link[:255]},
    )
    stale_ids = list(
        RecentItem.objects.filter(user=user).order_by("-updated_at").values_list("id", flat=True)[20:]
    )
    if stale_ids:
        RecentItem.objects.filter(id__in=stale_ids).delete()


class GlobalSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        limit = min(int(request.query_params.get("limit") or 6), 10)
        if len(q) < 2:
            recent = RecentItem.objects.filter(user=request.user)[:8]
            return Response({"query": q, "results": [], "recent": RecentItemSerializer(recent, many=True).data})

        results = []
        user = request.user
        role = user.role

        def add(item_type, item_id, title, subtitle, link, section=""):
            results.append(
                {
                    "type": item_type,
                    "id": str(item_id),
                    "title": title,
                    "subtitle": subtitle or "",
                    "link": link,
                    "section": section,
                }
            )

        # Admin / school admin: users and institutions
        if role in (User.Role.ADMIN,) or user.is_superuser:
            for row in User.objects.filter(Q(full_name__icontains=q) | Q(email__icontains=q)).select_related("institution")[:limit]:
                add("user", row.pk, row.full_name, f"{row.email}  |  {row.get_role_display()}", f"/portal/admin/users?focus={row.pk}", "Users")
            for row in Institution.objects.filter(Q(name__icontains=q) | Q(code__icontains=q))[:limit]:
                add("institution", row.pk, row.name, row.code, f"/portal/admin/institutions?focus={row.pk}", "Institutions")
        elif role == User.Role.SCHOOL_ADMIN and user.institution_id:
            for row in User.objects.filter(institution=user.institution).filter(Q(full_name__icontains=q) | Q(email__icontains=q))[:limit]:
                section = "Learners" if row.role == User.Role.LEARNER else "Teachers"
                link = f"/portal/school/{'learners' if row.role == User.Role.LEARNER else 'teachers'}?search={q}"
                add("user", row.pk, row.full_name, f"{row.email}  |  {row.get_role_display()}", link, section)

        # Subjects
        from learning.models import Subject

        subjects = Subject.objects.filter(Q(name__icontains=q) | Q(code__icontains=q))
        from .views import learner_courses, teacher_courses

        if role in (User.Role.ADMIN, User.Role.SCHOOL_ADMIN, User.Role.TEACHER) or user.is_superuser:
            subjects = subjects.filter(is_active=True)
            subject_link = lambda s: f"/portal/admin/curriculum?search={q}" if role == User.Role.ADMIN or user.is_superuser else f"/portal/school/subjects?search={q}"
        elif role == User.Role.LEARNER:
            subjects = subjects.filter(courses__in=enrolled_courses(user), is_active=True).distinct()
            subject_link = lambda s: f"/portal/learner/subjects?search={q}"
        else:
            subjects = subjects.none()
            subject_link = lambda s: "#"
        for row in subjects[:limit]:
            add("subject", row.pk, row.name, f"{row.get_level_display()}  |  {row.code}", subject_link(row), "Subjects")

        # Courses
        courses = Course.objects.select_related("subject", "institution")
        if role == User.Role.LEARNER:
            courses = courses.filter(enrollments__learner=user, enrollments__status=Enrollment.Status.ACTIVE, is_published=True)
            course_link = lambda c: f"/portal/learner/courses/{c.pk}"
        elif role == User.Role.TEACHER:
            courses = courses.filter(
                Q(assignments__teacher=user)
                | Q(assessments__teacher=user)
                | Q(teaching_assignments__teacher=user, teaching_assignments__is_active=True)
            )
            course_link = lambda c: f"/portal/teacher/classes?search={q}"
        elif role == User.Role.SCHOOL_ADMIN:
            courses = courses.filter(institution=user.institution)
            course_link = lambda c: f"/portal/school/classes?search={q}"
        elif role == User.Role.ADMIN or user.is_superuser:
            course_link = lambda c: f"/portal/admin/courses?focus={c.pk}"
        else:
            courses = courses.none()
            course_link = lambda c: "#"
        for row in courses.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(subject__name__icontains=q)).distinct()[:limit]:
            add("course", row.pk, row.title, row.subject.name, course_link(row), "Courses")

        # Resources
        resources = Resource.objects.select_related("subject")
        if role == User.Role.LEARNER:
            resources = resources.filter(is_published=True)
            resource_link = lambda r: f"/learning-resources/{r.pk}"
        elif role == User.Role.TEACHER:
            resources = resources.filter(is_published=True)
            resource_link = lambda r: f"/portal/teacher/resources?search={q}"
        elif role == User.Role.SCHOOL_ADMIN:
            # school admins can view published resources in this build
            resources = resources.filter(is_published=True)
            resource_link = lambda r: f"/portal/school/library?search={q}"
        elif role == User.Role.ADMIN or user.is_superuser:
            resource_link = lambda r: f"/portal/admin/library?focus={r.pk}"
        else:
            resources = resources.none()
            resource_link = lambda r: "#"
        for row in resources.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(topic__icontains=q)).distinct()[:limit]:
            add("resource", row.pk, row.title, row.subject.name if row.subject else row.get_resource_type_display(), resource_link(row), "Resources")

        # Assignments
        assignments = Assignment.objects.select_related("course")
        if role == User.Role.LEARNER:
            assignments = assignments.filter(course__enrollments__learner=user, course__enrollments__status=Enrollment.Status.ACTIVE, is_published=True)
            a_link = lambda a: f"/portal/learner/assignments#assignment-{a.pk}"
        elif role == User.Role.TEACHER:
            assignments = assignments.filter(teacher=user)
            a_link = lambda a: f"/portal/teacher/assignments?search={q}"
        elif role == User.Role.ADMIN or user.is_superuser:
            a_link = lambda a: f"/portal/admin/assignments?focus={a.pk}"
        else:
            assignments = assignments.none()
            a_link = lambda a: "#"
        for row in assignments.filter(Q(title__icontains=q) | Q(course__title__icontains=q)).distinct()[:limit]:
            add("assignment", row.pk, row.title, row.course.title, a_link(row), "Assignments")

        # Assessments
        assessments = Assessment.objects.select_related("course")
        if role == User.Role.LEARNER:
            assessments = assessments.filter(course__enrollments__learner=user, course__enrollments__status=Enrollment.Status.ACTIVE, is_published=True)
            as_link = lambda a: f"/portal/learner/assessments#assessment-{a.pk}"
        elif role == User.Role.TEACHER:
            assessments = assessments.filter(teacher=user)
            as_link = lambda a: f"/portal/teacher/assessments?search={q}"
        elif role == User.Role.ADMIN or user.is_superuser:
            as_link = lambda a: f"/portal/admin/assessments?focus={a.pk}"
        else:
            assessments = assessments.none()
            as_link = lambda a: "#"
        for row in assessments.filter(Q(title__icontains=q) | Q(course__title__icontains=q)).distinct()[:limit]:
            add("assessment", row.pk, row.title, row.course.title, as_link(row), "Assessments")

        # Parent: linked learner names only
        if role == User.Role.PARENT:
            for link in ParentLink.objects.filter(parent=user, is_active=True, learner__full_name__icontains=q).select_related("learner")[:limit]:
                add("learner", link.learner_id, link.learner.full_name, "Linked learner", f"/portal/parent?learner={link.learner_id}", "Learners")

        # de-dupe by type+id while preserving order
        seen = set()
        unique = []
        for item in results:
            key = (item["type"], item["id"])
            if key in seen:
                continue
            seen.add(key)
            unique.append(item)
        # cap total
        unique = unique[: max(10, limit * 3)]

        recent = RecentItem.objects.filter(user=user)[:8]
        return Response({"query": q, "results": unique, "recent": RecentItemSerializer(recent, many=True).data})


class RecentItemRecordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        item_type = str(request.data.get("type") or "").strip()[:30]
        item_id = str(request.data.get("id") or "").strip()[:64]
        title = str(request.data.get("title") or "").strip()
        subtitle = str(request.data.get("subtitle") or "").strip()
        link = str(request.data.get("link") or "").strip()
        if not item_type or not item_id or not title or not link:
            raise ValidationError({"detail": "Recent item requires type, id, title and link."})
        _save_recent(request.user, item_type, item_id, title, subtitle, link)
        return Response({"detail": "Saved."})


class RecentItemClearView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        RecentItem.objects.filter(user=request.user).delete()
        return Response({"detail": "Recent items cleared."})


class SavedFilterListCreateView(generics.ListCreateAPIView):
    serializer_class = SavedFilterSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        qs = SavedFilter.objects.filter(user=self.request.user)
        entity = (self.request.query_params.get("entity") or "").strip()
        if entity:
            qs = qs.filter(entity=entity)
        return qs

    def perform_create(self, serializer):
        entity = serializer.validated_data.get("entity")
        name = serializer.validated_data.get("name")
        existing = SavedFilter.objects.filter(user=self.request.user, entity=entity, name__iexact=name).first()
        if existing:
            existing.query = serializer.validated_data.get("query", existing.query)
            existing.save(update_fields=["query"])
            self._existing = existing
            return
        serializer.save(user=self.request.user)

    def create(self, request, *args, **kwargs):
        self._existing = None
        response = super().create(request, *args, **kwargs)
        if self._existing is not None:
            data = SavedFilterSerializer(self._existing).data
            return Response(data, status=200)
        return response


class SavedFilterDetailView(generics.DestroyAPIView):
    serializer_class = SavedFilterSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return SavedFilter.objects.filter(user=self.request.user)

from datetime import date, timedelta

from django.contrib.auth import authenticate
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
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

from .serializers import (
    ActivityCompletionSerializer,
    ActivitySerializer,
    AssessmentSerializer,
    AssignmentSerializer,
    AuditLogSerializer,
    CourseSerializer,
    EnrollmentSerializer,
    InstitutionSerializer,
    ParentLinkSerializer,
    ProfileUpdateSerializer,
    ResourceSerializer,
    ResultSerializer,
    StudentAssessmentSerializer,
    StudentAssignmentSerializer,
    StudentAssignmentSubmitSerializer,
    SubjectSerializer,
    UserSerializer,
    UserUpdateSerializer,
    AdminUserWriteSerializer,
)


PERMISSION_MESSAGE = (
    "You do not have permission to make this change. Contact the KLB Learn administrator "
    "if you believe you need access."
)


def require_roles(user, *roles):
    if user.is_superuser:
        return
    if user.role not in roles:
        raise PermissionDenied(PERMISSION_MESSAGE)


def learner_courses(user):
    return Course.objects.filter(
        enrollments__learner=user,
        enrollments__status=Enrollment.Status.ACTIVE,
        is_published=True,
    ).distinct()


def teacher_courses(user):
    return Course.objects.filter(
        Q(assignments__teacher=user) | Q(assessments__teacher=user)
    ).distinct()


def filtered_resources(queryset, request):
    params = request.query_params
    search = params.get("search", "").strip()
    level = params.get("level")
    subject_id = params.get("subject")
    resource_type = params.get("resource_type")
    language = params.get("language")
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(topic__icontains=search)
        )
    if level:
        queryset = queryset.filter(level=level)
    if subject_id:
        queryset = queryset.filter(subject_id=subject_id)
    if resource_type:
        queryset = queryset.filter(resource_type=resource_type)
    if language:
        queryset = queryset.filter(language__icontains=language)
    return queryset


def linked_learner_ids(user):
    return ParentLink.objects.filter(parent=user, is_active=True).values_list("learner_id", flat=True)


# ---------------------------------------------------------------------------
# Authentication and account
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    return Response(
        {
            "service": "KLB LMS API",
            "endpoints": {
                "health": "/health/",
                "signin": "/api/auth/signin/",
                "signout": "/api/auth/signout/",
                "session": "/api/auth/session/",
                "recovery": "/api/auth/password-recovery/",
                "profile": "/api/profile/",
                "learner": "/api/learner/dashboard/",
                "teacher": "/api/teacher/dashboard/",
                "parent": "/api/parent/dashboard/",
                "school": "/api/school/dashboard/",
                "admin": "/api/admin/dashboard/",
            },
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def signin(request):
    email = str(request.data.get("email", "")).strip()
    password = request.data.get("password", "")

    if not email or not password:
        return Response(
            {"detail": "The username or password is incorrect. Check your details and try again."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    user = User.objects.filter(email__iexact=email).first()
    if user is None or not user.check_password(password):
        return Response(
            {"detail": "The username or password is incorrect. Check your details and try again."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.is_active:
        return Response(
            {
                "detail": "This account is not active. Contact your school or institution administrator for assistance."
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def signout(request):
    Token.objects.filter(user=request.user).delete()
    return Response({"detail": "You have signed out of KLB Learn."})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def session(request):
    return Response({"authenticated": True, "user": UserSerializer(request.user).data})


@api_view(["POST"])
@permission_classes([AllowAny])
def password_recovery(request):
    # No email delivery is configured in this build. The response stays
    # non-committal so account existence is never revealed.
    return Response(
        {"detail": "If the account details match an eligible account, recovery instructions will be sent."}
    )


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def put(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Your changes have been saved.", "user": UserSerializer(request.user).data})


# ---------------------------------------------------------------------------
# Learner portal
# ---------------------------------------------------------------------------


class LearnerDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        require_roles(user, User.Role.LEARNER)
        courses = learner_courses(user)
        today = timezone.localdate()

        assignments = Assignment.objects.filter(
            course__in=courses, is_published=True, due_date__gte=today
        ).select_related("course")[:5]
        assessments = Assessment.objects.filter(
            course__in=courses, is_published=True, due_date__gte=today
        ).select_related("course")[:5]
        recent = ActivityCompletion.objects.filter(learner=user).select_related("activity")[:5]

        return Response(
            {
                "my_courses": courses.count(),
                "tasks_due": assignments.count(),
                "assessments": assessments.count(),
                "completed_activities": ActivityCompletion.objects.filter(learner=user).count(),
                "upcoming_work": [
                    {
                        "kind": "Assignment",
                        "title": item.title,
                        "course": item.course.title,
                        "due_date": item.due_date.isoformat(),
                    }
                    for item in assignments
                ]
                + [
                    {
                        "kind": "Assessment",
                        "title": item.title,
                        "course": item.course.title,
                        "due_date": item.due_date.isoformat(),
                    }
                    for item in assessments
                ],
                "recent_activity": ActivityCompletionSerializer(recent, many=True).data,
            }
        )


class LearnerSubjectsView(generics.ListAPIView):
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.LEARNER)
        return Subject.objects.filter(courses__in=learner_courses(self.request.user)).distinct()


class LearnerCoursesView(generics.ListAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.LEARNER)
        return learner_courses(self.request.user)


class LearnerCourseDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        course = get_object_or_404(learner_courses(request.user), pk=pk)
        enrollment = get_object_or_404(Enrollment, learner=request.user, course=course)
        return Response(
            {
                "course": CourseSerializer(course).data,
                "progress": enrollment.progress_percentage,
                "learning_materials": ResourceSerializer(
                    Resource.objects.filter(subject=course.subject, is_published=True), many=True
                ).data,
                "activities": ActivitySerializer(
                    Activity.objects.filter(course=course, is_published=True), many=True
                ).data,
                "assignments": AssignmentSerializer(
                    Assignment.objects.filter(course=course, is_published=True), many=True
                ).data,
                "assessments": AssessmentSerializer(
                    Assessment.objects.filter(course=course, is_published=True), many=True
                ).data,
            }
        )


class LearnerResourcesView(generics.ListAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.LEARNER)
        return filtered_resources(Resource.objects.filter(is_published=True), self.request)


class PublicResourcesView(generics.ListAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return filtered_resources(Resource.objects.filter(is_published=True), self.request)


class LearnerAssignmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.LEARNER)
        assignments = Assignment.objects.filter(
            course__in=learner_courses(request.user), is_published=True
        ).select_related("course")
        rows = []
        for assignment in assignments:
            submission, _ = StudentAssignment.objects.get_or_create(
                learner=request.user, assignment=assignment
            )
            rows.append(
                StudentAssignmentSerializer(submission, context={"request": request}).data
            )
        return Response(rows)


class LearnerAssignmentDetailView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assignment = get_object_or_404(
            Assignment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        submission, _ = StudentAssignment.objects.get_or_create(
            learner=request.user, assignment=assignment
        )
        return Response(
            StudentAssignmentSerializer(submission, context={"request": request}).data
        )

    def post(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assignment = get_object_or_404(
            Assignment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        submission, _ = StudentAssignment.objects.get_or_create(
            learner=request.user, assignment=assignment
        )
        if submission.status in (
            StudentAssignment.Status.SUBMITTED,
            StudentAssignment.Status.RETURNED,
            StudentAssignment.Status.GRADED,
        ):
            return Response(
                {"detail": "A submission has already been recorded for this activity."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = StudentAssignmentSubmitSerializer(
            submission, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        is_draft = request.data.get("action") == "draft"
        submission = serializer.save(
            status=(
                StudentAssignment.Status.IN_PROGRESS
                if is_draft
                else StudentAssignment.Status.SUBMITTED
            ),
            submitted_at=None if is_draft else timezone.now(),
        )
        return Response(
            {
                "detail": "Your draft has been saved."
                if is_draft
                else "Your assignment has been submitted.",
                "submission": StudentAssignmentSerializer(
                    submission, context={"request": request}
                ).data,
            }
        )


class LearnerAssessmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.LEARNER)
        assessments = Assessment.objects.filter(
            course__in=learner_courses(request.user), is_published=True
        ).select_related("course")
        rows = []
        for assessment in assessments:
            attempt, _ = StudentAssessment.objects.get_or_create(
                learner=request.user, assessment=assessment
            )
            rows.append(StudentAssessmentSerializer(attempt).data)
        return Response(rows)


class LearnerAssessmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assessment = get_object_or_404(
            Assessment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        attempt, _ = StudentAssessment.objects.get_or_create(
            learner=request.user, assessment=assessment
        )
        return Response(StudentAssessmentSerializer(attempt).data)

    def post(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assessment = get_object_or_404(
            Assessment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        attempt, _ = StudentAssessment.objects.get_or_create(
            learner=request.user, assessment=assessment
        )
        if attempt.status in (StudentAssessment.Status.SUBMITTED, StudentAssessment.Status.MARKED):
            return Response(
                {"detail": "A submission has already been recorded for this activity."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if attempt.attempt_number >= assessment.attempt_limit:
            return Response(
                {"detail": "No further attempts are available for this assessment."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        attempt.response_text = request.data.get("response_text", "")
        attempt.status = StudentAssessment.Status.SUBMITTED
        attempt.submitted_at = timezone.now()
        attempt.save()
        return Response(
            {
                "detail": "Your response has been received. The result will appear when it has been released.",
                "attempt": StudentAssessmentSerializer(attempt).data,
            }
        )


class LearnerResultsView(generics.ListAPIView):
    serializer_class = ResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.LEARNER)
        return Result.objects.filter(learner=self.request.user, released=True)


class LearnerProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.LEARNER)
        courses = learner_courses(request.user)
        total_activities = Activity.objects.filter(course__in=courses, is_published=True).count()
        completed = ActivityCompletion.objects.filter(learner=request.user).count()
        remaining = max(total_activities - completed, 0)
        return Response(
            {
                "activities_completed": completed,
                "activities_remaining": remaining,
                "assessments_submitted": StudentAssessment.objects.filter(
                    learner=request.user, status__in=["submitted", "marked"]
                ).count(),
                "feedback_available": StudentAssignment.objects.filter(
                    learner=request.user, feedback__gt=""
                ).count()
                + StudentAssessment.objects.filter(learner=request.user, feedback__gt="").count(),
                "recent_activity": ActivityCompletionSerializer(
                    ActivityCompletion.objects.filter(learner=request.user).select_related(
                        "activity"
                    )[:10],
                    many=True,
                ).data,
            }
        )


class ActivityCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        activity = get_object_or_404(
            Activity, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        completion, created = ActivityCompletion.objects.get_or_create(
            learner=request.user, activity=activity
        )
        total = Activity.objects.filter(course=activity.course, is_published=True).count()
        done = ActivityCompletion.objects.filter(
            learner=request.user, activity__course=activity.course
        ).count()
        enrollment = Enrollment.objects.filter(learner=request.user, course=activity.course).first()
        if enrollment:
            enrollment.progress_percentage = round(done / total * 100) if total else 0
            enrollment.save(update_fields=["progress_percentage"])
        return Response(
            {
                "detail": "Your changes have been saved.",
                "completion": ActivityCompletionSerializer(completion).data,
                "created": created,
            }
        )


# ---------------------------------------------------------------------------
# Teacher portal
# ---------------------------------------------------------------------------


class TeacherDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.TEACHER)
        courses = teacher_courses(request.user)
        pending = StudentAssignment.objects.filter(
            assignment__teacher=request.user, status=StudentAssignment.Status.SUBMITTED
        ).select_related("assignment", "learner")
        return Response(
            {
                "my_classes": courses.count(),
                "learners": Enrollment.objects.filter(course__in=courses).values("learner").distinct().count(),
                "assignments_to_review": pending.count(),
                "upcoming_assessments": Assessment.objects.filter(
                    teacher=request.user, due_date__gte=timezone.localdate()
                ).count(),
                "work_to_review": StudentAssignmentSerializer(
                    pending[:5], context={"request": request}, many=True
                ).data,
            }
        )


class TeacherClassesView(generics.ListAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return teacher_courses(self.request.user)


class TeacherSubjectsView(generics.ListAPIView):
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return Subject.objects.filter(courses__in=teacher_courses(self.request.user)).distinct()


class TeacherLessonsView(generics.ListCreateAPIView):
    serializer_class = ActivitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return Activity.objects.filter(course__in=teacher_courses(self.request.user))

    def perform_create(self, serializer):
        serializer.save()


class TeacherResourcesView(generics.ListAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return filtered_resources(Resource.objects.filter(is_published=True), self.request)


class TeacherAssignmentsView(generics.ListCreateAPIView):
    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return Assignment.objects.filter(teacher=self.request.user).select_related("course")

    def perform_create(self, serializer):
        course = serializer.validated_data["course"]
        if course not in teacher_courses(self.request.user):
            raise PermissionDenied(PERMISSION_MESSAGE)
        serializer.save(teacher=self.request.user)


class TeacherAssessmentsView(generics.ListCreateAPIView):
    serializer_class = AssessmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return Assessment.objects.filter(teacher=self.request.user).select_related("course")

    def perform_create(self, serializer):
        course = serializer.validated_data["course"]
        if course not in teacher_courses(self.request.user):
            raise PermissionDenied(PERMISSION_MESSAGE)
        serializer.save(teacher=self.request.user)


class TeacherMarkingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.TEACHER)
        submissions = StudentAssignment.objects.filter(
            assignment__teacher=request.user,
            status=StudentAssignment.Status.SUBMITTED,
        ).select_related("assignment", "learner")
        return Response(
            StudentAssignmentSerializer(submissions, context={"request": request}, many=True).data
        )

    def post(self, request, pk):
        require_roles(request.user, User.Role.TEACHER)
        submission = get_object_or_404(
            StudentAssignment, pk=pk, assignment__teacher=request.user
        )
        grade = request.data.get("grade")
        if grade not in (None, ""):
            try:
                submission.grade = float(grade)
            except (TypeError, ValueError):
                return Response({"detail": "Enter a valid number."}, status=status.HTTP_400_BAD_REQUEST)
        submission.feedback = request.data.get("feedback", "")
        submission.status = (
            StudentAssignment.Status.RETURNED
            if request.data.get("return_to_learner")
            else StudentAssignment.Status.GRADED
        )
        submission.reviewed_at = timezone.now()
        submission.save()
        return Response(
            {
                "detail": "Your changes have been saved.",
                "submission": StudentAssignmentSerializer(
                    submission, context={"request": request}
                ).data,
            }
        )


class TeacherProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.TEACHER)
        rows = Enrollment.objects.filter(course__in=teacher_courses(request.user)).select_related(
            "learner", "course"
        )[:100]
        return Response(
            [
                {
                    "learner": row.learner.full_name,
                    "class": row.course.title,
                    "activity": "Course progress",
                    "status": row.get_status_display(),
                    "result": f"{row.progress_percentage}%",
                    "last_updated": row.enrolled_at.isoformat(),
                }
                for row in rows
            ]
        )


class TeacherReportsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.TEACHER)
        return Response(
            {
                "reports": [],
                "detail": "No reports are available for the selected period.",
                "privacy_note": "Use learner information only for authorised educational purposes. Do not share individual records with people who are not authorised to receive them.",
            }
        )


# ---------------------------------------------------------------------------
# Parent and guardian portal
# ---------------------------------------------------------------------------


class ParentDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.PARENT)
        links = ParentLink.objects.filter(parent=request.user, is_active=True).select_related("learner")
        learners = [
            {
                "id": link.learner_id,
                "name": link.learner.full_name,
                "relationship": link.get_relationship_display(),
            }
            for link in links
        ]
        return Response(
            {
                "learners": learners,
                "access_control_message": "You can view only the learner information authorised for your account. If you believe that a record is linked incorrectly, contact the school or institution immediately.",
            }
        )


class ParentLearnerDataView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, learner_id, section):
        require_roles(request.user, User.Role.PARENT)
        if not ParentLink.objects.filter(
            parent=request.user, learner_id=learner_id, is_active=True
        ).exists():
            raise PermissionDenied("You can view only the learner information authorised for your account.")
        learner = get_object_or_404(User, pk=learner_id, role=User.Role.LEARNER)

        if section == "progress":
            courses = learner_courses(learner)
            total = Activity.objects.filter(course__in=courses, is_published=True).count()
            done = ActivityCompletion.objects.filter(learner=learner).count()
            return Response(
                {
                    "courses": courses.count(),
                    "activities_completed": done,
                    "activities_remaining": max(total - done, 0),
                }
            )
        if section == "assignments":
            submissions = StudentAssignment.objects.filter(learner=learner).select_related("assignment")[
                :20
            ]
            return Response(
                StudentAssignmentSerializer(submissions, context={"request": request}, many=True).data
            )
        if section == "results":
            results = Result.objects.filter(learner=learner, released=True)
            return Response(ResultSerializer(results, many=True).data)
        if section == "feedback":
            rows = StudentAssignment.objects.filter(learner=learner, feedback__gt="").select_related(
                "assignment"
            )[:20]
            return Response(
                [
                    {"title": row.assignment.title, "feedback": row.feedback}
                    for row in rows
                ]
            )
        raise PermissionDenied("Unknown section.")


# ---------------------------------------------------------------------------
# School administration portal
# ---------------------------------------------------------------------------


class SchoolDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.SCHOOL_ADMIN)
        institution = request.user.institution
        if not institution:
            return Response(
                {
                    "detail": "Contact the KLB Learn administrator if you believe this is incorrect."
                }
            )
        users = User.objects.filter(institution=institution)
        return Response(
            {
                "learners": users.filter(role=User.Role.LEARNER).count(),
                "teachers": users.filter(role=User.Role.TEACHER).count(),
                "classes": Course.objects.filter(institution=institution).count(),
                "subjects": Subject.objects.filter(courses__institution=institution).distinct().count(),
            }
        )


class SchoolUsersView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        role = self.request.query_params.get("role")
        users = User.objects.filter(institution=self.request.user.institution)
        if role:
            users = users.filter(role=role)
        return users


class SchoolClassesView(generics.ListAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        return Course.objects.filter(institution=self.request.user.institution)


class SubjectListView(generics.ListAPIView):
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Subject.objects.all()
        if user.institution_id:
            return Subject.objects.filter(courses__institution=user.institution).distinct()
        require_roles(user, User.Role.TEACHER, User.Role.SCHOOL_ADMIN)
        return Subject.objects.none()


class SchoolEnrollmentsView(generics.ListAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        return Enrollment.objects.filter(course__institution=self.request.user.institution).select_related(
            "learner", "course"
        )


# ---------------------------------------------------------------------------
# KLB administration portal
# ---------------------------------------------------------------------------


def _admin_log(request, action, details=None):
    AuditLog.objects.create(actor=request.user, action=action, details=details or {})


class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.ADMIN)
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
        for offset in range(6, -1, -1):
            day = today - timedelta(days=offset)
            activity_trend.append(
                {
                    "date": day.isoformat(),
                    "label": day.strftime("%a %d"),
                    "count": AuditLog.objects.filter(created_at__date=day).count(),
                }
            )
        return Response(
            {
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
                "users_by_role": users_by_role,
                "activity_trend": activity_trend,
            }
        )


class AdminInstitutionsView(generics.ListCreateAPIView):
    serializer_class = InstitutionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Institution.objects.all().order_by("name")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created institution", {"id": obj.id, "name": obj.name})


class AdminInstitutionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = InstitutionSerializer
    permission_classes = [IsAuthenticated]
    queryset = Institution.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated institution", {"id": obj.id, "name": obj.name})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted institution", {"id": instance.id, "name": instance.name})
        instance.delete()


class AdminUsersView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return User.objects.all().select_related("institution").order_by("full_name")

    def get_serializer_class(self):
        return AdminUserWriteSerializer if self.request.method == "POST" else UserSerializer

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        user = serializer.save()
        _admin_log(self.request, "Created user", {"id": user.id, "email": user.email, "role": user.role})


class AdminUserDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    queryset = User.objects.all()

    def get_serializer_class(self):
        return AdminUserWriteSerializer if self.request.method in ("PUT", "PATCH") else UserSerializer

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        user = serializer.save()
        _admin_log(self.request, "Updated user", {"id": user.id, "email": user.email, "role": user.role})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        if instance == self.request.user:
            raise PermissionDenied("You cannot delete your own account while signed in.")
        _admin_log(self.request, "Deleted user", {"id": instance.id, "email": instance.email})
        instance.delete()


class AdminCurriculumView(generics.ListCreateAPIView):
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Subject.objects.all().order_by("name")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created subject", {"id": obj.id, "name": obj.name})


class AdminCurriculumDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]
    queryset = Subject.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated subject", {"id": obj.id, "name": obj.name})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted subject", {"id": instance.id, "name": instance.name})
        instance.delete()


class AdminDigitalLibraryView(generics.ListCreateAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Resource.objects.all().select_related("subject").order_by("title")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Added digital library resource", {"id": obj.id, "title": obj.title})


class AdminDigitalLibraryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [IsAuthenticated]
    queryset = Resource.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated digital library resource", {"id": obj.id, "title": obj.title})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted digital library resource", {"id": instance.id, "title": instance.title})
        instance.delete()


class AdminCoursesView(generics.ListCreateAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Course.objects.all().select_related("subject", "institution").order_by("title")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created course", {"id": obj.id, "title": obj.title})


class AdminCourseDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]
    queryset = Course.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated course", {"id": obj.id, "title": obj.title})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted course", {"id": instance.id, "title": instance.title})
        instance.delete()


class AdminEnrollmentsView(generics.ListCreateAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Enrollment.objects.all().select_related("learner", "course").order_by("-enrolled_at")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created enrolment", {"id": obj.id, "learner": obj.learner_id, "course": obj.course_id})


class AdminEnrollmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = Enrollment.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated enrolment", {"id": obj.id})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted enrolment", {"id": instance.id})
        instance.delete()


class AdminLearningContentView(generics.ListCreateAPIView):
    serializer_class = ActivitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Activity.objects.all().select_related("course", "resource").order_by("course__title", "order_number")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created learning activity", {"id": obj.id, "title": obj.title})


class AdminLearningContentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ActivitySerializer
    permission_classes = [IsAuthenticated]
    queryset = Activity.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated learning activity", {"id": obj.id, "title": obj.title})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted learning activity", {"id": instance.id, "title": instance.title})
        instance.delete()


class AdminAssignmentsView(generics.ListCreateAPIView):
    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Assignment.objects.all().select_related("course", "teacher").order_by("-due_date")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created assignment", {"id": obj.id, "title": obj.title})


class AdminAssignmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AssignmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = Assignment.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated assignment", {"id": obj.id, "title": obj.title})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted assignment", {"id": instance.id, "title": instance.title})
        instance.delete()


class AdminAssessmentsView(generics.ListCreateAPIView):
    serializer_class = AssessmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Assessment.objects.all().select_related("course", "teacher").order_by("-due_date")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created assessment", {"id": obj.id, "title": obj.title})


class AdminAssessmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AssessmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = Assessment.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated assessment", {"id": obj.id, "title": obj.title})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted assessment", {"id": instance.id, "title": instance.title})
        instance.delete()


class AdminResultsView(generics.ListCreateAPIView):
    serializer_class = ResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Result.objects.all().select_related("learner", "course").order_by("-created_at")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Created result", {"id": obj.id, "learner": obj.learner_id})


class AdminResultDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ResultSerializer
    permission_classes = [IsAuthenticated]
    queryset = Result.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated result", {"id": obj.id})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        _admin_log(self.request, "Deleted result", {"id": instance.id})
        instance.delete()


class AdminParentLinksView(generics.ListCreateAPIView):
    serializer_class = ParentLinkSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN, User.Role.SCHOOL_ADMIN)
        return ParentLink.objects.all().select_related("parent", "learner").order_by("-created_at")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN, User.Role.SCHOOL_ADMIN)
        obj = serializer.save(created_by=self.request.user)
        _admin_log(self.request, "Created parent link", {"id": obj.id, "parent": obj.parent_id, "learner": obj.learner_id})


class AdminParentLinkDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ParentLinkSerializer
    permission_classes = [IsAuthenticated]
    queryset = ParentLink.objects.all()

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN, User.Role.SCHOOL_ADMIN)
        obj = serializer.save()
        _admin_log(self.request, "Updated parent link", {"id": obj.id})

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN, User.Role.SCHOOL_ADMIN)
        _admin_log(self.request, "Deleted parent link", {"id": instance.id})
        instance.delete()


class AdminActivityLogsView(generics.ListCreateAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return AuditLog.objects.all().select_related("actor").order_by("-created_at")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        serializer.save(actor=self.request.user)


class AdminActivityLogDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    queryset = AuditLog.objects.all()

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.ADMIN)
        instance.delete()

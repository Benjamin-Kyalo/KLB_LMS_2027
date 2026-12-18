import hashlib
import re
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from learning.models import (
    AcademicTerm,
    Achievement,
    Activity,
    ActivityCompletion,
    Announcement,
    Assessment,
    Assignment,
    AssignmentRubric,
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
    SiteSetting,
    Notification,
    ParentLink,
    Promotion,
    PasswordRecoveryAttempt,
    PasswordResetToken,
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
from users.models import Institution, User, UserSession

from .serializers import (
    AcademicTermSerializer,
    ActivityCompletionSerializer,
    ActivitySerializer,
    AnnouncementSerializer,
    AssessmentSerializer,
    ContactMessageSerializer,
    AssignmentSerializer,
    AuditLogSerializer,
    CalendarEventSerializer,
    CourseSerializer,
    CurriculumCompetencySerializer,
    DiscussionPostSerializer,
    DiscussionSerializer,
    EnrollmentSerializer,
    FeedbackTemplateSerializer,
    InstitutionSerializer,
    LearnerAchievementSerializer,
    NotificationSerializer,
    ParentLinkSerializer,
    ProfileUpdateSerializer,
    PromotionSerializer,
    RecentItemSerializer,
    ResourceSerializer,
    ResultSerializer,
    RubricMarkSerializer,
    RubricSerializer,
    SiteSettingSerializer,
    SavedFilterSerializer,
    StudentAssessmentSerializer,
    StudentAssignmentSerializer,
    StudentAssignmentSubmitSerializer,
    SubjectSerializer,
    TeachingAssignmentSerializer,
    UserSerializer,
)
from .services import client_ip, identifier_hash, log_event, notify, snapshot, user_agent

PERMISSION_MESSAGE = (
    "You do not have permission to make this change. Contact the KLB Learn administrator "
    "if you believe you need access."
)
GENERIC_RECOVERY_DETAIL = (
    "If the account details match an eligible account, recovery instructions will be sent."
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
        Q(assignments__teacher=user)
        | Q(assessments__teacher=user)
        | Q(teaching_assignments__teacher=user, teaching_assignments__is_active=True)
    ).distinct()


def filtered_resources(queryset, request):
    params = request.query_params
    search = params.get("search", "").strip()
    level = params.get("level")
    subject_id = params.get("subject")
    resource_type = params.get("resource_type")
    language = params.get("language")
    grade = params.get("grade", "").strip()
    topic = params.get("topic", "").strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(topic__icontains=search)
            | Q(author_or_publisher__icontains=search)
            | Q(subject__name__icontains=search)
        )
    if level:
        queryset = queryset.filter(level=level)
    if subject_id:
        if str(subject_id).isdigit():
            queryset = queryset.filter(subject_id=int(subject_id))
        else:
            queryset = queryset.filter(subject__name__icontains=subject_id)
    if resource_type:
        queryset = queryset.filter(resource_type=resource_type)
    if language:
        queryset = queryset.filter(language__icontains=language)
    if grade:
        queryset = queryset.filter(
            Q(subject__grade__icontains=grade)
            | Q(subject__topic__icontains=grade)
            | Q(topic__icontains=grade)
        )
    if topic:
        queryset = queryset.filter(Q(topic__icontains=topic) | Q(subject__topic__icontains=topic))
    return queryset


def linked_learner_ids(user):
    return ParentLink.objects.filter(parent=user, is_active=True).values_list("learner_id", flat=True)


def active_completions(user=None, **filters):
    qs = ActivityCompletion.objects.filter(is_archived=False, **filters)
    if user is not None:
        qs = qs.filter(learner=user)
    return qs


def active_submissions(**filters):
    return StudentAssignment.objects.filter(is_archived=False, **filters)


def active_attempts(**filters):
    return StudentAssessment.objects.filter(is_archived=False, **filters)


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
                "reset": "/api/auth/password-reset/",
                "security": "/api/account/security/",
                "notifications": "/api/notifications/",
                "search": "/api/search/",
                "profile": "/api/profile/",
                "learner": "/api/learner/dashboard/",
                "teacher": "/api/teacher/dashboard/",
                "parent": "/api/parent/dashboard/",
                "school": "/api/school/dashboard/",
                "admin": "/api/admin/dashboard/",
            },
        }
    )


def _device_label(raw):
    if not raw:
        return "Unknown device"
    browser = "Browser"
    if "Edg/" in raw:
        browser = "Microsoft Edge"
    elif "Chrome/" in raw and "Chromium" not in raw:
        browser = "Chrome"
    elif "Firefox/" in raw:
        browser = "Firefox"
    elif "Safari/" in raw:
        browser = "Safari"
    system = ""
    for token, label in (
        ("Windows", "Windows"),
        ("Android", "Android"),
        ("iPhone", "iPhone"),
        ("iPad", "iPad"),
        ("Mac OS X", "macOS"),
        ("Linux", "Linux"),
    ):
        if token in raw:
            system = label
            break
    return f"{browser} on {system}" if system else browser


def _session_expiry(remember):
    if remember:
        return timezone.now() + timedelta(days=settings.ACCOUNT_SESSION_REMEMBER_DAYS)
    return timezone.now() + timedelta(hours=settings.ACCOUNT_SESSION_HOURS)


def _serialize_session(session, current_id=None):
    return {
        "id": session.pk,
        "device": _device_label(session.user_agent),
        "user_agent": session.user_agent,
        "ip_address": session.ip_address,
        "remember_me": session.remember_me,
        "created_at": session.created_at,
        "last_seen_at": session.last_seen_at,
        "expires_at": session.expires_at,
        "revoked_at": session.revoked_at,
        "is_active": session.is_active,
        "current": current_id is not None and session.pk == current_id,
    }


class AdminAnnouncementView(generics.ListCreateAPIView):
    serializer_class = AnnouncementSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Announcement.objects.all()

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        serializer.save()


class AdminAnnouncementDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AnnouncementSerializer
    permission_classes = [IsAuthenticated]
    queryset = Announcement.objects.all()

    def get_object(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return super().get_object()


class AdminPromotionView(generics.ListCreateAPIView):
    serializer_class = PromotionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return Promotion.objects.all()

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.ADMIN)
        serializer.save()


class AdminPromotionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PromotionSerializer
    permission_classes = [IsAuthenticated]
    queryset = Promotion.objects.all()

    def get_object(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return super().get_object()


class AdminContactMessageView(generics.ListAPIView):
    serializer_class = ContactMessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return ContactMessage.objects.all()


class AdminContactMessageDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ContactMessageSerializer
    permission_classes = [IsAuthenticated]
    queryset = ContactMessage.objects.all()

    def get_object(self):
        require_roles(self.request.user, User.Role.ADMIN)
        return super().get_object()


@api_view(["POST"])
@permission_classes([AllowAny])
def signin(request):
    email = str(request.data.get("email", "")).strip()
    password = request.data.get("password", "")
    remember = bool(request.data.get("remember"))

    if not email or not password:
        log_event(
            request,
            None,
            "Failed sign-in",
            "session",
            details={"email": email[:254], "reason": "missing_credentials"},
        )
        return Response(
            {"detail": "The username or password is incorrect. Check your details and try again."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    user = User.objects.filter(email__iexact=email).first()
    if user is None or not user.check_password(password):
        log_event(
            request,
            user,
            "Failed sign-in",
            "session",
            details={"email": email[:254], "reason": "invalid_credentials"},
        )
        return Response(
            {"detail": "The username or password is incorrect. Check your details and try again."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.is_active:
        log_event(
            request,
            user,
            "Failed sign-in",
            "session",
            details={"email": email[:254], "reason": "inactive_account"},
        )
        return Response(
            {
                "detail": "This account is not active. Contact your school or institution administrator for assistance."
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    now = timezone.now()
    user.last_login = now
    user.save(update_fields=["last_login"])
    session = UserSession.objects.create(
        user=user,
        key=secrets.token_hex(32),
        remember_me=remember,
        ip_address=client_ip(request),
        user_agent=user_agent(request),
        expires_at=_session_expiry(remember),
    )
    log_event(
        request,
        user,
        "Signed in",
        "session",
        session.pk,
        after={"remember_me": remember, "expires_at": session.expires_at.isoformat()},
        details={"device": _device_label(session.user_agent)},
    )
    return Response(
        {
            "token": session.key,
            "expires_at": session.expires_at,
            "user": UserSerializer(user).data,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def signout(request):
    session = request.auth
    if isinstance(session, UserSession) and session.revoked_at is None:
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at"])
        log_event(request, request.user, "Signed out", "session", session.pk)
    return Response({"detail": "You have signed out of KLB Learn."})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def session(request):
    current = request.auth if isinstance(request.auth, UserSession) else None
    data = {"authenticated": True, "user": UserSerializer(request.user).data}
    if current:
        data["session"] = {"id": current.pk, "expires_at": current.expires_at}
    return Response(data)


def _email_delivery_configured():
    return bool(getattr(settings, "EMAIL_HOST", ""))


@api_view(["POST"])
@permission_classes([AllowAny])
def password_recovery(request):
    identifier = str(request.data.get("identifier") or request.data.get("email") or "").strip()
    ip = client_ip(request)
    now = timezone.now()
    delivery_configured = _email_delivery_configured()

    if not identifier:
        return Response(
            {"detail": "Enter the email address associated with your account.", "delivery_configured": delivery_configured},
            status=status.HTTP_400_BAD_REQUEST,
        )

    ip_window = now - timedelta(minutes=settings.PASSWORD_RECOVERY_IP_WINDOW_MINUTES)
    email_window = now - timedelta(minutes=settings.PASSWORD_RECOVERY_EMAIL_WINDOW_MINUTES)
    id_hash = identifier_hash(identifier)
    ip_count = PasswordRecoveryAttempt.objects.filter(ip_address=ip, created_at__gte=ip_window).count()
    id_count = PasswordRecoveryAttempt.objects.filter(
        identifier_hash=id_hash, created_at__gte=email_window
    ).count()
    if ip_count >= settings.PASSWORD_RECOVERY_IP_LIMIT or id_count >= settings.PASSWORD_RECOVERY_EMAIL_LIMIT:
        return Response(
            {
                "detail": "Too many password recovery requests. Wait a little and try again.",
                "delivery_configured": delivery_configured,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    user = User.objects.filter(email__iexact=identifier, is_active=True).first()
    PasswordRecoveryAttempt.objects.create(user=user, identifier_hash=id_hash, ip_address=ip)

    if not delivery_configured:
        return Response(
            {
                "detail": (
                    "Email delivery is not configured in this environment, so recovery emails "
                    "cannot be sent. Contact your school or institution administrator for help "
                    "with your account."
                ),
                "delivery_configured": False,
            }
        )

    if user is not None:
        raw_token = secrets.token_urlsafe(32)
        reset = PasswordResetToken.objects.create(
            user=user,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            requested_ip=ip,
            expires_at=now + timedelta(minutes=settings.PASSWORD_RESET_TIMEOUT_MINUTES),
        )
        reset_link = f"{settings.FRONTEND_ORIGIN}/reset-password?token={raw_token}"
        message = (
            f"Hello {user.full_name},\n\n"
            "We received a request to reset your KLB Learn password. "
            f"Open this link within {settings.PASSWORD_RESET_TIMEOUT_MINUTES} minutes to choose a new password:\n\n"
            f"{reset_link}\n\n"
            "This link can be used once. If you did not request this, you can ignore this email. "
            "Do not forward this link to anyone.\n"
        )
        try:
            send_mail(
                "KLB Learn password recovery",
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
        except Exception as exc:  # Delivery failure must not reveal account existence.
            reset.used_at = timezone.now()
            reset.save(update_fields=["used_at"])
            log_event(
                request,
                None,
                "Password recovery email failed",
                "password_reset",
                reset.pk,
                details={"user_id": user.pk, "error": str(exc)[:200]},
            )
        else:
            log_event(
                request,
                None,
                "Requested password recovery",
                "password_reset",
                reset.pk,
                details={"user_id": user.pk},
            )

    return Response({"detail": GENERIC_RECOVERY_DETAIL, "delivery_configured": True})


@api_view(["GET"])
@permission_classes([AllowAny])
def password_reset_validate(request):
    raw_token = str(request.query_params.get("token", "")).strip()
    valid = False
    if raw_token:
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        reset = PasswordResetToken.objects.filter(token_hash=token_hash).select_related("user").first()
        valid = bool(
            reset
            and reset.used_at is None
            and reset.expires_at > timezone.now()
            and reset.user.is_active
        )
    return Response({"valid": valid})


@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_confirm(request):
    raw_token = str(request.data.get("token", "")).strip()
    new_password = str(request.data.get("new_password", ""))
    confirm_password = request.data.get("confirm_password")
    if not raw_token:
        return Response(
            {"detail": "This password reset link is invalid. Request a new recovery email."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not new_password:
        return Response({"new_password": ["Enter a new password."]}, status=status.HTTP_400_BAD_REQUEST)
    if confirm_password is not None and new_password != str(confirm_password):
        return Response(
            {"confirm_password": ["The passwords do not match."]}, status=status.HTTP_400_BAD_REQUEST
        )

    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    with transaction.atomic():
        reset = (
            PasswordResetToken.objects.select_for_update()
            .select_related("user")
            .filter(token_hash=token_hash)
            .first()
        )
        now = timezone.now()
        if reset is None or reset.used_at is not None:
            return Response(
                {"detail": "This password reset link is invalid or has already been used."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if reset.expires_at <= now:
            return Response(
                {"detail": "This password reset link has expired. Request a new recovery email."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not reset.user.is_active:
            return Response(
                {"detail": "This account is not active. Contact your school or institution administrator."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_password(new_password, reset.user)
        except DjangoValidationError as exc:
            raise ValidationError({"new_password": list(exc.messages)})
        if reset.user.check_password(new_password):
            raise ValidationError(
                {"new_password": ["Choose a password that is different from your current password."]}
            )
        reset.user.set_password(new_password)
        reset.user.save(update_fields=["password"])
        reset.used_at = now
        reset.save(update_fields=["used_at"])
        revoked = UserSession.objects.filter(user=reset.user, revoked_at__isnull=True).update(
            revoked_at=now
        )
    log_event(
        request,
        reset.user,
        "Reset password",
        "account",
        reset.user.pk,
        details={"sessions_revoked": revoked},
    )
    return Response(
        {
            "detail": "Your password has been changed. Sign in with your new password. All previous sessions have been signed out."
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def public_announcements(request):
    now = timezone.now()
    queryset = Announcement.objects.filter(is_active=True).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=now)
    ).filter(
        Q(ends_at__isnull=True) | Q(ends_at__gte=now)
    )
    return Response(AnnouncementSerializer(queryset, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def public_promotions(request):
    queryset = Promotion.objects.filter(is_active=True).order_by("order_number", "-created_at")
    return Response(PromotionSerializer(queryset, many=True, context={"request": request}).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def public_site_settings(request):
    setting = SiteSetting.current()
    return Response(SiteSettingSerializer(setting, context={"request": request}).data)


class AdminSiteSettingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.ADMIN)
        return Response(SiteSettingSerializer(SiteSetting.current(), context={"request": request}).data)

    def patch(self, request):
        require_roles(request.user, User.Role.ADMIN)
        setting = SiteSetting.current()
        serializer = SiteSettingSerializer(
            setting, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_event(
            request,
            request.user,
            "Updated site branding",
            "site_setting",
            setting.pk,
            after=serializer.data,
        )
        return Response(serializer.data)


@api_view(["POST"])
@permission_classes([AllowAny])
def contact_submission(request):
    name = str(request.data.get("name", "")).strip()
    email = str(request.data.get("email", "")).strip()
    phone = str(request.data.get("phone", "")).strip()
    topic = str(request.data.get("topic", ContactMessage.Topic.GENERAL)).strip()
    message = str(request.data.get("message", "")).strip()

    if len(name) < 2:
        return Response({"name": ["Enter your full name."]}, status=status.HTTP_400_BAD_REQUEST)
    if len(email) > 254 or "@" not in email:
        return Response({"email": ["Enter a valid email address."]}, status=status.HTTP_400_BAD_REQUEST)
    if topic not in ContactMessage.Topic.values:
        topic = ContactMessage.Topic.GENERAL
    if len(message) < 10:
        return Response({"message": ["Enter a message of at least 10 characters."]}, status=status.HTTP_400_BAD_REQUEST)

    ContactMessage.objects.create(
        name=name[:120],
        email=email[:254],
        phone=phone[:40],
        topic=topic,
        message=message,
    )
    return Response(
        {"detail": "Thank you. Your message has been received. KLB will review it for the appropriate team."},
        status=status.HTTP_201_CREATED,
    )


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def _save(self, request, partial):
        before = snapshot(request.user)
        serializer = ProfileUpdateSerializer(
            request.user, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_event(
            request,
            request.user,
            "Updated profile",
            "profile",
            request.user.pk,
            before=before,
            after=snapshot(request.user),
        )
        return Response(
            {"detail": "Your changes have been saved.", "user": UserSerializer(request.user).data}
        )

    def put(self, request):
        return self._save(request, partial=False)

    def patch(self, request):
        return self._save(request, partial=True)


class OnboardingView(APIView):
    permission_classes = [IsAuthenticated]

    def _steps(self, user):
        role = User.Role.ADMIN if user.is_superuser and user.role == User.Role.ADMIN else user.role
        steps = []
        if role == User.Role.LEARNER:
            courses = learner_courses(user)
            assignments = Assignment.objects.filter(course__in=courses, is_published=True)
            assessments = Assessment.objects.filter(course__in=courses, is_published=True)
            steps = [
                {
                    "key": "open_course",
                    "label": "Open your learning space",
                    "description": "Review the courses and subjects assigned to your account.",
                    "done": courses.exists(),
                    "to": "/portal/learner/courses",
                },
                {
                    "key": "complete_activity",
                    "label": "Complete a learning activity",
                    "description": "Open a course, follow an activity and mark it complete.",
                    "done": active_completions(learner=user).exists(),
                    "to": "/portal/learner/courses",
                },
                {
                    "key": "submit_work",
                    "label": "Submit an assignment or assessment",
                    "description": "Check due dates and send your work to your teacher.",
                    "done": active_submissions(
                        learner=user,
                        status__in=[
                            StudentAssignment.Status.SUBMITTED,
                            StudentAssignment.Status.RETURNED,
                            StudentAssignment.Status.GRADED,
                        ],
                    ).exists()
                    or active_attempts(
                        learner=user,
                        status__in=[StudentAssessment.Status.SUBMITTED, StudentAssessment.Status.MARKED],
                    ).exists(),
                    "to": "/portal/learner/assignments",
                },
                {
                    "key": "review_progress",
                    "label": "Review feedback and progress",
                    "description": "Check released results and comments shared with you.",
                    "done": Result.objects.filter(learner=user, released=True).exists()
                    or active_submissions(learner=user).exclude(feedback="").exists(),
                    "to": "/portal/learner/progress",
                },
            ]
        elif role == User.Role.TEACHER:
            reviewed = StudentAssignment.objects.filter(
                assignment__teacher=user, reviewed_at__isnull=False, is_archived=False
            ).exists()
            steps = [
                {
                    "key": "review_classes",
                    "label": "Review your classes",
                    "description": "Check the classes and subjects linked to your teaching account.",
                    "done": teacher_courses(user).exists(),
                    "to": "/portal/teacher/classes",
                },
                {
                    "key": "first_assignment",
                    "label": "Prepare an assignment or assessment",
                    "description": "Create or review work for one of your classes.",
                    "done": Assignment.objects.filter(teacher=user).exists()
                    or Assessment.objects.filter(teacher=user).exists(),
                    "to": "/portal/teacher/assignments",
                },
                {
                    "key": "review_work",
                    "label": "Review learner work",
                    "description": "Open the marking queue and record clear feedback.",
                    "done": reviewed,
                    "to": "/portal/teacher/marking",
                },
                {
                    "key": "reusable_feedback",
                    "label": "Save a reusable comment",
                    "description": "Keep frequently used feedback ready in the marking queue.",
                    "done": FeedbackTemplate.objects.filter(teacher=user).exists(),
                    "to": "/portal/teacher/marking",
                },
            ]
        elif role == User.Role.SCHOOL_ADMIN:
            institution = user.institution
            enrolments = Enrollment.objects.filter(course__institution=institution) if institution else Enrollment.objects.none()
            steps = [
                {
                    "key": "institution",
                    "label": "Confirm your institution record",
                    "description": "Make sure your school or institution details are present.",
                    "done": institution is not None,
                    "to": "/portal/school/settings",
                },
                {
                    "key": "assign_teacher",
                    "label": "Assign a teacher to a class",
                    "description": "Connect a teacher account to a class in your institution.",
                    "done": TeachingAssignment.objects.filter(
                        course__institution=institution, is_active=True
                    ).exists()
                    if institution
                    else False,
                    "to": "/portal/school/teaching",
                },
                {
                    "key": "enrol_learner",
                    "label": "Enrol a learner in a class",
                    "description": "Add a learner to the right class so their learning can begin.",
                    "done": enrolments.exists(),
                    "to": "/portal/school/enrolments",
                },
                {
                    "key": "review_progress",
                    "label": "Review learner progress",
                    "description": "Follow progress and identify learners who may need support.",
                    "done": enrolments.filter(progress_percentage__gt=0).exists(),
                    "to": "/portal/school/progress",
                },
            ]
        elif role == User.Role.ADMIN:
            steps = [
                {
                    "key": "institutions",
                    "label": "Review institutions",
                    "description": "Check the institutions configured for the platform.",
                    "done": Institution.objects.exists(),
                    "to": "/portal/admin/institutions",
                },
                {
                    "key": "curriculum",
                    "label": "Set up curriculum subjects",
                    "description": "Organise subjects, courses and learning content in the curriculum tree.",
                    "done": Subject.objects.exists(),
                    "to": "/portal/admin/curriculum",
                },
                {
                    "key": "publish_content",
                    "label": "Publish approved content",
                    "description": "Only publish resources or courses once details and approvals are checked.",
                    "done": Course.objects.filter(is_published=True).exists()
                    or Resource.objects.filter(is_published=True).exists(),
                    "to": "/portal/admin/library",
                },
                {
                    "key": "review_logs",
                    "label": "Review activity logs",
                    "description": "Use audit records for authorised monitoring and accountability.",
                    "done": AuditLog.objects.exists(),
                    "to": "/portal/admin/logs",
                },
            ]
        elif role == User.Role.PARENT:
            linked = linked_learner_ids(user)
            steps = [
                {
                    "key": "linked_learners",
                    "label": "Review linked learners",
                    "description": "Confirm the learner records authorised for your account.",
                    "done": bool(linked),
                    "to": "/portal/parent",
                },
                {
                    "key": "follow_work",
                    "label": "Follow submitted work",
                    "description": "Check assignments and feedback shared for the linked learner.",
                    "done": active_submissions(learner_id__in=linked).exclude(
                        submitted_at__isnull=True
                    ).exists()
                    if linked
                    else False,
                    "to": "/portal/parent/assignments",
                },
                {
                    "key": "released_results",
                    "label": "Check released results",
                    "description": "Only results released by the teacher or institution are shown.",
                    "done": Result.objects.filter(learner_id__in=linked, released=True).exists()
                    if linked
                    else False,
                    "to": "/portal/parent/results",
                },
                {
                    "key": "timeline",
                    "label": "Open the learning timeline",
                    "description": "See recent learning activity recorded for the linked learner.",
                    "done": active_completions(learner_id__in=linked).exists() if linked else False,
                    "to": "/portal/parent/timeline",
                },
            ]
        return steps

    def _payload(self, user):
        steps = self._steps(user)
        done = sum(1 for step in steps if step["done"])
        return {
            "steps": steps,
            "completed_steps": done,
            "total_steps": len(steps),
            "all_done": bool(steps) and done == len(steps),
            "dismissed": user.onboarding_completed_at is not None,
            "completed_at": user.onboarding_completed_at,
        }

    def get(self, request):
        return Response(self._payload(request.user))

    def post(self, request):
        if request.user.onboarding_completed_at is None:
            request.user.onboarding_completed_at = timezone.now()
            request.user.save(update_fields=["onboarding_completed_at"])
            log_event(request, request.user, "Completed onboarding", "onboarding", request.user.pk)
        return Response(self._payload(request.user))


class AccountSecurityView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        current_id = request.auth.pk if isinstance(request.auth, UserSession) else None
        sessions = list(UserSession.objects.filter(user=request.user).order_by("-created_at")[:25])
        return Response(
            {
                "current_session_id": current_id,
                "sessions": [_serialize_session(session, current_id) for session in sessions],
                "recent_signins": [
                    _serialize_session(session, current_id) for session in sessions[:10]
                ],
                "session_policy": {
                    "standard_hours": settings.ACCOUNT_SESSION_HOURS,
                    "remember_days": settings.ACCOUNT_SESSION_REMEMBER_DAYS,
                },
            }
        )


class AccountSessionRevokeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        current_id = request.auth.pk if isinstance(request.auth, UserSession) else None
        session = get_object_or_404(UserSession, pk=pk, user=request.user)
        if session.revoked_at is None:
            session.revoked_at = timezone.now()
            session.save(update_fields=["revoked_at"])
            log_event(request, request.user, "Revoked session", "session", session.pk)
        return Response(
            {
                "detail": "That session has been signed out."
                if pk != current_id
                else "Your current session has been signed out.",
                "current": pk == current_id,
            }
        )


class SignOutAllView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        now = timezone.now()
        revoked = UserSession.objects.filter(user=request.user, revoked_at__isnull=True).update(
            revoked_at=now
        )
        log_event(
            request,
            request.user,
            "Signed out all devices",
            "session",
            details={"sessions_revoked": revoked},
        )
        return Response(
            {
                "detail": "All sessions for your account have been signed out. Sign in again on each device you want to use."
            }
        )


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current_password = str(request.data.get("current_password", ""))
        new_password = str(request.data.get("new_password", ""))
        confirm_password = request.data.get("confirm_password")
        errors = {}
        if not request.user.check_password(current_password):
            errors["current_password"] = ["Your current password is not correct."]
        if not new_password:
            errors["new_password"] = ["Enter a new password."]
        if confirm_password is not None and new_password != str(confirm_password):
            errors["confirm_password"] = ["The new passwords do not match."]
        if errors:
            raise ValidationError(errors)
        if request.user.check_password(new_password):
            raise ValidationError(
                {"new_password": ["Choose a password that is different from your current password."]}
            )
        try:
            validate_password(new_password, request.user)
        except DjangoValidationError as exc:
            raise ValidationError({"new_password": list(exc.messages)})

        request.user.set_password(new_password)
        request.user.save(update_fields=["password"])
        current_id = request.auth.pk if isinstance(request.auth, UserSession) else None
        others = UserSession.objects.filter(user=request.user, revoked_at__isnull=True).exclude(
            pk=current_id
        )
        revoked = others.update(revoked_at=timezone.now())
        log_event(
            request,
            request.user,
            "Changed password",
            "account",
            request.user.pk,
            details={"other_sessions_revoked": revoked},
        )
        return Response(
            {
                "detail": "Your password has been changed."
                + (f" {revoked} other session(s) were signed out." if revoked else "")
            }
        )


# ---------------------------------------------------------------------------
# Notifications and action centre
# ---------------------------------------------------------------------------


def _pending_assignment_count(user):
    courses = learner_courses(user)
    assignments = Assignment.objects.filter(course__in=courses, is_published=True)
    submitted_ids = active_submissions(
        learner=user,
        status__in=[
            StudentAssignment.Status.SUBMITTED,
            StudentAssignment.Status.RETURNED,
            StudentAssignment.Status.GRADED,
        ],
    ).values_list("assignment_id", flat=True)
    return assignments.exclude(pk__in=submitted_ids).count()


def _action_items(user):
    items = []
    if user.role == User.Role.LEARNER or user.is_superuser and user.role == User.Role.LEARNER:
        pending = _pending_assignment_count(user)
        if pending:
            items.append(
                {
                    "key": "assignments_due",
                    "label": f"{pending} assignment{'s' if pending != 1 else ''} to submit",
                    "to": "/portal/learner/assignments",
                }
            )
        course = learner_courses(user).order_by("title").first()
        if course:
            items.append(
                {
                    "key": "continue_learning",
                    "label": f"Continue learning: {course.title}",
                    "to": f"/portal/learner/courses/{course.pk}",
                }
            )
    elif user.role == User.Role.TEACHER:
        pending = active_submissions(
            assignment__teacher=user, status=StudentAssignment.Status.SUBMITTED
        ).count()
        if pending:
            items.append(
                {
                    "key": "marking_queue",
                    "label": f"{pending} submission{'s' if pending != 1 else ''} waiting for marking",
                    "to": "/portal/teacher/marking",
                }
            )
    elif user.role == User.Role.ADMIN:
        items.append({"key": "logs", "label": "Review recent activity logs", "to": "/portal/admin/logs"})
    return items


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = Notification.objects.filter(recipient=request.user)
        if request.query_params.get("unread") in ("1", "true"):
            queryset = queryset.filter(is_read=False)
        unread = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return Response(
            {
                "unread_count": unread,
                "results": NotificationSerializer(queryset[:40], many=True).data,
                "actions": _action_items(request.user),
            }
        )


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=["is_read", "read_at"])
        return Response(
            {
                "detail": "Notification marked as read.",
                "notification": NotificationSerializer(notification).data,
                "unread_count": Notification.objects.filter(
                    recipient=request.user, is_read=False
                ).count(),
            }
        )


class NotificationReadAllView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        updated = Notification.objects.filter(recipient=request.user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )
        return Response({"detail": f"{updated} notification(s) marked as read.", "unread_count": 0})


# ---------------------------------------------------------------------------
# Public catalogue
# ---------------------------------------------------------------------------


class PublicResourcesView(generics.ListAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return filtered_resources(Resource.objects.filter(is_published=True), self.request).order_by(
            "title"
        )


class PublicResourceDetailView(generics.RetrieveAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Resource.objects.filter(is_published=True).select_related("subject")


class PublicSubjectsView(generics.ListAPIView):
    serializer_class = SubjectSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        return Subject.objects.filter(is_active=True, resources__is_published=True).distinct().order_by(
            "name"
        )


# ---------------------------------------------------------------------------
# Learner portal
# ---------------------------------------------------------------------------


def _submission_for(learner, assignment, create=True):
    submission = StudentAssignment.objects.filter(learner=learner, assignment=assignment).first()
    if submission is None and create:
        submission = StudentAssignment.objects.create(learner=learner, assignment=assignment)
    return submission


def _attempt_for(learner, assessment, create=True):
    attempt = StudentAssessment.objects.filter(learner=learner, assessment=assessment).first()
    if attempt is None and create:
        attempt = StudentAssessment.objects.create(learner=learner, assessment=assessment)
    return attempt


def _next_action(course, activities, completed_ids, assignments, submissions, assessments, attempts):
    for activity in activities:
        if activity.pk not in completed_ids:
            return {
                "type": "activity",
                "label": "Continue learning activity",
                "title": activity.title,
                "to": f"/portal/learner/courses/{course.pk}#activity-{activity.pk}",
            }
    open_assignment_statuses = {
        StudentAssignment.Status.NOT_STARTED,
        StudentAssignment.Status.IN_PROGRESS,
    }
    for assignment in assignments:
        submission = submissions.get(assignment.pk)
        status_value = submission.status if submission else StudentAssignment.Status.NOT_STARTED
        if status_value in open_assignment_statuses:
            return {
                "type": "assignment",
                "label": "Submit assignment",
                "title": assignment.title,
                "due_date": assignment.due_date.isoformat(),
                "to": f"/portal/learner/assignments#assignment-{assignment.pk}",
            }
    for assessment in assessments:
        attempt = attempts.get(assessment.pk)
        status_value = attempt.status if attempt else StudentAssessment.Status.NOT_STARTED
        if status_value == StudentAssessment.Status.NOT_STARTED:
            return {
                "type": "assessment",
                "label": "Start assessment",
                "title": assessment.title,
                "due_date": assessment.due_date.isoformat(),
                "to": f"/portal/learner/assessments#assessment-{assessment.pk}",
            }
    return {
        "type": "review",
        "label": "Review your progress",
        "title": course.title,
        "to": "/portal/learner/progress",
    }


def _course_learning_payload(user, course, request=None):
    context = {"request": request}
    enrollment = Enrollment.objects.filter(learner=user, course=course).first()
    activities = list(
        Activity.objects.filter(course=course, is_published=True)
        .select_related("resource")
        .order_by("order_number", "id")
    )
    completed_ids = set(
        active_completions(learner=user, activity__in=activities).values_list(
            "activity_id", flat=True
        )
    )
    assignments = list(
        Assignment.objects.filter(course=course, is_published=True).order_by("due_date", "id")
    )
    submissions = {
        item.assignment_id: item
        for item in active_submissions(learner=user, assignment__in=assignments)
    }
    assessments = list(
        Assessment.objects.filter(course=course, is_published=True).order_by("due_date", "id")
    )
    attempts = {
        item.assessment_id: item
        for item in active_attempts(learner=user, assessment__in=assessments)
    }
    activities_data = []
    for activity in activities:
        row = ActivitySerializer(activity, context=context).data
        row["completed"] = activity.pk in completed_ids
        activities_data.append(row)
    assignments_data = []
    for assignment in assignments:
        row = AssignmentSerializer(assignment, context=context).data
        submission = submissions.get(assignment.pk)
        row["submission_status"] = submission.status if submission else StudentAssignment.Status.NOT_STARTED
        row["submission_id"] = submission.pk if submission else None
        row["grade"] = submission.grade if submission else None
        row["feedback"] = submission.feedback if submission else ""
        assignments_data.append(row)
    assessments_data = []
    for assessment in assessments:
        row = AssessmentSerializer(assessment, context=context).data
        attempt = attempts.get(assessment.pk)
        row["attempt_status"] = attempt.status if attempt else StudentAssessment.Status.NOT_STARTED
        row["attempt_id"] = attempt.pk if attempt else None
        row["score"] = attempt.score if attempt else None
        row["feedback"] = attempt.feedback if attempt else ""
        assessments_data.append(row)
    resources = Resource.objects.filter(subject=course.subject, is_published=True).order_by("title")
    next_action = _next_action(
        course, activities, completed_ids, assignments, submissions, assessments, attempts
    )
    return {
        "course": CourseSerializer(course, context=context).data,
        "progress": enrollment.progress_percentage if enrollment else 0,
        "enrolled_at": enrollment.enrolled_at if enrollment else None,
        "enrollment_status": enrollment.status if enrollment else None,
        "learning_materials": ResourceSerializer(resources, many=True, context=context).data,
        "activities": activities_data,
        "assignments": assignments_data,
        "assessments": assessments_data,
        "completed_activities": len(completed_ids),
        "total_activities": len(activities),
        "next_action": next_action,
    }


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
        recent = active_completions(learner=user).select_related("activity")[:5]

        continue_learning = None
        ordered_courses = list(
            courses.select_related("subject").order_by("title")
        )
        ordered_courses.sort(
            key=lambda c: (
                -1
                if (Enrollment.objects.filter(learner=user, course=c).values_list("progress_percentage", flat=True).first() or 0)
                < 100
                else 0
            )
        )
        for course in ordered_courses:
            payload = _course_learning_payload(user, course, request)
            continue_learning = {
                "course_id": course.pk,
                "title": course.title,
                "subject_name": course.subject.name,
                "progress": payload["progress"],
                "completed_activities": payload["completed_activities"],
                "total_activities": payload["total_activities"],
                "next_action": payload["next_action"],
            }
            if payload["progress"] < 100:
                break

        return Response(
            {
                "my_courses": courses.count(),
                "tasks_due": assignments.count(),
                "assessments": assessments.count(),
                "completed_activities": active_completions(learner=user).count(),
                "continue_learning": continue_learning,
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


class LearnerCoursesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.LEARNER)
        courses = learner_courses(request.user).select_related("subject", "institution").order_by("title")
        rows = []
        for course in courses:
            payload = _course_learning_payload(request.user, course, request)
            rows.append(
                {
                    "id": course.pk,
                    "title": course.title,
                    "description": course.description,
                    "subject": course.subject_id,
                    "subject_name": course.subject.name,
                    "institution_name": course.institution.name if course.institution else "",
                    "level": course.level,
                    "progress": payload["progress"],
                    "enrollment_status": payload["enrollment_status"],
                    "completed_activities": payload["completed_activities"],
                    "total_activities": payload["total_activities"],
                    "next_action": payload["next_action"],
                }
            )
        return Response(rows)


class LearnerCourseDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        course = get_object_or_404(learner_courses(request.user), pk=pk)
        return Response(_course_learning_payload(request.user, course, request))


class LearnerResourcesView(generics.ListAPIView):
    serializer_class = ResourceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.LEARNER)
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
            submission = _submission_for(request.user, assignment)
            if submission.is_archived:
                continue
            rows.append(
                StudentAssignmentSerializer(submission, context={"request": request}).data
            )
        rows.sort(key=lambda row: row["id"])
        return Response(rows)


from rest_framework.parsers import FormParser, JSONParser, MultiPartParser


class LearnerAssignmentDetailView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assignment = get_object_or_404(
            Assignment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        submission = _submission_for(request.user, assignment)
        if submission.is_archived:
            return Response(
                {"detail": "This submission record is not available."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            StudentAssignmentSerializer(submission, context={"request": request}).data
        )

    def post(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assignment = get_object_or_404(
            Assignment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        submission = _submission_for(request.user, assignment)
        if submission.is_archived:
            return Response(
                {"detail": "This submission record is not available."},
                status=status.HTTP_404_NOT_FOUND,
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
        if not is_draft:
            notify(
                assignment.teacher,
                f"New submission: {assignment.title}",
                f"{request.user.full_name} submitted work for {assignment.course.title}.",
                f"/portal/teacher/marking?submission={submission.pk}",
                Notification.Category.ACTION,
                actor=request.user,
            )
            log_event(
                request,
                request.user,
                "Submitted assignment",
                "student_assignment",
                submission.pk,
                details={"assignment": assignment.pk},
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
            attempt = _attempt_for(request.user, assessment)
            if attempt.is_archived:
                continue
            rows.append(StudentAssessmentSerializer(attempt).data)
        return Response(rows)


class LearnerAssessmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assessment = get_object_or_404(
            Assessment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        attempt = _attempt_for(request.user, assessment)
        if attempt.is_archived:
            return Response(
                {"detail": "This assessment attempt is not available."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(StudentAssessmentSerializer(attempt).data)

    def post(self, request, pk):
        require_roles(request.user, User.Role.LEARNER)
        assessment = get_object_or_404(
            Assessment, pk=pk, is_published=True, course__in=learner_courses(request.user)
        )
        attempt = _attempt_for(request.user, assessment)
        if attempt.is_archived:
            return Response(
                {"detail": "This assessment attempt is not available."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if attempt.status in (StudentAssessment.Status.SUBMITTED, StudentAssessment.Status.MARKED):
            return Response(
                {"detail": "A submission has already been recorded for this activity."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if attempt.attempt_number >= assessment.attempt_limit and attempt.status != StudentAssessment.Status.NOT_STARTED:
            return Response(
                {"detail": "No further attempts are available for this assessment."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        attempt.response_text = request.data.get("response_text", "")
        attempt.status = StudentAssessment.Status.SUBMITTED
        attempt.submitted_at = timezone.now()
        attempt.save()
        notify(
            assessment.teacher,
            f"Assessment submitted: {assessment.title}",
            f"{request.user.full_name} submitted a response for {assessment.course.title}.",
            "/portal/teacher/assessments",
            Notification.Category.ACTION,
            actor=request.user,
        )
        log_event(
            request,
            request.user,
            "Submitted assessment",
            "student_assessment",
            attempt.pk,
            details={"assessment": assessment.pk},
        )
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
        completed = active_completions(learner=request.user).count()
        remaining = max(total_activities - completed, 0)
        return Response(
            {
                "activities_completed": completed,
                "activities_remaining": remaining,
                "assessments_submitted": active_attempts(
                    learner=request.user, status__in=["submitted", "marked"]
                ).count(),
                "feedback_available": active_submissions(learner=request.user, feedback__gt="").count()
                + active_attempts(learner=request.user, feedback__gt="").count(),
                "recent_activity": ActivityCompletionSerializer(
                    active_completions(learner=request.user).select_related("activity")[:10],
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
        completion, created = ActivityCompletion.objects.update_or_create(
            learner=request.user,
            activity=activity,
            defaults={"is_archived": False, "archived_at": None, "archived_by": None},
        )
        total = Activity.objects.filter(course=activity.course, is_published=True).count()
        done = active_completions(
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
        pending = active_submissions(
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
        course = serializer.validated_data["course"]
        if course not in teacher_courses(self.request.user):
            raise PermissionDenied(PERMISSION_MESSAGE)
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


def _parse_grade(raw, max_marks):
    if raw in (None, ""):
        return None
    try:
        grade = float(raw)
    except (TypeError, ValueError):
        raise ValidationError({"grade": ["Enter a valid number."]})
    if grade < 0 or (max_marks is not None and grade > float(max_marks)):
        raise ValidationError(
            {"grade": [f"Enter a result between 0 and {max_marks}."]}
        )
    return grade


def _finalize_submission(request, submission, grade, feedback, return_to_learner):
    submission.grade = grade
    submission.feedback = feedback or ""
    submission.status = (
        StudentAssignment.Status.RETURNED
        if return_to_learner
        else StudentAssignment.Status.GRADED
    )
    submission.reviewed_at = timezone.now()
    submission.save()
    notify(
        submission.learner,
        f"Feedback available: {submission.assignment.title}",
        "Your teacher has reviewed your submission. Open your assignments to read the feedback.",
        f"/portal/learner/assignments#assignment-{submission.assignment_id}",
        Notification.Category.LEARNING,
        actor=request.user,
    )
    log_event(
        request,
        request.user,
        "Reviewed assignment submission",
        "student_assignment",
        submission.pk,
        details={"status": submission.status, "grade": str(submission.grade) if submission.grade is not None else None},
    )


class TeacherMarkingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.TEACHER)
        submissions = active_submissions(assignment__teacher=request.user).select_related(
            "assignment", "assignment__course", "learner"
        )
        status_filter = request.query_params.get("status", "submitted")
        if status_filter and status_filter != "all":
            submissions = submissions.filter(status=status_filter)
        course_id = request.query_params.get("course")
        if course_id:
            submissions = submissions.filter(assignment__course_id=course_id)
        search = request.query_params.get("search", "").strip()
        if search:
            submissions = submissions.filter(
                Q(learner__full_name__icontains=search)
                | Q(assignment__title__icontains=search)
                | Q(submission_text__icontains=search)
            )
        submissions = submissions.order_by("-submitted_at", "-id")
        return Response(
            StudentAssignmentSerializer(submissions, context={"request": request}, many=True).data
        )

    def post(self, request, pk):
        require_roles(request.user, User.Role.TEACHER)
        submission = get_object_or_404(
            StudentAssignment, pk=pk, assignment__teacher=request.user, is_archived=False
        )
        is_draft = bool(request.data.get("draft"))
        grade = _parse_grade(request.data.get("grade"), submission.assignment.max_marks)
        feedback = request.data.get("feedback", "") or ""
        if is_draft:
            submission.grade_draft = grade
            submission.feedback_draft = feedback
            submission.draft_saved_at = timezone.now()
            submission.save(update_fields=["grade_draft", "feedback_draft", "draft_saved_at"])
            return Response(
                {
                    "detail": "Draft feedback saved. The learner will not see it until you finalise the review.",
                    "submission": StudentAssignmentSerializer(
                        submission, context={"request": request}
                    ).data,
                }
            )
        _finalize_submission(
            request, submission, grade, feedback, bool(request.data.get("return_to_learner"))
        )
        return Response(
            {
                "detail": "Your changes have been saved.",
                "submission": StudentAssignmentSerializer(
                    submission, context={"request": request}
                ).data,
            }
        )


class TeacherMarkingBulkView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        require_roles(request.user, User.Role.TEACHER)
        ids = request.data.get("ids") or []
        action = request.data.get("action") or "grade"
        if not isinstance(ids, list) or not ids:
            raise ValidationError({"ids": ["Select at least one submission."]})
        submissions = list(
            active_submissions(assignment__teacher=request.user, pk__in=ids).select_related(
                "assignment", "learner"
            )
        )
        if len(submissions) != len({int(value) for value in ids}):
            raise ValidationError(
                {"ids": ["One or more selected submissions are not available for your account."]}
            )
        feedback = request.data.get("feedback", "") or ""
        raw_grade = request.data.get("grade")
        if action == "draft":
            for submission in submissions:
                grade = _parse_grade(
                    raw_grade if raw_grade not in (None, "") else submission.grade_draft,
                    submission.assignment.max_marks,
                )
                submission.grade_draft = grade
                submission.feedback_draft = feedback or submission.feedback_draft
                submission.draft_saved_at = timezone.now()
                submission.save(update_fields=["grade_draft", "feedback_draft", "draft_saved_at"])
            return Response(
                {"detail": f"Draft feedback saved for {len(submissions)} submission(s).", "updated_count": len(submissions)}
            )
        if action not in ("grade", "return"):
            raise ValidationError({"action": ["Choose grade, return or draft."]})
        for submission in submissions:
            grade = _parse_grade(
                raw_grade if raw_grade not in (None, "") else submission.grade,
                submission.assignment.max_marks,
            )
            _finalize_submission(
                request,
                submission,
                grade,
                feedback or submission.feedback,
                action == "return",
            )
        return Response(
            {
                "detail": f"Updated {len(submissions)} submission(s).",
                "updated_count": len(submissions),
            }
        )


class FeedbackTemplateListCreateView(generics.ListCreateAPIView):
    serializer_class = FeedbackTemplateSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return FeedbackTemplate.objects.filter(teacher=self.request.user)

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.TEACHER)
        if FeedbackTemplate.objects.filter(
            teacher=self.request.user, title__iexact=serializer.validated_data.get("title", "").strip()
        ).exists():
            raise ValidationError({"title": ["You already have a reusable comment with this title."]})
        serializer.save(teacher=self.request.user)


class FeedbackTemplateDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = FeedbackTemplateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return FeedbackTemplate.objects.filter(teacher=self.request.user)

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.TEACHER)
        title = serializer.validated_data.get("title", serializer.instance.title).strip()
        duplicate = FeedbackTemplate.objects.filter(
            teacher=self.request.user, title__iexact=title
        ).exclude(pk=serializer.instance.pk)
        if duplicate.exists():
            raise ValidationError({"title": ["You already have a reusable comment with this title."]})
        serializer.save()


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


def _learner_timeline(learner):
    events = []
    for completion in active_completions(learner=learner).select_related("activity", "activity__course")[:50]:
        events.append(
            {
                "kind": "activity",
                "kind_label": "Activity completed",
                "title": completion.activity.title,
                "detail": completion.activity.course.title,
                "status": "completed",
                "timestamp": completion.completed_at,
            }
        )
    for submission in active_submissions(learner=learner).select_related("assignment", "assignment__course"):
        timestamp = submission.reviewed_at or submission.submitted_at
        if timestamp is None:
            continue
        events.append(
            {
                "kind": "assignment",
                "kind_label": "Assignment",
                "title": submission.assignment.title,
                "detail": submission.assignment.course.title,
                "status": submission.status,
                "status_label": submission.get_status_display(),
                "feedback": submission.feedback,
                "grade": str(submission.grade) if submission.grade is not None else None,
                "max_marks": str(submission.assignment.max_marks),
                "timestamp": timestamp,
            }
        )
    for attempt in active_attempts(learner=learner).select_related("assessment", "assessment__course"):
        timestamp = attempt.marked_at or attempt.submitted_at
        if timestamp is None:
            continue
        events.append(
            {
                "kind": "assessment",
                "kind_label": "Assessment",
                "title": attempt.assessment.title,
                "detail": attempt.assessment.course.title,
                "status": attempt.status,
                "status_label": attempt.get_status_display(),
                "feedback": attempt.feedback,
                "score": str(attempt.score) if attempt.score is not None else None,
                "max_marks": str(attempt.assessment.max_marks),
                "timestamp": timestamp,
            }
        )
    for result in Result.objects.filter(learner=learner, released=True).select_related("course")[:50]:
        events.append(
            {
                "kind": "result",
                "kind_label": "Result released",
                "title": result.title,
                "detail": result.course.title if result.course else "",
                "status": "released",
                "status_label": "Released",
                "feedback": result.feedback,
                "score": str(result.score) if result.score is not None else None,
                "timestamp": result.released_at or result.created_at,
            }
        )
    events.sort(key=lambda item: item["timestamp"], reverse=True)
    for item in events:
        item["timestamp"] = item["timestamp"].isoformat()
    return events[:50]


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
            done = active_completions(learner=learner).count()
            return Response(
                {
                    "courses": courses.count(),
                    "activities_completed": done,
                    "activities_remaining": max(total - done, 0),
                }
            )
        if section == "assignments":
            submissions = active_submissions(learner=learner).select_related(
                "assignment", "assignment__course"
            )[:20]
            return Response(
                StudentAssignmentSerializer(submissions, context={"request": request}, many=True).data
            )
        if section == "results":
            results = Result.objects.filter(learner=learner, released=True)
            return Response(ResultSerializer(results, many=True).data)
        if section == "feedback":
            assignment_rows = active_submissions(learner=learner, feedback__gt="").select_related(
                "assignment"
            )[:20]
            assessment_rows = active_attempts(learner=learner, feedback__gt="").select_related(
                "assessment"
            )[:20]
            rows = [
                {"title": row.assignment.title, "kind": "Assignment", "feedback": row.feedback}
                for row in assignment_rows
            ] + [
                {"title": row.assessment.title, "kind": "Assessment", "feedback": row.feedback}
                for row in assessment_rows
            ]
            return Response(rows)
        if section == "timeline":
            return Response(_learner_timeline(learner))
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
                "teaching_assignments": TeachingAssignment.objects.filter(
                    course__institution=institution, is_active=True
                ).count(),
                "enrolments": Enrollment.objects.filter(course__institution=institution).count(),
            }
        )


class SchoolUsersView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        role = self.request.query_params.get("role")
        search = self.request.query_params.get("search", "").strip()
        users = User.objects.filter(institution=self.request.user.institution).select_related("institution")
        if role:
            users = users.filter(role=role)
        if search:
            users = users.filter(
                Q(full_name__icontains=search) | Q(email__icontains=search)
            )
        return users


class SchoolClassesView(generics.ListAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        return Course.objects.filter(institution=self.request.user.institution).select_related("subject")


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


class SchoolEnrollmentsView(generics.ListCreateAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        queryset = Enrollment.objects.filter(
            course__institution=self.request.user.institution
        ).select_related("learner", "course", "course__subject")
        status_filter = self.request.query_params.get("status")
        search = self.request.query_params.get("search", "").strip()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if search:
            queryset = queryset.filter(
                Q(learner__full_name__icontains=search) | Q(course__title__icontains=search)
            )
        return queryset.order_by("-enrolled_at")

    def _validate_institution(self, serializer):
        user = self.request.user
        institution = user.institution
        if institution is None:
            raise ValidationError({"detail": "Your account is not linked to an institution."})
        learner = serializer.validated_data.get("learner", getattr(serializer.instance, "learner", None))
        course = serializer.validated_data.get("course", getattr(serializer.instance, "course", None))
        if learner is None or learner.institution_id != institution.id or learner.role != User.Role.LEARNER:
            raise ValidationError(
                {"learner": ["Select a learner from your institution."]}
            )
        if course is None or course.institution_id != institution.id:
            raise ValidationError({"course": ["Select a class from your institution."]})

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        self._validate_institution(serializer)
        obj = serializer.save()
        log_event(
            self.request,
            self.request.user,
            "Enrolled learner in class",
            "enrolment",
            obj.pk,
            after=snapshot(obj),
        )


class SchoolEnrollmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        return Enrollment.objects.filter(
            course__institution=self.request.user.institution
        ).select_related("learner", "course")

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        institution = self.request.user.institution
        before = snapshot(serializer.instance)
        learner = serializer.validated_data.get("learner", serializer.instance.learner)
        course = serializer.validated_data.get("course", serializer.instance.course)
        if learner.institution_id != institution.id or learner.role != User.Role.LEARNER:
            raise ValidationError({"learner": ["Select a learner from your institution."]})
        if course.institution_id != institution.id:
            raise ValidationError({"course": ["Select a class from your institution."]})
        obj = serializer.save()
        log_event(
            self.request,
            self.request.user,
            "Updated enrolment",
            "enrolment",
            obj.pk,
            before=before,
            after=snapshot(obj),
        )

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        instance.delete()
        log_event(self.request, self.request.user, "Removed enrolment", "enrolment", pk, before=before)


class SchoolTeachingAssignmentsView(generics.ListCreateAPIView):
    serializer_class = TeachingAssignmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        queryset = TeachingAssignment.objects.filter(
            course__institution=self.request.user.institution
        ).select_related("teacher", "course", "assigned_by")
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(teacher__full_name__icontains=search) | Q(course__title__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        if self.request.user.institution is None:
            raise ValidationError({"detail": "Your account is not linked to an institution."})
        obj = serializer.save(assigned_by=self.request.user)
        log_event(
            self.request,
            self.request.user,
            "Assigned teacher to class",
            "teaching_assignment",
            obj.pk,
            after=snapshot(obj),
        )


class SchoolTeachingAssignmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TeachingAssignmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        return TeachingAssignment.objects.filter(
            course__institution=self.request.user.institution
        ).select_related("teacher", "course")

    def perform_update(self, serializer):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        before = snapshot(serializer.instance)
        obj = serializer.save()
        log_event(
            self.request,
            self.request.user,
            "Updated teacher assignment",
            "teaching_assignment",
            obj.pk,
            before=before,
            after=snapshot(obj),
        )

    def perform_destroy(self, instance):
        require_roles(self.request.user, User.Role.SCHOOL_ADMIN)
        before = snapshot(instance)
        pk = instance.pk
        instance.delete()
        log_event(
            self.request,
            self.request.user,
            "Removed teacher assignment",
            "teaching_assignment",
            pk,
            before=before,
        )


class SchoolLearnerProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.SCHOOL_ADMIN)
        institution = request.user.institution
        if institution is None:
            return Response({"summary": {}, "results": []})
        search = request.query_params.get("search", "").strip()
        status_filter = request.query_params.get("status", "")
        learners = User.objects.filter(institution=institution, role=User.Role.LEARNER).order_by(
            "full_name"
        )
        if search:
            learners = learners.filter(
                Q(full_name__icontains=search) | Q(email__icontains=search)
            )
        rows = []
        today = timezone.localdate()
        for learner in learners:
            enrolments = list(
                Enrollment.objects.filter(learner=learner, course__institution=institution)
                .select_related("course")
                .order_by("course__title")
            )
            courses = [item.course for item in enrolments]
            course_ids = [course.pk for course in courses]
            total_activities = Activity.objects.filter(
                course_id__in=course_ids, is_published=True
            ).count()
            completed = active_completions(
                learner=learner, activity__course_id__in=course_ids
            ).count()
            assignments = Assignment.objects.filter(
                course_id__in=course_ids, is_published=True
            )
            submissions = active_submissions(learner=learner, assignment__in=assignments)
            submitted_ids = set(
                submissions.filter(
                    status__in=[
                        StudentAssignment.Status.SUBMITTED,
                        StudentAssignment.Status.RETURNED,
                        StudentAssignment.Status.GRADED,
                    ]
                ).values_list("assignment_id", flat=True)
            )
            overdue = assignments.filter(due_date__lt=today).exclude(pk__in=submitted_ids).exists()
            assessments = Assessment.objects.filter(
                course_id__in=course_ids, is_published=True
            )
            attempts_submitted = active_attempts(
                learner=learner,
                assessment__in=assessments,
                status__in=[StudentAssessment.Status.SUBMITTED, StudentAssessment.Status.MARKED],
            ).count()
            progress = (
                round(sum(item.progress_percentage for item in enrolments) / len(enrolments))
                if enrolments
                else 0
            )
            timestamps = []
            latest_completion = (
                active_completions(learner=learner).order_by("-completed_at").values_list(
                    "completed_at", flat=True
                ).first()
            )
            latest_submission = (
                active_submissions(learner=learner).order_by("-submitted_at").values_list(
                    "submitted_at", flat=True
                ).first()
            )
            latest_attempt = (
                active_attempts(learner=learner).order_by("-submitted_at").values_list(
                    "submitted_at", flat=True
                ).first()
            )
            timestamps.extend([latest_completion, latest_submission, latest_attempt])
            timestamps = [value for value in timestamps if value]
            last_activity = max(timestamps).isoformat() if timestamps else None
            no_progress = bool(enrolments) and progress == 0
            needs_attention = bool(enrolments) and (progress < 50 or overdue or no_progress)
            row = {
                "id": learner.pk,
                "learner_name": learner.full_name,
                "email": learner.email,
                "class_count": len(courses),
                "classes": [course.title for course in courses],
                "progress": progress,
                "activities_completed": completed,
                "activities_total": total_activities,
                "assignments_submitted": len(submitted_ids),
                "assignments_total": assignments.count(),
                "assessments_submitted": attempts_submitted,
                "assessments_total": assessments.count(),
                "overdue_assignment": overdue,
                "last_activity": last_activity,
                "needs_attention": needs_attention,
                "status": "needs_attention" if needs_attention else ("no_enrolment" if not enrolments else "on_track"),
                "status_label": "Needs attention"
                if needs_attention
                else ("No class enrolment" if not enrolments else "On track"),
            }
            if status_filter and row["status"] != status_filter:
                continue
            rows.append(row)
        rows.sort(key=lambda row: (-int(row["needs_attention"]), row["learner_name"].lower()))
        return Response(
            {
                "summary": {
                    "learners": len(rows),
                    "needs_attention": sum(1 for row in rows if row["needs_attention"]),
                    "on_track": sum(1 for row in rows if row["status"] == "on_track"),
                    "no_enrolment": sum(1 for row in rows if row["status"] == "no_enrolment"),
                },
                "results": rows,
            }
        )


class LearnerCompetencyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.LEARNER)
        course_ids = learner_courses(request.user).values_list("id", flat=True)
        competencies = CurriculumCompetency.objects.filter(
            course_links__course_id__in=course_ids,
            is_active=True,
        ).distinct()
        return Response(CurriculumCompetencySerializer(competencies, many=True).data)


class LearnerAchievementView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_roles(request.user, User.Role.LEARNER)
        awards = LearnerAchievement.objects.filter(learner=request.user).select_related(
            "achievement"
        )
        return Response(LearnerAchievementSerializer(awards, many=True).data)


class CalendarEventView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        institution = request.user.institution
        if institution is None:
            return Response([])
        role_audience = {
            User.Role.LEARNER: CalendarEvent.Audience.LEARNERS,
            User.Role.TEACHER: CalendarEvent.Audience.TEACHERS,
            User.Role.PARENT: CalendarEvent.Audience.PARENTS,
            User.Role.SCHOOL_ADMIN: CalendarEvent.Audience.STAFF,
        }.get(request.user.role)
        events = CalendarEvent.objects.filter(institution=institution).filter(
            Q(audience=CalendarEvent.Audience.ALL) | Q(audience=role_audience)
        ).select_related("course")
        return Response(CalendarEventSerializer(events, many=True).data)


class DiscussionView(generics.ListCreateAPIView):
    serializer_class = DiscussionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        course_ids = []
        if self.request.user.role == User.Role.LEARNER:
            course_ids = learner_courses(self.request.user).values_list("id", flat=True)
        elif self.request.user.role == User.Role.TEACHER:
            course_ids = teacher_courses(self.request.user).values_list("id", flat=True)
        course_id = self.request.query_params.get("course")
        queryset = Discussion.objects.filter(course_id__in=course_ids).select_related(
            "course", "author"
        ).prefetch_related("posts", "posts__author")
        if course_id and str(course_id).isdigit():
            queryset = queryset.filter(course_id=int(course_id))
        return queryset

    def perform_create(self, serializer):
        course = serializer.validated_data["course"]
        allowed = (
            course.id in learner_courses(self.request.user).values_list("id", flat=True)
            if self.request.user.role == User.Role.LEARNER
            else course.id in teacher_courses(self.request.user).values_list("id", flat=True)
        )
        if not allowed:
            raise PermissionDenied(PERMISSION_MESSAGE)
        serializer.save(author=self.request.user)


class DiscussionPostView(generics.CreateAPIView):
    serializer_class = DiscussionPostSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        discussion = Discussion.objects.select_related("course").get(
            pk=serializer.validated_data["discussion"].pk
        )
        if discussion.is_locked:
            raise PermissionDenied("This discussion is locked.")
        course = discussion.course
        allowed = (
            course.id in learner_courses(self.request.user).values_list("id", flat=True)
            if self.request.user.role == User.Role.LEARNER
            else course.id in teacher_courses(self.request.user).values_list("id", flat=True)
        )
        if not allowed:
            raise PermissionDenied(PERMISSION_MESSAGE)
        serializer.save(author=self.request.user)


class TeacherRubricView(generics.ListCreateAPIView):
    serializer_class = RubricSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        require_roles(self.request.user, User.Role.TEACHER)
        return Rubric.objects.filter(teacher=self.request.user).prefetch_related("criteria")

    def perform_create(self, serializer):
        require_roles(self.request.user, User.Role.TEACHER)
        serializer.save(teacher=self.request.user)


# Global search, saved filters and admin views live in dedicated modules.
from .search_views import (  # noqa: E402
    GlobalSearchView,
    RecentItemClearView,
    RecentItemRecordView,
    SavedFilterDetailView,
    SavedFilterListCreateView,
)
from .admin_views import *  # noqa: E402,F401,F403

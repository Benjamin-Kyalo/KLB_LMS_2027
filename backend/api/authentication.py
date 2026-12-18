"""Database-backed session token authentication.

Each sign-in creates a UserSession row. Only the random token is returned to the
browser; the API resolves it to an active, non-expired, non-revoked session.
"""

from datetime import timedelta

from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from users.models import UserSession


class AccountSessionAuthentication(BaseAuthentication):
    keyword = "Token"

    def authenticate(self, request):
        auth = get_authorization_header(request).split()
        if not auth or auth[0].lower() != self.keyword.lower().encode():
            return None
        if len(auth) != 2:
            raise AuthenticationFailed("Your sign-in details are not valid. Sign in again.")

        try:
            key = auth[1].decode("utf-8")
        except UnicodeError:
            raise AuthenticationFailed("Your sign-in details are not valid. Sign in again.")

        now = timezone.now()
        session = (
            UserSession.objects.select_related("user")
            .filter(key=key, revoked_at__isnull=True, expires_at__gt=now)
            .first()
        )
        if session is None:
            raise AuthenticationFailed(
                "Your session has expired or was signed out. Sign in again to continue."
            )
        if not session.user.is_active:
            raise AuthenticationFailed(
                "This account is not active. Contact your school or institution administrator."
            )

        if session.last_seen_at < now - timedelta(minutes=2):
            UserSession.objects.filter(pk=session.pk).update(last_seen_at=now)
            session.last_seen_at = now

        return (session.user, session)

    def authenticate_header(self, request):
        return self.keyword

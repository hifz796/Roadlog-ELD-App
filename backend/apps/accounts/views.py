from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .permissions import IsAdmin
from .serializers import (
    SignupSerializer,
    UserSerializer,
    RoleTokenObtainPairSerializer,
    build_token_pair_for_user,
)
from .models import DriverProfile

User = get_user_model()


class SignupView(generics.CreateAPIView):
    """Public endpoint. Only creates driver accounts (see SignupSerializer.validate_role)."""

    queryset = User.objects.all()
    serializer_class = SignupSerializer
    permission_classes = [permissions.AllowAny]


class LoginView(TokenObtainPairView):
    """Issues JWT access/refresh tokens embedding the user's role, for both
    driver and admin logins."""

    serializer_class = RoleTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]


class GoogleLoginView(APIView):
    """
    POST {"credential": "<Google ID token from Google Identity Services>"}

    Verifies the token with Google, then gets-or-creates a driver account
    for that email (Google already verified the email is real and owned by
    the signer, so no separate email-verification flow is needed here).
    Existing password-based accounts with a matching email are logged into
    directly rather than duplicated.
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        credential = request.data.get("credential")
        if not credential:
            return Response({"error": {"code": "missing_credential", "message": "Missing Google credential."}}, status=400)

        from django.conf import settings
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token as google_id_token

        if not settings.GOOGLE_OAUTH_CLIENT_ID:
            return Response(
                {"error": {"code": "google_oauth_not_configured", "message": "Google sign-in is not configured on this server."}},
                status=500,
            )

        try:
            payload = google_id_token.verify_oauth2_token(
                credential, google_requests.Request(), settings.GOOGLE_OAUTH_CLIENT_ID
            )
        except ValueError:
            return Response({"error": {"code": "invalid_google_token", "message": "Invalid or expired Google credential."}}, status=401)

        if not payload.get("email_verified", False):
            return Response({"error": {"code": "google_email_unverified", "message": "Google account email is not verified."}}, status=401)

        email = payload["email"]
        user = User.objects.filter(email=email).first()

        if not user:
            base_username = email.split("@")[0][:140]
            username = base_username
            suffix = 1
            while User.objects.filter(username=username).exists():
                suffix += 1
                username = f"{base_username}{suffix}"

            user = User(
                username=username,
                email=email,
                first_name=payload.get("given_name", "")[:150],
                last_name=payload.get("family_name", "")[:150],
                role=User.Role.DRIVER,
            )
            user.set_unusable_password()
            user.save()
            DriverProfile.objects.create(user=user)

        return Response(build_token_pair_for_user(user), status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class AdminDriverListView(generics.ListAPIView):
    """Admin-only: list every driver in the system (for the admin panel)."""

    serializer_class = UserSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        return User.objects.filter(role=User.Role.DRIVER).select_related("driver_profile")

from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .permissions import IsAdmin
from .serializers import SignupSerializer, UserSerializer, RoleTokenObtainPairSerializer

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

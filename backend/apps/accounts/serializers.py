from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import DriverProfile

User = get_user_model()


class DriverProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = DriverProfile
        fields = [
            "license_number",
            "carrier_name",
            "main_office_address",
            "home_terminal_address",
            "truck_number",
            "trailer_number",
            "cycle_rule",
        ]


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    role = serializers.ChoiceField(choices=User.Role.choices, default=User.Role.DRIVER)
    profile = DriverProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "first_name", "last_name", "role", "profile"]

    def validate_role(self, value):
        # Only allow self-signup as a driver; admins are provisioned separately
        # (e.g. via Django admin or a seed script) to prevent privilege escalation.
        if value == User.Role.ADMIN:
            raise serializers.ValidationError("Admin accounts cannot be self-registered.")
        return value

    def create(self, validated_data):
        profile_data = validated_data.pop("profile", {})
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        if user.role == User.Role.DRIVER:
            DriverProfile.objects.create(user=user, **profile_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    profile = DriverProfileSerializer(source="driver_profile", read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "role", "profile"]


class RoleTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Adds role/user info directly into the JWT + login response."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["username"] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data


def build_token_pair_for_user(user):
    """Same token shape as password login, used for Google sign-in too."""
    from rest_framework_simplejwt.tokens import RefreshToken

    refresh = RoleTokenObtainPairSerializer.get_token(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": UserSerializer(user).data,
    }

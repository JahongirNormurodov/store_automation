import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["id", "phone_number", "password", "password2", "role"]
        read_only_fields = ["id", "role"]
        extra_kwargs = {"phone_number": {"validators": []}}  # o'zimiz tekshiramiz

    def validate_phone_number(self, value):
        digits = re.sub(r"\D", "", value)
        if len(digits) == 9:
            digits = "998" + digits
        if not re.fullmatch(r"998\d{9}", digits):
            raise serializers.ValidationError("Invalid phone number.")
        phone = "+" + digits

        if User.objects.filter(phone_number=phone).exists():
            raise serializers.ValidationError("This phone number already exist !.")
        return phone
    
    ### bir password ikkinchi password bilan tengmi
    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords are not match."})
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as e:
            raise serializers.ValidationError({"password": list(e.messages)})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "phone_number", "role", "date_joined"]
        read_only_fields = ["id", "phone_number", "role", "date_joined"]


class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        return token
    
    def validate(self, attrs):
        data = super().validate(attrs)
        # Token bilan birga user ma'lumotlarini ham qaytarish:
        data["role"] = self.user.role
        data["user_id"] = self.user.id
        data["phone_number"] = self.user.phone_number
        return data


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate_refresh(self, value):
        try:
            self.token = RefreshToken(value)
        except TokenError:
            raise serializers.ValidationError("Token yaroqsiz yoki muddati tugagan.")
        return value

    def save(self, **kwargs):
        self.token.blacklist()
        
        



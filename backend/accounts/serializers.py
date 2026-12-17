from rest_framework import serializers

from .models import User


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "display_name", "is_staff")
        read_only_fields = ("id", "email", "is_staff")


class AccessTokenSerializer(serializers.Serializer):
    """ログインとリフレッシュの応答。リフレッシュトークンは Cookie で返す。"""

    access = serializers.CharField()
    user = MeSerializer()

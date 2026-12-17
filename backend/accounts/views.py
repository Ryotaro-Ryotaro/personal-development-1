from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import (
    AccessTokenSerializer,
    ChangePasswordSerializer,
    DeleteAccountSerializer,
    LoginSerializer,
    MeSerializer,
    PasswordResetRequestSerializer,
    SetPasswordFromLinkSerializer,
)
from .services import (
    change_password,
    delete_account,
    send_password_reset,
    set_password_from_link,
)
from .tokens import delete_refresh_cookie, issue_tokens, set_refresh_cookie

LOGIN_FAILED = "メールアドレスかパスワードが違います。"
SESSION_EXPIRED = "ログインの有効期限が切れました。もう一度ログインしてください。"


class LoginView(APIView):
    """メールアドレスとパスワードでログインする。"""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=LoginSerializer, responses=AccessTokenSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            email=serializer.validated_data["email"].strip().lower(),
            password=serializer.validated_data["password"],
        )
        # アカウントがないのか、パスワードが違うのか、停止中なのかは区別しない
        if user is None:
            return Response({"detail": LOGIN_FAILED}, status=status.HTTP_400_BAD_REQUEST)

        access, refresh = issue_tokens(user)
        update_last_login(None, user)
        response = Response({"access": access, "user": MeSerializer(user).data})
        set_refresh_cookie(response, refresh)
        return response


class RefreshView(APIView):
    """Cookie のリフレッシュトークンで、新しいアクセストークンを出す。"""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=None, responses=AccessTokenSerializer)
    def post(self, request):
        raw = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        user = None
        if raw:
            try:
                old = RefreshToken(raw)
                user = User.objects.filter(pk=old.payload.get("user_id"), is_active=True).first()
                if user is not None:
                    # 使ったリフレッシュトークンは使えなくし、新しいものを出す
                    old.blacklist()
            except TokenError:
                user = None

        if user is None:
            response = Response({"detail": SESSION_EXPIRED}, status=status.HTTP_401_UNAUTHORIZED)
            delete_refresh_cookie(response)
            return response

        access, refresh = issue_tokens(user)
        response = Response({"access": access, "user": MeSerializer(user).data})
        set_refresh_cookie(response, refresh)
        return response


class LogoutView(APIView):
    """リフレッシュトークンを使えなくし、Cookie を消す。"""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        raw = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if raw:
            try:
                RefreshToken(raw).blacklist()
            except TokenError:
                pass
        response = Response(status=status.HTTP_204_NO_CONTENT)
        delete_refresh_cookie(response)
        return response


class MeView(APIView):
    """自分の情報と、表示名の変更。"""

    @extend_schema(responses=MeSerializer)
    def get(self, request):
        return Response(MeSerializer(request.user).data)

    @extend_schema(request=MeSerializer, responses=MeSerializer)
    def patch(self, request):
        serializer = MeSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class ChangePasswordView(APIView):
    """今のパスワードを確かめてから変える。この端末はログインしたままにする。"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=ChangePasswordSerializer, responses=AccessTokenSerializer)
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            change_password(
                request.user,
                serializer.validated_data["current_password"],
                serializer.validated_data["new_password"],
            )
        except DjangoValidationError as error:
            field = (
                "current_password"
                if getattr(error, "code", None) == "wrong_password"
                else "new_password"
            )
            return Response({field: error.messages}, status=status.HTTP_400_BAD_REQUEST)

        # ほかの端末のログインは切れたので、この端末には新しいトークンを出す
        access, refresh = issue_tokens(request.user)
        response = Response({"access": access, "user": MeSerializer(request.user).data})
        set_refresh_cookie(response, refresh)
        return response


class DeleteAccountView(APIView):
    """パスワードを入れ直して、自分のアカウントを削除する。"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=DeleteAccountSerializer, responses={204: None})
    def post(self, request):
        serializer = DeleteAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["password"]):
            return Response(
                {"password": ["パスワードが違います。"]}, status=status.HTTP_400_BAD_REQUEST
            )
        delete_account(request.user)
        response = Response(status=status.HTTP_204_NO_CONTENT)
        delete_refresh_cookie(response)
        return response


class _SetPasswordFromLinkView(APIView):
    """招待と再設定のリンクの uid と token で、新しいパスワードを設定する。"""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    @extend_schema(request=SetPasswordFromLinkSerializer, responses={204: None})
    def post(self, request):
        serializer = SetPasswordFromLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            set_password_from_link(data["uid"], data["token"], data["new_password"])
        except DjangoValidationError as error:
            if getattr(error, "code", None) == "invalid_link":
                return Response(
                    {"detail": error.messages[0], "code": "invalid_link"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response({"new_password": error.messages}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)


class InvitationAcceptView(_SetPasswordFromLinkView):
    """招待メールのリンクから、初めてのパスワードを設定する。"""


class PasswordResetConfirmView(_SetPasswordFromLinkView):
    """再設定メールのリンクから、新しいパスワードを設定する。"""


class PasswordResetRequestView(APIView):
    """再設定のメールを送る。アカウントがあってもなくても同じ応答を返す。"""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    @extend_schema(request=PasswordResetRequestSerializer, responses={204: None})
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        send_password_reset(serializer.validated_data["email"])
        return Response(status=status.HTTP_204_NO_CONTENT)

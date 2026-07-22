from django.contrib.auth import logout
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.generics import CreateAPIView, GenericAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from relink_backend.users.models import User
from relink_backend.users.serializers import (
    UserChangePasswordSerializer,
    UserLoginSerializer,
    UserMeSerializer,
    UserRegisterSerializer,
)


class UserRegisterAPIView(CreateAPIView):
    serializer_class = UserRegisterSerializer
    permission_classes = (AllowAny,)

    def post(self, request, *args, **kwargs):
        if User.objects.filter(email=request.data["email"]).exists():
            return Response(
                data={"message": "User already exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(data={"message": "User created"}, status=status.HTTP_201_CREATED)


class UserLoginAPIView(CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserLoginSerializer
    permission_classes = (AllowAny,)

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            data = {"message": "Enter a valid email address."}
            return Response(data=data, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(email=request.data["email"])
            if user.check_password(request.data["password"]):
                token, created = Token.objects.get_or_create(user=user)
                return Response(data={"token": token.key}, status=status.HTTP_200_OK)
            return Response(
                data={"message": "Incorrect password."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except User.DoesNotExist:
            return Response(
                data={"message": "Incorrect email."},
                status=status.HTTP_404_NOT_FOUND,
            )


class UserLogoutAPIView(RetrieveAPIView):
    def get(self, request, *args, **kwargs):
        request.user.auth_token.delete()
        logout(request)
        return Response(data={"message": "User logout successful."}, status=status.HTTP_200_OK)


class UserChangePasswordAPIView(GenericAPIView):
    serializer_class = UserChangePasswordSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        user = request.user
        if serializer.is_valid():
            if not user.check_password(serializer.data.get("current_password")):
                return Response({"message": ["Current password is wrong!"]}, status=status.HTTP_400_BAD_REQUEST)
            user.password = serializer.data.get("new_password")
            user.save()
            return Response({"message": "Password updated successfully"}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserMeAPIView(APIView):
    def get(self, request, *args, **kwargs):
        user = self.request.user
        serializer = UserMeSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)

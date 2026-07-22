from django.urls import path

from relink_backend.users import views

app_name = "users"

urlpatterns = [
    path("users/register/", views.UserRegisterAPIView.as_view(), name="user-register"),
    path("users/login/", views.UserLoginAPIView.as_view(), name="user-login"),
    path("users/logout/", views.UserLogoutAPIView.as_view(), name="user-logout"),
    path("users/password/change/", views.UserChangePasswordAPIView.as_view(), name="user-change-password"),
    path("users/me/", views.UserMeAPIView.as_view(), name="user-me"),
]

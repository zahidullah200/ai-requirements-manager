from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("projects", views.ProjectViewSet, basename="project")
router.register(
    r"projects/(?P<project_pk>\d+)/members", views.MemberViewSet, basename="project-member"
)
router.register(
    r"projects/(?P<project_pk>\d+)/versions", views.VersionViewSet, basename="project-version"
)
router.register("requirements", views.RequirementViewSet, basename="requirement")
router.register(
    r"requirements/(?P<requirement_pk>\d+)/comments",
    views.CommentViewSet,
    basename="requirement-comment",
)

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
    path("auth/me/", views.CurrentUserView.as_view(), name="current-user"),
    path("projects/<int:project_pk>/design/", views.DesignView.as_view(), name="project-design"),
    *router.urls,
]

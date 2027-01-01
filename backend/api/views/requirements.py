from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated

from api.filters import RequirementFilter
from api.models import Activity, Comment, Project, Requirement, Role
from api.permissions import ProjectRolePermission
from api.serializers import CommentSerializer, RequirementSerializer
from api.services import history

TRACKED_FIELDS = ["code", "title", "priority", "depends_on", "status"]


class RequirementViewSet(viewsets.ModelViewSet):
    """Filter with `project`, `kind`, `status` and `priority`, or `search` code and text."""

    queryset = Requirement.objects.none()
    serializer_class = RequirementSerializer
    permission_classes = [IsAuthenticated, ProjectRolePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = RequirementFilter
    search_fields = ["code", "title"]
    ordering_fields = ["id", "code", "created_at", "updated_at"]
    ordering = ["id"]

    def get_queryset(self):
        return (
            Requirement.objects.filter(project__in=Project.objects.visible_to(self.request.user))
            .select_related("project")
            .prefetch_related("depends_on")
            .annotate(comment_count=Count("comments"))
        )

    @transaction.atomic
    def perform_create(self, serializer):
        item = serializer.save()
        self.record(item, Activity.Action.REQUIREMENT_ADDED)

    @transaction.atomic
    def perform_update(self, serializer):
        before = history.snapshot(serializer.instance, TRACKED_FIELDS)
        item = serializer.save()
        self.record(
            item,
            Activity.Action.REQUIREMENT_UPDATED,
            before=before,
            after=history.snapshot(item, TRACKED_FIELDS),
        )

    @transaction.atomic
    def perform_destroy(self, item):
        self.record(item, Activity.Action.REQUIREMENT_DELETED)
        item.delete()

    def record(self, item, action, **changes):
        history.record(item.project, self.request.user, action, target=item.code, **changes)


class CommentViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Comments on one requirement. Everyone on the team, viewers included, can take part."""

    queryset = Comment.objects.none()
    serializer_class = CommentSerializer

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.requirement = get_object_or_404(
            Requirement.objects.select_related("project"),
            pk=kwargs["requirement_pk"],
            project__in=Project.objects.visible_to(request.user),
        )

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return self.requirement.comments.select_related("author")

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(requirement=self.requirement, author=self.request.user)
        history.record(
            self.requirement.project,
            self.request.user,
            Activity.Action.COMMENTED,
            target=self.requirement.code,
        )

    def perform_destroy(self, comment):
        user = self.request.user
        if comment.author != user and self.requirement.project.role_for(user) != Role.OWNER:
            raise PermissionDenied("You can only delete your own comments.")
        comment.delete()

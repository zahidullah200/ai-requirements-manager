from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from api.models import Activity, Project, ProjectMember, ProjectVersion, Requirement, Role
from api.permissions import ProjectRolePermission
from api.serializers import (
    ActivitySerializer,
    BulkStatusSerializer,
    ComparisonSerializer,
    GenerateProjectSerializer,
    MemberSerializer,
    ProjectDetailSerializer,
    ProjectSerializer,
    QualityReportSerializer,
    RequirementSerializer,
    VersionDetailSerializer,
    VersionSerializer,
)
from api.services import history
from api.services.documents import add_requirements
from api.services.exports import requirements_csv
from api.services.quality import check_project
from api.services.srs_generator import GenerationError, GeneratorNotConfigured, generate_document
from api.services.versions import compare, save_version, take_snapshot

DOCUMENT_FIELDS = ["name", "brief", "introduction", "overview"]


class ActivityPagination(PageNumberPagination):
    page_size = 20


class ProjectViewSet(viewsets.ModelViewSet):
    """Projects the signed-in user owns or was invited to. Any other project returns 404."""

    queryset = Project.objects.none()
    permission_classes = [IsAuthenticated, ProjectRolePermission]
    throttle_scope = None

    def get_queryset(self):
        queryset = (
            Project.objects.visible_to(self.request.user)
            .select_related("owner")
            .annotate(
                requirement_count=Count("requirements"),
                accepted_count=Count("requirements", filter=Q(requirements__status="accepted")),
                rejected_count=Count("requirements", filter=Q(requirements__status="rejected")),
            )
            # Django ignores Meta.ordering on queries that count with GROUP BY.
            .order_by(*Project._meta.ordering)
        )
        if self.action == "retrieve":
            requirements = Requirement.objects.annotate(comment_count=Count("comments"))
            requirements = requirements.prefetch_related("depends_on")
            queryset = queryset.prefetch_related(
                Prefetch("requirements", queryset=requirements.order_by("id"))
            )
        return queryset

    def get_serializer_class(self):
        return ProjectDetailSerializer if self.action == "retrieve" else ProjectSerializer

    def created_response(self, project):
        """Load the project again so the answer has its role and counts."""
        project = self.get_queryset().get(pk=project.pk)
        return Response(ProjectSerializer(project).data, status=status.HTTP_201_CREATED)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Create an empty project."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save(owner=request.user)
        history.record(project, request.user, Activity.Action.PROJECT_CREATED)
        return self.created_response(project)

    @transaction.atomic
    def perform_update(self, serializer):
        before = history.snapshot(serializer.instance, DOCUMENT_FIELDS)
        project = serializer.save()
        history.record(
            project,
            self.request.user,
            Activity.Action.PROJECT_UPDATED,
            before=before,
            after=history.snapshot(project, DOCUMENT_FIELDS),
        )

    @extend_schema(request=GenerateProjectSerializer, responses={201: ProjectSerializer})
    @action(
        detail=False,
        methods=["post"],
        throttle_classes=[ScopedRateThrottle],
        throttle_scope="generate",
    )
    def generate(self, request):
        """Create a project and let the AI write its requirements."""
        serializer = GenerateProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name, brief = serializer.validated_data["name"], serializer.validated_data["brief"]

        try:
            document, is_sample = generate_document(name, brief)
        except GeneratorNotConfigured as error:
            return Response({"detail": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except GenerationError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)

        # All or nothing: a failure never leaves a half-saved project behind.
        with transaction.atomic():
            project = Project.objects.create(
                owner=request.user,
                name=name,
                brief=brief,
                introduction=document.introduction,
                overview=document.overview,
                is_sample=is_sample,
            )
            add_requirements(project, document)
            history.record(project, request.user, Activity.Action.PROJECT_CREATED)
        return self.created_response(project)

    @extend_schema(
        request=BulkStatusSerializer, responses=RequirementSerializer(many=True), filters=False
    )
    @action(detail=True, methods=["post"], url_path="bulk-status", pagination_class=None)
    @transaction.atomic
    def bulk_status(self, request, pk=None):
        """Accept, reject or reset several requirements at once."""
        project = self.get_object()
        serializer = BulkStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids, new_status = serializer.validated_data["ids"], serializer.validated_data["status"]

        to_change = list(project.requirements.filter(pk__in=ids).exclude(status=new_status))
        for requirement in to_change:
            requirement.status = new_status
            requirement.save(update_fields=["status", "updated_at"])
        if to_change:
            codes = ", ".join(item.code for item in to_change)
            Activity.objects.create(
                project=project,
                actor=request.user,
                action=Activity.Action.REQUIREMENTS_REVIEWED,
                target=codes if len(codes) < 80 else f"{len(to_change)} requirements",
                changes={"status": [None, new_status]},
            )
        changed = Requirement.objects.filter(pk__in=[item.pk for item in to_change])
        changed = changed.annotate(comment_count=Count("comments")).order_by("id")
        changed = changed.prefetch_related("depends_on")
        return Response(RequirementSerializer(changed, many=True).data)

    @extend_schema(responses=QualityReportSerializer)
    @action(detail=True)
    def quality(self, request, pk=None):
        """Check the wording and the dependencies of the requirements."""
        return Response(
            check_project(self.get_object().requirements.prefetch_related("depends_on"))
        )

    @extend_schema(responses=ActivitySerializer(many=True))
    @action(detail=True, pagination_class=ActivityPagination)
    def activity(self, request, pk=None):
        """The project's history, newest first."""
        page = self.paginate_queryset(self.get_object().activities.select_related("actor"))
        return self.get_paginated_response(ActivitySerializer(page, many=True).data)

    @extend_schema(
        parameters=[OpenApiParameter("status", enum=Requirement.Status.values)],
        responses={(200, "text/csv"): OpenApiTypes.STR},
    )
    @action(detail=True)
    def export(self, request, pk=None):
        """Download the requirements as a CSV file."""
        project = self.get_object()
        requirements = project.requirements.prefetch_related("depends_on")
        if request.query_params.get("status"):
            requirements = requirements.filter(status=request.query_params["status"])
        name = slugify(project.name) or "project"
        return HttpResponse(
            requirements_csv(requirements),
            content_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{name}-requirements.csv"'},
        )


class InsideProjectMixin:
    """Loads `self.project` from the URL, or answers 404 when the user has no access to it."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.project = get_object_or_404(
            Project.objects.visible_to(request.user), pk=kwargs["project_pk"]
        )


class MemberViewSet(
    InsideProjectMixin,
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """The team of one project. Everyone on it can look; only the owner can change it."""

    queryset = ProjectMember.objects.none()
    serializer_class = MemberSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        # Members may remove themselves, which is checked in perform_destroy.
        if request.method in {"POST", "PATCH"} and self.project.role != Role.OWNER:
            raise PermissionDenied("Only the owner can change the team.")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return self.project.members.select_related("user")

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "project": getattr(self, "project", None)}

    @transaction.atomic
    def perform_create(self, serializer):
        member = serializer.save(project=self.project)
        history.record(
            self.project,
            self.request.user,
            Activity.Action.MEMBER_ADDED,
            target=f"{member.user.username} ({member.role})",
        )

    @transaction.atomic
    def perform_update(self, serializer):
        before = history.snapshot(serializer.instance, ["role"])
        member = serializer.save()
        history.record(
            self.project,
            self.request.user,
            Activity.Action.MEMBER_UPDATED,
            target=member.user.username,
            before=before,
            after=history.snapshot(member, ["role"]),
        )

    @transaction.atomic
    def perform_destroy(self, member):
        if self.project.role != Role.OWNER and member.user != self.request.user:
            raise PermissionDenied("Only the owner can change the team.")
        history.record(
            self.project,
            self.request.user,
            Activity.Action.MEMBER_REMOVED,
            target=member.user.username,
        )
        member.delete()


class VersionViewSet(
    InsideProjectMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Saved versions of a project. They can be added and read, but not changed or deleted."""

    queryset = ProjectVersion.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return self.project.versions.select_related("created_by")

    def get_serializer_class(self):
        return VersionDetailSerializer if self.action == "retrieve" else VersionSerializer

    def perform_create(self, serializer):
        if self.project.role == Role.VIEWER:
            raise PermissionDenied("Your role does not allow changes to this project.")
        note = serializer.validated_data.get("note", "")
        serializer.instance = save_version(self.project, self.request.user, note)

    @extend_schema(responses=ComparisonSerializer)
    @action(detail=True)
    def compare(self, request, project_pk=None, pk=None):
        """What changed in the project since this version."""
        return Response(compare(self.get_object().snapshot, take_snapshot(self.project)))

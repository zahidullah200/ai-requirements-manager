from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from api.models import Activity, Role, SystemDesign
from api.serializers import DesignSerializer, TablesSerializer
from api.services import history
from api.services.design import (
    active_requirements,
    clean_tables,
    fingerprint,
    generate_design,
    uncovered_codes,
)
from api.services.design_code import to_django, to_sql

from .ai import ask_ai
from .projects import InsideProjectMixin


class DesignView(InsideProjectMixin, APIView):
    """The proposed system: actors, use cases, components, main flow and database tables."""

    throttle_scope = "generate"

    def get_throttles(self):
        # Only creating a design costs an AI request.
        return [ScopedRateThrottle()] if self.request.method == "POST" else super().get_throttles()

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.method not in SAFE_METHODS and self.project.role == Role.VIEWER:
            raise PermissionDenied("Your role does not allow changes to this project.")

    @extend_schema(responses=DesignSerializer)
    def get(self, request, project_pk):
        return self.respond(SystemDesign.objects.filter(project=self.project).first())

    @extend_schema(request=None, responses=DesignSerializer)
    def post(self, request, project_pk):
        """Analyse the requirements and create the design, replacing an earlier one."""
        requirements = active_requirements(self.project)
        if not requirements:
            raise ValidationError({"detail": "Add requirements before you create a design."})
        content, is_sample = ask_ai(generate_design, self.project)
        with transaction.atomic():
            design, _ = SystemDesign.objects.update_or_create(
                project=self.project,
                defaults={
                    "content": content,
                    "is_sample": is_sample,
                    # From before the AI request, so a change during it counts as newer.
                    "source": fingerprint(requirements),
                    "created_at": timezone.now(),
                },
            )
            history.record(self.project, request.user, Activity.Action.DESIGN_CREATED)
        return self.respond(design)

    @extend_schema(request=TablesSerializer, responses=DesignSerializer)
    @transaction.atomic
    def patch(self, request, project_pk):
        """Replace the tables. The diagram, SQL and Django models follow from them."""
        design = SystemDesign.objects.select_for_update().filter(project=self.project).first()
        if design is None:
            raise NotFound("This project has no design yet.")
        serializer = TablesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        before = {table["name"]: table for table in design.content["tables"]}
        design.content["tables"] = clean_tables(serializer.validated_data["tables"])
        design.save()
        after = {table["name"]: table for table in design.content["tables"]}
        changed = [name for name in {**before, **after} if before.get(name) != after.get(name)]
        if changed:
            history.record(
                self.project,
                request.user,
                Activity.Action.DESIGN_UPDATED,
                target=", ".join(changed),
            )
        return self.respond(design)

    def respond(self, design):
        if design is None:
            return Response(dict.fromkeys(DesignSerializer().fields))
        requirements = active_requirements(self.project)
        tables = design.content["tables"]
        data = {
            "content": design.content,
            "is_sample": design.is_sample,
            "is_outdated": design.source != fingerprint(requirements),
            "uncovered": uncovered_codes(design.content, requirements),
            "sql": to_sql(tables),
            "django_models": to_django(tables),
            "created_at": design.created_at,
        }
        return Response(DesignSerializer(data).data)

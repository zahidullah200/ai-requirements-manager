import django_filters

from .models import Requirement


class RequirementFilter(django_filters.FilterSet):
    # A plain number, so the answer never reveals which projects exist.
    project = django_filters.NumberFilter(field_name="project_id")

    class Meta:
        model = Requirement
        fields = ["project", "kind", "status", "priority"]

"""Link requirements to the ones they depend on, and add saved versions."""

import re

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

CODE = re.compile(r"\b(?:FR|NFR)-\d+\b", re.I)


def link_requirements(apps, schema_editor):
    """Replace text such as "FR-01, FR-02" with links. Codes that do not exist have no link."""
    Requirement = apps.get_model("api", "Requirement")
    for item in Requirement.objects.exclude(dependency="").iterator():
        codes = {code.upper() for code in CODE.findall(item.dependency)} - {item.code.upper()}
        same_project = Requirement.objects.filter(project_id=item.project_id)
        item.depends_on.set([other for other in same_project if other.code.upper() in codes])


def write_codes(apps, schema_editor):
    """Undo link_requirements when the migration is rolled back."""
    Requirement = apps.get_model("api", "Requirement")
    for item in Requirement.objects.exclude(depends_on=None).distinct():
        codes = item.depends_on.order_by("code").values_list("code", flat=True)
        item.dependency = ", ".join(codes)[:255]
        item.save(update_fields=["dependency"])


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0005_teams_comments_and_history"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="requirement",
            name="depends_on",
            field=models.ManyToManyField(
                blank=True, related_name="dependents", to="api.requirement"
            ),
        ),
        migrations.RunPython(link_requirements, write_codes),
        migrations.RemoveField(
            model_name="requirement",
            name="dependency",
        ),
        migrations.AlterField(
            model_name="activity",
            name="action",
            field=models.CharField(
                choices=[
                    ("project_created", "created the project"),
                    ("project_updated", "edited the document"),
                    ("requirement_added", "added"),
                    ("requirement_updated", "changed"),
                    ("requirement_deleted", "deleted"),
                    ("requirements_reviewed", "reviewed"),
                    ("commented", "commented on"),
                    ("version_saved", "saved"),
                    ("member_added", "added to the team"),
                    ("member_updated", "changed the role of"),
                    ("member_removed", "removed from the team"),
                ],
                max_length=30,
            ),
        ),
        migrations.CreateModel(
            name="ProjectVersion",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("number", models.PositiveIntegerField()),
                ("note", models.CharField(blank=True, max_length=255)),
                (
                    "snapshot",
                    models.JSONField(help_text="Built by services.versions.take_snapshot."),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "project",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="versions",
                        to="api.project",
                    ),
                ),
            ],
            options={
                "ordering": ["-number"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("project", "number"), name="unique_version_number"
                    )
                ],
            },
        ),
    ]

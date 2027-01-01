"""Add teams, comments and history, and keep both requirement types in one table."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def copy_requirements(apps, schema_editor):
    Requirement = apps.get_model("api", "Requirement")
    for model_name, kind, prefix in (
        ("FunctionalRequirement", "functional", "FR"),
        ("NonFunctionalRequirement", "non_functional", "NFR"),
    ):
        for old in apps.get_model("api", model_name).objects.order_by("id").iterator():
            taken = Requirement.objects.filter(project_id=old.project_id)
            code = old.code
            number = 1
            # Codes must now be unique, so blank and repeated ones get a free number.
            while not code or taken.filter(code__iexact=code).exists():
                code = f"{prefix}-{number:02d}"
                number += 1
            Requirement.objects.create(
                project_id=old.project_id,
                kind=kind,
                code=code,
                title=old.title,
                priority=old.priority,
                dependency="" if old.dependency == "-" else old.dependency,
                status=old.status,
                created_at=old.created_at,
                updated_at=old.updated_at,
            )


def split_requirements(apps, schema_editor):
    """Undo copy_requirements when the migration is rolled back."""
    fields = ["project_id", "code", "title", "priority", "dependency", "status"]
    for item in apps.get_model("api", "Requirement").objects.order_by("id").iterator():
        name = "FunctionalRequirement" if item.kind == "functional" else "NonFunctionalRequirement"
        apps.get_model("api", name).objects.create(
            **{field: getattr(item, field) for field in fields}
        )


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0004_accounts_and_cleaner_fields"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Activity",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "action",
                    models.CharField(
                        choices=[
                            ("project_created", "created the project"),
                            ("project_updated", "edited the document"),
                            ("requirement_added", "added"),
                            ("requirement_updated", "changed"),
                            ("requirement_deleted", "deleted"),
                            ("requirements_reviewed", "reviewed"),
                            ("commented", "commented on"),
                            ("member_added", "added to the team"),
                            ("member_updated", "changed the role of"),
                            ("member_removed", "removed from the team"),
                        ],
                        max_length=30,
                    ),
                ),
                ("target", models.CharField(blank=True, max_length=255)),
                ("changes", models.JSONField(default=dict, help_text='{"field": [old, new]}')),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "actor",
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
                        related_name="activities",
                        to="api.project",
                    ),
                ),
            ],
            options={
                "verbose_name_plural": "activities",
                "ordering": ["-created_at", "-id"],
            },
        ),
        migrations.CreateModel(
            name="ProjectMember",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "role",
                    models.CharField(
                        choices=[("editor", "Editor"), ("viewer", "Viewer")],
                        default="viewer",
                        max_length=10,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "project",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="members",
                        to="api.project",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="memberships",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["created_at", "id"],
            },
        ),
        migrations.CreateModel(
            name="Requirement",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "kind",
                    models.CharField(
                        choices=[
                            ("functional", "Functional"),
                            ("non_functional", "Non-functional"),
                        ],
                        max_length=20,
                    ),
                ),
                ("code", models.CharField(blank=True, max_length=255)),
                ("title", models.TextField()),
                (
                    "priority",
                    models.CharField(
                        choices=[("High", "High"), ("Medium", "Medium"), ("Low", "Low")],
                        default="Medium",
                        max_length=10,
                    ),
                ),
                ("dependency", models.CharField(blank=True, max_length=255)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pending"),
                            ("accepted", "Accepted"),
                            ("rejected", "Rejected"),
                        ],
                        default="pending",
                        max_length=10,
                    ),
                ),
                ("created_at", models.DateTimeField()),
                ("updated_at", models.DateTimeField()),
                (
                    "project",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="requirements",
                        to="api.project",
                    ),
                ),
            ],
            options={
                "ordering": ["id"],
            },
        ),
        migrations.CreateModel(
            name="Comment",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("text", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "author",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="comments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "requirement",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="comments",
                        to="api.requirement",
                    ),
                ),
            ],
            options={
                "ordering": ["created_at", "id"],
            },
        ),
        migrations.RunPython(copy_requirements, split_requirements),
        migrations.AlterField("requirement", "created_at", models.DateTimeField(auto_now_add=True)),
        migrations.AlterField("requirement", "updated_at", models.DateTimeField(auto_now=True)),
        migrations.DeleteModel(
            name="FunctionalRequirement",
        ),
        migrations.DeleteModel(
            name="NonFunctionalRequirement",
        ),
        migrations.AddConstraint(
            model_name="projectmember",
            constraint=models.UniqueConstraint(
                fields=("project", "user"), name="one_membership_per_user"
            ),
        ),
        migrations.AddConstraint(
            model_name="requirement",
            constraint=models.UniqueConstraint(
                fields=("project", "code"), name="unique_code_per_project"
            ),
        ),
    ]

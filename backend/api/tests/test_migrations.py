from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class DataMigrationTests(TransactionTestCase):
    """Some migrations move user data, so they are tested with data in place."""

    def migrate(self, name=None):
        executor = MigrationExecutor(connection)
        targets = [("api", name)] if name else executor.loader.graph.leaf_nodes()
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def tearDown(self):
        self.migrate()

    def test_keeps_every_requirement_and_makes_codes_unique(self):
        user = get_user_model().objects.create_user("zara")
        old = self.migrate("0004_accounts_and_cleaner_fields")
        project = old.get_model("api", "Project").objects.create(owner_id=user.pk, name="School")
        functional = old.get_model("api", "FunctionalRequirement")
        for code in ("FR-01", "FR-01", ""):
            functional.objects.create(project=project, code=code, title="Borrow", dependency="-")
        old.get_model("api", "NonFunctionalRequirement").objects.create(
            project=project, code="NFR-01", title="HTTPS", status="accepted"
        )
        first_created = functional.objects.earliest("id").created_at

        new = self.migrate("0005_teams_comments_and_history")

        requirements = new.get_model("api", "Requirement").objects.order_by("id")
        self.assertEqual(
            list(requirements.values_list("kind", "code", "dependency", "status")),
            [
                ("functional", "FR-01", "", "pending"),
                ("functional", "FR-02", "", "pending"),
                ("functional", "FR-03", "", "pending"),
                ("non_functional", "NFR-01", "", "accepted"),
            ],
        )
        self.assertEqual(requirements.first().created_at, first_created)

    def test_turns_dependency_text_into_links_and_back(self):
        old = self.migrate("0005_teams_comments_and_history")
        projects = [old.get_model("api", "Project").objects.create(name=n) for n in "AB"]
        for project in projects:
            for code, dependency in (("FR-01", ""), ("FR-02", "fr-01, FR-02, FR-99")):
                old.get_model("api", "Requirement").objects.create(
                    project=project, kind="functional", code=code, dependency=dependency
                )

        new = self.migrate("0006_dependencies_and_versions").get_model("api", "Requirement")
        for project in projects:
            item = new.objects.get(project_id=project.pk, code="FR-02")
            (linked,) = item.depends_on.all()
            self.assertEqual((linked.code, linked.project_id), ("FR-01", project.pk))

        back = self.migrate("0005_teams_comments_and_history").get_model("api", "Requirement")
        texts = back.objects.order_by("id").values_list("dependency", flat=True)
        self.assertEqual(list(texts), ["", "FR-01", "", "FR-01"])

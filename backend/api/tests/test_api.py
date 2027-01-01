from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from api.models import Activity, Project, ProjectMember, Requirement
from api.services.ai_client import GenerationError

User = get_user_model()


class ApiTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("zara", password="a-long-Passw0rd")
        cls.other = User.objects.create_user("omar", password="a-long-Passw0rd")
        cls.project = Project.objects.create(owner=cls.user, name="School")
        cls.foreign = Project.objects.create(owner=cls.other, name="Private")

    def setUp(self):
        cache.clear()  # Throttle counters live in the cache.
        self.client.force_authenticate(self.user)

    def make_requirement(self, code="FR-01", project=None, kind="functional", **fields):
        fields.setdefault("title", "Members can borrow a book.")
        return Requirement.objects.create(
            project=project or self.project, code=code, kind=kind, **fields
        )

    def join(self, role, user=None):
        return ProjectMember.objects.create(project=self.foreign, user=user or self.user, role=role)


class AuthTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(None)

    def test_register_returns_a_working_token(self):
        response = self.client.post(
            "/api/auth/register/", {"username": "new", "password": "a-long-Passw0rd"}
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data["user"])
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        self.assertEqual(self.client.get("/api/auth/me/").data["username"], "new")

    def test_register_rejects_a_weak_password(self):
        response = self.client.post("/api/auth/register/", {"username": "new", "password": "12345"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

    def test_login_with_wrong_password_fails(self):
        response = self.client.post("/api/auth/login/", {"username": "zara", "password": "nope"})
        self.assertEqual(response.status_code, 401)

    def test_logout_revokes_the_token(self):
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_every_data_endpoint_needs_a_login(self):
        for path in ("projects", "requirements", f"projects/{self.project.pk}/members"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(f"/api/{path}/").status_code, 401)


class ProjectTests(ApiTestCase):
    def test_list_shows_only_own_projects(self):
        response = self.client.get("/api/projects/")
        self.assertEqual([item["name"] for item in response.data], ["School"])

    def test_newest_project_comes_first(self):
        Project.objects.create(owner=self.user, name="Gym")
        response = self.client.get("/api/projects/")
        self.assertEqual([item["name"] for item in response.data], ["Gym", "School"])

    def test_other_users_projects_cannot_be_read_changed_or_deleted(self):
        url = f"/api/projects/{self.foreign.pk}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"name": "Mine"}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)

    def test_counts_cover_both_requirement_types(self):
        for number, status in enumerate(["accepted", "rejected", "pending", "accepted"]):
            self.make_requirement(f"FR-{number}", status=status)
        self.make_requirement("NFR-01", kind="non_functional", status="accepted")
        data = self.client.get("/api/projects/").data[0]
        self.assertEqual(
            (data["requirement_count"], data["accepted_count"], data["rejected_count"]), (5, 3, 1)
        )

    @override_settings(AI_DEMO_MODE=True)
    def test_generate_saves_the_project_and_requirements(self):
        response = self.client.post(
            "/api/projects/generate/",
            {"name": "Gym", "brief": "Track memberships", "detail": "detailed"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["requirement_count"], 65)
        project = Project.objects.get(pk=response.data["id"])
        self.assertEqual((project.owner, project.brief), (self.user, "Track memberships"))
        self.assertTrue(project.is_sample)

    def test_generate_refuses_an_unknown_level_of_detail(self):
        data = {"name": "Gym", "detail": "endless"}
        self.assertEqual(self.client.post("/api/projects/generate/", data).status_code, 400)

    def test_failed_generation_saves_nothing(self):
        error = GenerationError("Try again")
        with patch("api.views.projects.generate_document", side_effect=error):
            response = self.client.post("/api/projects/generate/", {"name": "Gym"})
        self.assertEqual((response.status_code, response.data["detail"]), (502, "Try again"))
        self.assertFalse(Project.objects.filter(name="Gym").exists())

    def test_list_uses_the_same_number_of_queries_for_any_number_of_projects(self):
        def count_queries():
            with CaptureQueriesContext(connection) as queries:
                self.client.get("/api/projects/")
            return len(queries)

        before = count_queries()
        for number in range(5):
            Project.objects.create(owner=self.user, name=f"Project {number}")
        self.assertEqual(count_queries(), before)

    def test_csv_export_filters_and_blocks_formulas(self):
        self.make_requirement("FR-01", title="=1+1", status="accepted")
        self.make_requirement("FR-02")
        response = self.client.get(f"/api/projects/{self.project.pk}/export/?status=accepted")
        text = response.content.decode("utf-8-sig")
        self.assertIn("'=1+1", text)
        self.assertNotIn("FR-02", text)
        self.assertIn('filename="school-requirements.csv"', response["Content-Disposition"])


class RequirementTests(ApiTestCase):
    url = "/api/requirements/"

    def add(self, **data):
        data = {"project": self.project.pk, "kind": "functional", "title": "Sign in", **data}
        return self.client.post(self.url, data)

    def test_blank_code_gets_the_next_number_of_its_type(self):
        self.add(code="FR-09")
        self.assertEqual(self.add().data["code"], "FR-10")
        self.assertEqual(self.add(kind="non_functional").data["code"], "NFR-01")

    def test_duplicate_code_is_rejected(self):
        self.add(code="FR-01")
        self.assertEqual(self.add(code="fr-01").status_code, 400)

    def test_invalid_priority_is_rejected(self):
        self.assertEqual(self.add(priority="Urgent").status_code, 400)

    def test_status_can_change_on_its_own(self):
        requirement = self.add(code="FR-01").data
        response = self.client.patch(f"{self.url}{requirement['id']}/", {"status": "accepted"})
        self.assertEqual((response.status_code, response.data["status"]), (200, "accepted"))
        self.assertEqual(response.data["code"], "FR-01")

    def test_cannot_touch_another_users_project(self):
        requirement = self.make_requirement(project=self.foreign)
        self.assertEqual(self.add(project=self.foreign.pk).status_code, 400)
        response = self.client.patch(f"{self.url}{requirement.pk}/", {"status": "accepted"})
        self.assertEqual(response.status_code, 404)

    def test_list_filters_and_searches(self):
        self.make_requirement("FR-01", priority="High", title="Borrow a book")
        self.make_requirement("FR-02", priority="Low", title="Return a book")
        self.make_requirement("NFR-01", kind="non_functional", title="Uses HTTPS")
        self.make_requirement("FR-01", project=self.foreign)
        for query, expected in (
            ({}, ["FR-01", "FR-02", "NFR-01"]),
            ({"project": self.project.pk, "kind": "functional"}, ["FR-01", "FR-02"]),
            ({"priority": "Low"}, ["FR-02"]),
            ({"search": "borrow"}, ["FR-01"]),
            ({"project": self.foreign.pk}, []),
        ):
            with self.subTest(query=query):
                codes = [item["code"] for item in self.client.get(self.url, query).data]
                self.assertEqual(codes, expected)

    def test_bulk_status_changes_only_this_project(self):
        first, second = self.make_requirement("FR-01"), self.make_requirement("FR-02")
        foreign = self.make_requirement(project=self.foreign)
        response = self.client.post(
            f"/api/projects/{self.project.pk}/bulk-status/",
            {"ids": [first.pk, second.pk, foreign.pk], "status": "accepted"},
            format="json",
        )
        self.assertEqual(len(response.data), 2)
        foreign.refresh_from_db()
        self.assertEqual(foreign.status, "pending")
        self.assertEqual(Activity.objects.get().target, "FR-01, FR-02")

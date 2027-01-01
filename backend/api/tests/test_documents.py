from api.models import ProjectVersion, Requirement
from api.services.documents import add_requirements
from api.services.srs_generator import ParsedDocument, ParsedRequirement

from .test_api import ApiTestCase


class DependencyTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.first = self.make_requirement()
        self.second = self.make_requirement(code="FR-02")
        self.url = f"/api/requirements/{self.first.pk}/"

    def link(self, item, *codes):
        data = {"depends_on": list(codes)}
        return self.client.patch(f"/api/requirements/{item.pk}/", data, format="json")

    def test_links_by_code_and_records_it(self):
        response = self.link(self.second, "fr-01")
        self.assertEqual((response.status_code, response.data["depends_on"]), (200, ["FR-01"]))
        entry = self.client.get(f"/api/projects/{self.project.pk}/activity/").data["results"][0]
        self.assertEqual(entry["changes"], {"depends_on": ["", "FR-01"]})

    def test_link_follows_a_renamed_code(self):
        self.link(self.second, "FR-01")
        self.client.patch(self.url, {"code": "FR-10"})
        response = self.client.get(f"/api/requirements/{self.second.pk}/")
        self.assertEqual(response.data["depends_on"], ["FR-10"])

    def test_refuses_unknown_foreign_and_own_codes(self):
        self.make_requirement(project=self.foreign, code="FR-77")
        for code in ("FR-99", "FR-77", "FR-01"):
            with self.subTest(code=code):
                self.assertEqual(self.link(self.first, code).status_code, 400)

    def test_refuses_a_loop(self):
        third = self.make_requirement(code="FR-03")
        self.link(self.second, "FR-01")
        self.link(third, "FR-02")
        self.assertEqual(self.link(self.first, "FR-03").status_code, 400)
        self.assertEqual(self.first.depends_on.count(), 0)

    def test_an_older_loop_does_not_block_other_edits(self):
        self.first.depends_on.add(self.second)
        self.second.depends_on.add(self.first)
        data = {"title": "Members can renew a loan.", "depends_on": ["FR-02"]}
        self.assertEqual(self.client.patch(self.url, data, format="json").status_code, 200)

    def test_ai_links_to_missing_codes_are_left_out(self):
        document = ParsedDocument(
            functional=[
                ParsedRequirement("FR-11", "Members can sign in.", "High"),
                ParsedRequirement("FR-12", "Members can sign out.", "Low", ["FR-11", "FR-50"]),
            ]
        )
        add_requirements(self.project, document)
        saved = Requirement.objects.get(project=self.project, code="FR-12")
        self.assertEqual(saved.dependency_codes(), ["FR-11"])


class VersionTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.first = self.make_requirement()
        self.second = self.make_requirement(code="FR-02")
        self.url = f"/api/projects/{self.project.pk}/versions/"

    def test_versions_are_numbered_per_project(self):
        numbers = [self.client.post(self.url, {"note": "Draft"}).data["number"] for _ in range(2)]
        self.assertEqual(numbers, [1, 2])
        other = f"/api/projects/{self.foreign.pk}/versions/"
        self.join("editor")
        self.assertEqual(self.client.post(other, {}).data["number"], 1)

    def test_a_version_keeps_the_old_text_and_shows_what_changed(self):
        title = self.first.title
        version = self.client.post(self.url, {}).data
        self.client.patch(f"/api/requirements/{self.first.pk}/", {"title": "New text", "code": "A"})
        self.client.delete(f"/api/requirements/{self.second.pk}/")
        self.make_requirement(code="FR-03")

        saved = self.client.get(f"{self.url}{version['id']}/").data["snapshot"]
        self.assertEqual([item["code"] for item in saved["requirements"]], ["FR-01", "FR-02"])
        result = self.client.get(f"{self.url}{version['id']}/compare/").data
        self.assertEqual([item["code"] for item in result["added"]], ["FR-03"])
        self.assertEqual([item["code"] for item in result["removed"]], ["FR-02"])
        changes = {"code": ["FR-01", "A"], "title": [title, "New text"]}
        self.assertEqual(result["changed"], [{"code": "A", "changes": changes}])
        self.assertEqual(result["document"], [])

    def test_versions_cannot_be_changed_or_deleted(self):
        url = f"{self.url}{self.client.post(self.url, {}).data['id']}/"
        self.assertEqual(self.client.patch(url, {"note": "x"}).status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)

    def test_viewer_reads_but_cannot_save(self):
        self.join("viewer")
        url = f"/api/projects/{self.foreign.pk}/versions/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {}).status_code, 403)
        self.assertFalse(ProjectVersion.objects.exists())

    def test_stranger_sees_nothing(self):
        url = f"/api/projects/{self.foreign.pk}/versions/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {}).status_code, 404)

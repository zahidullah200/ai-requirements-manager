from api.models import Activity, Comment, ProjectMember

from .test_api import ApiTestCase


class RoleTests(ApiTestCase):
    """`self.foreign` belongs to omar. Zara joins it with different roles."""

    def setUp(self):
        super().setUp()
        self.requirement = self.make_requirement(project=self.foreign)
        self.project_url = f"/api/projects/{self.foreign.pk}/"
        self.requirement_url = f"/api/requirements/{self.requirement.pk}/"

    def statuses(self):
        """What happens when Zara reads, edits, reviews and deletes."""
        bulk = {"ids": [self.requirement.pk], "status": "accepted"}
        return {
            "read": self.client.get(self.project_url).status_code,
            "edit": self.client.patch(self.project_url, {"name": "New"}).status_code,
            "review": self.client.patch(self.requirement_url, {"status": "accepted"}).status_code,
            "bulk": self.client.post(
                f"{self.project_url}bulk-status/", bulk, format="json"
            ).status_code,
            "delete": self.client.delete(self.project_url).status_code,
        }

    def test_stranger_sees_nothing(self):
        self.assertEqual(set(self.statuses().values()), {404})

    def test_viewer_can_only_read(self):
        self.join("viewer")
        self.assertEqual(
            self.statuses(), {"read": 200, "edit": 403, "review": 403, "bulk": 403, "delete": 403}
        )

    def test_editor_can_change_but_not_delete_the_project(self):
        self.join("editor")
        self.assertEqual(
            self.statuses(), {"read": 200, "edit": 200, "review": 200, "bulk": 200, "delete": 403}
        )

    def test_viewer_cannot_add_a_requirement(self):
        self.join("viewer")
        data = {"project": self.foreign.pk, "kind": "functional", "title": "Sneaky"}
        self.assertEqual(self.client.post("/api/requirements/", data).status_code, 400)

    def test_shared_project_is_listed_with_the_role(self):
        self.join("viewer")
        roles = {p["name"]: p["role"] for p in self.client.get("/api/projects/").data}
        self.assertEqual(roles, {"School": "owner", "Private": "viewer"})


class MemberTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.url = f"/api/projects/{self.project.pk}/members/"

    def test_owner_can_add_change_and_remove(self):
        member = self.client.post(self.url, {"username": "omar", "role": "viewer"})
        self.assertEqual(member.status_code, 201)
        url = f"{self.url}{member.data['id']}/"
        self.assertEqual(self.client.patch(url, {"role": "editor"}).data["role"], "editor")
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(Activity.objects.filter(project=self.project).count(), 3)

    def test_rejects_unknown_repeated_and_owner_usernames(self):
        self.client.post(self.url, {"username": "omar", "role": "viewer"})
        for username in ("nobody", "omar", "zara"):
            with self.subTest(username=username):
                response = self.client.post(self.url, {"username": username, "role": "viewer"})
                self.assertEqual(response.status_code, 400)

    def test_nobody_can_be_made_owner(self):
        response = self.client.post(self.url, {"username": "omar", "role": "owner"})
        self.assertEqual(response.status_code, 400)

    def test_editor_cannot_change_the_team_but_can_leave(self):
        member = self.join("editor")
        url = f"/api/projects/{self.foreign.pk}/members/"
        response = self.client.post(url, {"username": "omar", "role": "viewer"})
        self.assertEqual(response.status_code, 403)
        response = self.client.patch(f"{url}{member.pk}/", {"role": "viewer"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.delete(f"{url}{member.pk}/").status_code, 204)
        self.assertFalse(ProjectMember.objects.exists())


class CommentTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.requirement = self.make_requirement(project=self.foreign)
        self.url = f"/api/requirements/{self.requirement.pk}/comments/"

    def test_viewer_can_comment(self):
        self.join("viewer")
        response = self.client.post(self.url, {"text": "Is this needed?"})
        self.assertEqual((response.status_code, response.data["author"]), (201, "zara"))
        project = self.client.get(f"/api/projects/{self.foreign.pk}/").data
        self.assertEqual(project["requirements"][0]["comment_count"], 1)

    def test_stranger_cannot_read_comments(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_only_the_author_or_owner_can_delete(self):
        self.join("editor")
        comment = Comment.objects.create(
            requirement=self.requirement, author=self.other, text="Mine"
        )
        url = f"{self.url}{comment.pk}/"
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.delete(url).status_code, 204)


class HistoryTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.requirement = self.make_requirement()
        self.url = f"/api/requirements/{self.requirement.pk}/"

    def history(self):
        return self.client.get(f"/api/projects/{self.project.pk}/activity/").data["results"]

    def test_records_old_and_new_values(self):
        self.client.patch(self.url, {"status": "accepted", "priority": "Medium"})
        (entry,) = self.history()
        self.assertEqual((entry["actor"], entry["target"]), ("zara", "FR-01"))
        self.assertEqual(entry["changes"], {"status": ["pending", "accepted"]})

    def test_an_update_without_changes_is_not_recorded(self):
        self.client.patch(self.url, {"status": "pending"})
        self.assertEqual(self.history(), [])

    def test_history_survives_deletion(self):
        self.client.delete(self.url)
        self.assertEqual(self.history()[0]["action"], "requirement_deleted")

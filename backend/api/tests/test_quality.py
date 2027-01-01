from types import SimpleNamespace

from django.test import SimpleTestCase

from api.services.quality import check_project


def requirement(code, title="Members can borrow a book.", depends_on=(), **fields):
    values = {"kind": "functional", "status": "pending", **fields}
    related = SimpleNamespace(all=lambda: depends_on)
    return SimpleNamespace(pk=code, code=code, title=title, depends_on=related, **values)


class QualityTests(SimpleTestCase):
    def rules(self, *requirements):
        return [(i["code"], i["rule"]) for i in check_project(requirements)["issues"]]

    def test_clear_requirement_has_no_issues(self):
        report = check_project([requirement("FR-01")])
        self.assertEqual(report, {"score": 100, "checked": 1, "issues": []})

    def test_text_rules(self):
        for title, rule in (
            ("The search page is user-friendly.", "vague"),
            ("Members can sign in. Members can sign out.", "combined"),
            ("Members sign in.", "short"),
        ):
            with self.subTest(title=title):
                self.assertEqual(self.rules(requirement("FR-01", title)), [("FR-01", rule)])

    def test_vague_words_match_whole_words_only(self):
        self.assertEqual(
            self.rules(requirement("FR-01", "Members can order breakfast online.")), []
        )

    def test_performance_needs_a_number(self):
        kind = "non_functional"
        without = requirement("NFR-01", "The service is available every month.", kind=kind)
        with_number = requirement("NFR-02", "The service is available 99% of the time.", kind=kind)
        self.assertEqual(self.rules(without, with_number), [("NFR-01", "unmeasured")])

    def test_rejected_dependency(self):
        rejected = requirement("FR-01", status="rejected")
        rules = self.rules(rejected, requirement("FR-02", depends_on=[rejected]))
        self.assertEqual(rules, [("FR-02", "rejected_dependency")])

    def test_finds_every_requirement_in_a_cycle(self):
        needs_of_first = []
        first = requirement("FR-01", depends_on=needs_of_first)
        second = requirement("FR-02", depends_on=[first])
        third = requirement("FR-03", depends_on=[second])
        needs_of_first.append(third)
        outside = requirement("FR-04", depends_on=[first])
        rules = self.rules(first, second, third, outside)
        self.assertEqual(rules, [("FR-01", "cycle"), ("FR-02", "cycle"), ("FR-03", "cycle")])

    def test_rejected_requirements_do_not_count(self):
        report = check_project([requirement("FR-01", "Fast", status="rejected")])
        self.assertEqual((report["score"], report["checked"]), (None, 0))

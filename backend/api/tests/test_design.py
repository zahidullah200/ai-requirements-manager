from types import SimpleNamespace
from unittest import skipUnless
from unittest.mock import patch

from django.db import connection, models
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import isolate_apps

from api.models import Activity, SystemDesign
from api.services.ai_client import GenerationError
from api.services.design import clean_design, clean_tables, parse_design, uncovered_codes
from api.services.design_code import to_django, to_sql
from api.services.sample_designs import CLINIC, GENERIC, GYM, LIBRARY, SCHOOL
from api.services.srs_generator import sample_document

from .test_api import ApiTestCase

SAMPLES = {"generic": GENERIC, "school": SCHOOL, "library": LIBRARY, "clinic": CLINIC, "gym": GYM}
SAMPLE_CODES = {f"FR-{number:02d}" for number in range(1, 46)}

ANSWER = """\
## 1. Summary
Members **borrow** books.

## Actors
| Member | Borrows books |
---|---
Librarian | Lends books

## Use cases
Borrow a book | member, Visitor | fr-01, FR-99
Lend a book | Librarian | FR-02

## Components
API | backend | Applies the rules | Database, API, Cache
Database | database | Keeps the data |

## Main flow
Member | API | Asks for a book
Member | Robot | Is not an actor

## Tables
Table Users | People
ID | bigint | PK
Email Address | string(255) | unique
TABLE loans | A borrowed book
userId | varchar | fk Users, not null
order | timestamptz | null
ghost_id | int | fk ghosts
"""


def column(name, kind="integer", **options):
    flags = {"primary_key": False, "unique": False, "nullable": False, "references": ""}
    return {"name": name, "type": kind, **flags, **options}


def table(name, *columns):
    return {"name": name, "description": "", "columns": list(columns)}


class ParseDesignTests(SimpleTestCase):
    def setUp(self):
        self.design = clean_design(parse_design(ANSWER), {"FR-01", "FR-02"})

    def test_keeps_only_names_and_codes_that_exist(self):
        self.assertEqual(self.design["summary"], "Members borrow books.")
        self.assertEqual(
            [actor["name"] for actor in self.design["actors"]], ["Member", "Librarian"]
        )
        borrow = self.design["use_cases"][0]
        self.assertEqual((borrow["actors"], borrow["requirements"]), (["Member"], ["FR-01"]))
        api = self.design["components"][0]
        self.assertEqual((api["kind"], api["uses"]), ("service", ["Database"]))
        self.assertEqual([step["target"] for step in self.design["flow"]], ["API"])

    def test_cleans_tables(self):
        users, loans = self.design["tables"]
        self.assertEqual(
            users["columns"],
            [column("id", primary_key=True), column("email_address", "varchar", unique=True)],
        )
        self.assertEqual(
            loans["columns"],
            [
                column("id", primary_key=True),
                column("user_id", references="users"),
                column("order", "datetime", nullable=True),
                column("ghost_id"),
            ],
        )

    def test_link_table_with_a_double_key_gets_its_own(self):
        keys = [column(name, primary_key=True, references="books") for name in ("a_id", "b_id")]
        tables = [table("books", column("id", primary_key=True)), table("links", *keys)]
        link = clean_tables(tables)[1]["columns"]
        self.assertEqual([c["name"] for c in link if c["primary_key"]], ["id"])
        self.assertEqual([c["references"] for c in link], ["", "books", "books"])

    def test_finds_requirements_without_a_use_case(self):
        requirements = [
            SimpleNamespace(code=code, kind=kind)
            for code, kind in (
                ("FR-01", "functional"),
                ("FR-03", "functional"),
                ("NFR-01", "non_functional"),
            )
        ]
        self.assertEqual(uncovered_codes(self.design, requirements), ["FR-03"])

    def test_every_sample_is_complete(self):
        for name, text in SAMPLES.items():
            with self.subTest(name):
                raw = parse_design(text)
                design = clean_design(parse_design(text), SAMPLE_CODES)
                self.assertEqual(design["use_cases"], raw["use_cases"])
                self.assertEqual(design["components"], raw["components"])
                self.assertEqual(design["flow"], raw["flow"])
                self.assertEqual(design["tables"], raw["tables"])
                covered = {code for item in design["use_cases"] for code in item["requirements"]}
                self.assertEqual(covered, SAMPLE_CODES)


# Names that are words in Python or SQL, two links to one table, and links in a circle.
DIFFICULT = [
    {
        **table(
            "users",
            column("id", primary_key=True),
            column("team_id", references="order", nullable=True),
            column("class", "varchar"),
            column("check", "boolean", nullable=True),
            column("order", "uuid", unique=True),
        ),
        "description": 'Has """quotes""" and a \\',
    },
    table(
        "order",
        column("code", "varchar", primary_key=True),
        column("owner_id", references="users"),
        column("owner", "varchar"),
        column("seller_id", references="users", unique=True),
        column("parent_id", "varchar", references="order", nullable=True),
        column("total", "decimal"),
    ),
]


def all_designs():
    for name, text in SAMPLES.items():
        yield name, clean_design(parse_design(text), SAMPLE_CODES)["tables"]
    yield "difficult", clean_tables(DIFFICULT)


class DjangoCodeTests(SimpleTestCase):
    def test_generated_models_are_valid(self):
        """Run the code, let Django check the models, and compare them with the design."""
        for name, tables in all_designs():
            with self.subTest(name), isolate_apps("api"):
                namespace = {"__name__": "api.generated"}
                exec(to_django(tables), namespace)
                found = {
                    item._meta.db_table: item
                    for item in namespace.values()
                    if isinstance(item, type) and issubclass(item, models.Model)
                }
                self.assertEqual(set(found), {item["name"] for item in tables})
                for item in tables:
                    model = found[item["name"]]
                    self.assertEqual(model.check(), [])
                    self.assertEqual(
                        {(f.column, f.null, f.primary_key) for f in model._meta.fields},
                        {(c["name"], c["nullable"], c["primary_key"]) for c in item["columns"]},
                    )

    def test_reads_naturally(self):
        code = to_django(clean_design(parse_design(LIBRARY), set())["tables"])
        self.assertIn("class Copy(models.Model):", code)
        self.assertIn(
            'book = models.ForeignKey("Book", on_delete=models.PROTECT, related_name="copies")',
            code,
        )


@skipUnless(connection.vendor == "postgresql", "The generated SQL is for PostgreSQL.")
class SqlTests(TestCase):
    def test_postgresql_accepts_the_tables(self):
        for name, tables in all_designs():
            with self.subTest(name), connection.cursor() as cursor:
                cursor.execute("CREATE SCHEMA design_check")
                cursor.execute("SET search_path TO design_check")
                cursor.execute(to_sql(tables).replace("%", "%%"))
                created = connection.introspection.table_names(cursor)
                self.assertEqual(created, sorted(item["name"] for item in tables))
                cursor.execute("SET search_path TO public")
                cursor.execute("DROP SCHEMA design_check CASCADE")


@override_settings(AI_DEMO_MODE=True)
class DesignApiTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.url = f"/api/projects/{self.project.pk}/design/"

    def create(self):
        self.make_requirement()
        return self.client.post(self.url)

    def test_is_empty_before_it_is_created(self):
        response = self.client.get(self.url)
        self.assertEqual((response.status_code, response.data["content"]), (200, None))

    def test_creates_a_design_and_records_it(self):
        response = self.create()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_sample"])
        self.assertFalse(response.data["is_outdated"])
        self.assertIn("CREATE TABLE students", response.data["sql"])
        self.assertIn("class Student(models.Model)", response.data["django_models"])
        self.assertEqual(Activity.objects.get(project=self.project).action, "design_created")

    def test_needs_requirements(self):
        self.assertEqual(self.client.post(self.url).status_code, 400)

    def test_sample_links_codes_only_to_the_sample_document(self):
        self.assertIsNone(self.create().data["uncovered"])
        first = sample_document("").functional[0]
        self.project.requirements.update(title=first.title)
        self.make_requirement(code="FR-02")
        self.assertEqual(self.client.post(self.url).data["uncovered"], ["FR-02"])

    def test_is_outdated_after_a_requirement_changes(self):
        self.create()
        item = self.project.requirements.get()
        url = f"/api/requirements/{item.pk}/"
        self.client.patch(url, {"priority": "Low"})
        self.assertFalse(self.client.get(self.url).data["is_outdated"])
        self.client.patch(url, {"title": "Parents can see grades online."})
        self.assertTrue(self.client.get(self.url).data["is_outdated"])

    @override_settings(AI_DEMO_MODE=False)
    def test_uses_the_ai_answer_and_keeps_the_old_design_when_it_fails(self):
        self.make_requirement()
        self.make_requirement(code="FR-02", status="rejected")
        with patch("api.services.design.request_completion", return_value=ANSWER) as request:
            response = self.client.post(self.url)
        self.assertIn("FR-01: Members can borrow a book.", request.call_args.args[0])
        self.assertNotIn("FR-02:", request.call_args.args[0])
        self.assertEqual(response.data["content"]["use_cases"][0]["requirements"], ["FR-01"])

        request_completion = "api.services.design.request_completion"
        with patch(request_completion, return_value="Sorry, no."), self.assertLogs("api"):
            self.assertEqual(self.client.post(self.url).status_code, 502)
        with patch(request_completion, side_effect=GenerationError("Down")):
            self.assertEqual(self.client.post(self.url).status_code, 502)
        self.assertEqual(SystemDesign.objects.get().content, response.data["content"])

    def test_edits_tables(self):
        tables = self.create().data["content"]["tables"]
        rooms = {"name": "Class Rooms", "columns": [{"name": "Name", "type": "varchar"}]}
        response = self.client.patch(self.url, {"tables": [*tables, rooms]}, format="json")
        added = response.data["content"]["tables"][-1]
        self.assertEqual(added["name"], "class_rooms")
        self.assertEqual([item["name"] for item in added["columns"]], ["id", "name"])
        self.assertIn("CREATE TABLE class_rooms", response.data["sql"])
        self.assertEqual(Activity.objects.first().target, "class_rooms")

    def test_refuses_tables_that_cannot_exist(self):
        self.create()
        name = {"name": "name", "type": "varchar"}
        for tables in (
            [{"name": "a", "columns": [name]}, {"name": "A", "columns": [name]}],
            [{"name": "a", "columns": [name, name]}],
            [{"name": "a", "columns": [{**name, "references": "missing"}]}],
            [{"name": "a", "columns": [{**name, "type": "picture"}]}],
            [{"name": "a", "columns": []}],
            [{"name": "!!", "columns": [name]}],
        ):
            with self.subTest(tables=tables):
                response = self.client.patch(self.url, {"tables": tables}, format="json")
                self.assertEqual(response.status_code, 400)

    def test_roles(self):
        self.make_requirement(project=self.foreign)
        url = f"/api/projects/{self.foreign.pk}/design/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)
        member = self.join("viewer")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(self.client.patch(url, {"tables": []}, format="json").status_code, 403)
        member.role = "editor"
        member.save()
        self.assertEqual(self.client.post(url).status_code, 200)

    def test_versions_keep_the_design(self):
        versions = f"/api/projects/{self.project.pk}/versions/"
        before = self.client.post(versions, {}).data["id"]
        content = self.create().data["content"]
        after = self.client.post(versions, {}).data["id"]
        self.assertIn("design", self.client.get(f"{versions}{before}/compare/").data["document"])
        self.assertEqual(self.client.get(f"{versions}{after}/compare/").data["document"], [])
        saved = self.client.get(f"{versions}{after}/").data["snapshot"]["design"]
        self.assertEqual(saved, {**content, "is_sample": True})

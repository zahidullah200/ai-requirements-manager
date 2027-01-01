from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from api.models import Activity, Comment, Project, ProjectMember, Requirement, Role, SystemDesign
from api.services import history
from api.services.design import active_requirements, clean_design, fingerprint, parse_design
from api.services.documents import add_requirements
from api.services.sample_designs import sample_design
from api.services.sample_document import SAMPLE_DOCUMENT
from api.services.srs_generator import parse_document
from api.services.versions import save_version

PASSWORD = "demo-pass-2027"  # Only for the local demo accounts created here.
PROJECT = "Library management system"


class Command(BaseCommand):
    help = "Create two demo accounts that share a sample project. For local use only."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("The demo accounts have a public password, so this needs DEBUG.")

        owner, reviewer = (self.get_user(name) for name in ("demo", "demo-reviewer"))
        if owner.projects.filter(name=PROJECT).exists():
            self.stdout.write("The demo project already exists.")
        else:
            self.create_project(owner, reviewer)
        self.stdout.write(
            self.style.SUCCESS(f"Sign in as demo or demo-reviewer, password {PASSWORD}")
        )

    def get_user(self, username):
        user, created = get_user_model().objects.get_or_create(username=username)
        if created:
            user.set_password(PASSWORD)
            user.save()
        return user

    def create_project(self, owner, reviewer):
        document = parse_document(SAMPLE_DOCUMENT.replace("{name}", PROJECT))
        project = Project.objects.create(
            owner=owner,
            name=PROJECT,
            brief="Members borrow and reserve books. Librarians manage the catalogue and fines.",
            introduction=document.introduction,
            overview=document.overview,
            is_sample=True,
        )
        history.record(project, owner, Activity.Action.PROJECT_CREATED)
        add_requirements(project, document)

        # Two weak requirements, so the quality check has something to find.
        for code, title, needed in (
            ("FR-13", "The search page is fast and user-friendly.", "FR-05"),
            ("FR-14", "Members can read book descriptions in their own language.", "FR-12"),
        ):
            requirement = Requirement.objects.create(
                project=project,
                kind=Requirement.Kind.FUNCTIONAL,
                code=code,
                title=title,
            )
            requirement.depends_on.add(project.requirements.get(code=needed))
            history.record(project, owner, Activity.Action.REQUIREMENT_ADDED, target=code)

        save_version(project, owner, "First draft, before the review")

        ProjectMember.objects.create(project=project, user=reviewer, role=Role.EDITOR)
        history.record(
            project, owner, Activity.Action.MEMBER_ADDED, target=f"{reviewer.username} (editor)"
        )
        for code, status in (
            ("FR-01", "accepted"),
            ("FR-02", "accepted"),
            ("FR-04", "accepted"),
            ("FR-12", "rejected"),
            ("NFR-02", "accepted"),
        ):
            requirement = project.requirements.get(code=code)
            before = history.snapshot(requirement, ["status"])
            requirement.status = status
            requirement.save()
            history.record(
                project,
                reviewer,
                Activity.Action.REQUIREMENT_UPDATED,
                target=code,
                before=before,
                after=history.snapshot(requirement, ["status"]),
            )
        for author, text in (
            (reviewer, "How fast is fast? We need a number here, for example 2 seconds."),
            (owner, "Agreed. I will ask the librarians what they need."),
        ):
            requirement = project.requirements.get(code="FR-13")
            Comment.objects.create(requirement=requirement, author=author, text=text)
            history.record(project, author, Activity.Action.COMMENTED, target="FR-13")

        requirements = active_requirements(project)
        content = parse_design(sample_design(project.name))
        SystemDesign.objects.create(
            project=project,
            content=clean_design(content, {item.code for item in requirements}),
            is_sample=True,
            source=fingerprint(requirements),
            created_at=timezone.now(),
        )
        history.record(project, owner, Activity.Action.DESIGN_CREATED)

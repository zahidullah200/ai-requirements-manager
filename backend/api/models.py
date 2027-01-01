from django.conf import settings
from django.db import models
from django.db.models import Case, Exists, OuterRef, Q, Subquery, Value, When


class Role(models.TextChoices):
    """What a person may do in a project. The owner is stored on the project itself."""

    OWNER = "owner", "Owner"
    EDITOR = "editor", "Editor"
    VIEWER = "viewer", "Viewer"


class ProjectQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Projects the user owns or was invited to, each with the user's `role`."""
        membership = ProjectMember.objects.filter(project=OuterRef("pk"), user=user)
        return self.filter(Q(owner=user) | Exists(membership)).annotate(
            role=Case(
                When(owner=user, then=Value(Role.OWNER.value)),
                default=Subquery(membership.values("role")[:1]),
            )
        )


class Project(models.Model):
    """A software system and the requirements document written for it."""

    # Null only for projects created before the application had user accounts.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="projects",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=255)
    brief = models.TextField(blank=True, help_text="What the user told the AI about the system.")
    introduction = models.TextField(blank=True)
    overview = models.TextField(blank=True)
    is_sample = models.BooleanField(
        default=False, help_text="Filled with demo content instead of an AI response."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.name

    def role_for(self, user):
        """Return the user's role, or None when they have no access."""
        if self.owner_id == user.pk:
            return Role.OWNER
        return self.members.filter(user=user).values_list("role", flat=True).first()

    def can_edit(self, user):
        return self.role_for(user) in {Role.OWNER, Role.EDITOR}


class ProjectMember(models.Model):
    """Gives a user other than the owner access to a project."""

    project = models.ForeignKey(Project, related_name="members", on_delete=models.CASCADE)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="memberships", on_delete=models.CASCADE
    )
    role = models.CharField(
        max_length=10,
        choices=[(r.value, r.label) for r in (Role.EDITOR, Role.VIEWER)],
        default=Role.VIEWER,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["project", "user"], name="one_membership_per_user")
        ]

    def __str__(self):
        return f"{self.user} ({self.role}) in {self.project}"


class Requirement(models.Model):
    class Kind(models.TextChoices):
        FUNCTIONAL = "functional", "Functional"
        NON_FUNCTIONAL = "non_functional", "Non-functional"

    class Priority(models.TextChoices):
        HIGH = "High", "High"
        MEDIUM = "Medium", "Medium"
        LOW = "Low", "Low"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    CODE_PREFIXES = {Kind.FUNCTIONAL: "FR", Kind.NON_FUNCTIONAL: "NFR"}

    project = models.ForeignKey(Project, related_name="requirements", on_delete=models.CASCADE)
    kind = models.CharField(max_length=20, choices=Kind)
    code = models.CharField(max_length=255, blank=True)
    title = models.TextField()
    priority = models.CharField(max_length=10, choices=Priority, default=Priority.MEDIUM)
    depends_on = models.ManyToManyField(
        "self", symmetrical=False, related_name="dependents", blank=True
    )
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["project", "code"], name="unique_code_per_project")
        ]

    def __str__(self):
        return f"{self.code}: {self.title[:60]}"

    def dependency_codes(self):
        return sorted(item.code for item in self.depends_on.all())

    @classmethod
    def next_code(cls, project, kind):
        """Return the code after the highest one in the project, such as FR-07."""
        prefix = cls.CODE_PREFIXES[kind]
        codes = cls.objects.filter(project=project, code__startswith=f"{prefix}-")
        numbers = [
            int(number)
            for number in (
                code.removeprefix(f"{prefix}-") for code in codes.values_list("code", flat=True)
            )
            if number.isdecimal()
        ]
        return f"{prefix}-{max(numbers, default=0) + 1:02d}"


class Comment(models.Model):
    requirement = models.ForeignKey(Requirement, related_name="comments", on_delete=models.CASCADE)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="comments", on_delete=models.CASCADE
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.author} on {self.requirement.code}"


class ProjectVersion(models.Model):
    """The whole document as it was at one moment. A saved version never changes."""

    project = models.ForeignKey(Project, related_name="versions", on_delete=models.CASCADE)
    number = models.PositiveIntegerField()
    note = models.CharField(max_length=255, blank=True)
    snapshot = models.JSONField(help_text="Built by services.versions.take_snapshot.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="+", on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-number"]
        constraints = [
            models.UniqueConstraint(fields=["project", "number"], name="unique_version_number")
        ]

    def __str__(self):
        return f"{self.project} version {self.number}"


class SystemDesign(models.Model):
    """The proposed system for a project: its actors, parts, main flow and tables."""

    project = models.OneToOneField(Project, related_name="design", on_delete=models.CASCADE)
    content = models.JSONField(help_text="Built by services.design.clean_design.")
    is_sample = models.BooleanField(default=False)
    source = models.CharField(
        max_length=64, help_text="Fingerprint of the requirements it was made from."
    )
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Design of {self.project}"


class Activity(models.Model):
    """One line of a project's history. Rows are only ever added."""

    class Action(models.TextChoices):
        PROJECT_CREATED = "project_created", "created the project"
        PROJECT_UPDATED = "project_updated", "edited the document"
        REQUIREMENT_ADDED = "requirement_added", "added"
        REQUIREMENT_UPDATED = "requirement_updated", "changed"
        REQUIREMENT_DELETED = "requirement_deleted", "deleted"
        REQUIREMENTS_REVIEWED = "requirements_reviewed", "reviewed"
        COMMENTED = "commented", "commented on"
        VERSION_SAVED = "version_saved", "saved"
        DESIGN_CREATED = "design_created", "created the design"
        DESIGN_UPDATED = "design_updated", "changed the tables"
        MEMBER_ADDED = "member_added", "added to the team"
        MEMBER_UPDATED = "member_updated", "changed the role of"
        MEMBER_REMOVED = "member_removed", "removed from the team"

    project = models.ForeignKey(Project, related_name="activities", on_delete=models.CASCADE)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="+", on_delete=models.SET_NULL, null=True
    )
    action = models.CharField(max_length=30, choices=Action)
    # Plain text, so the line still makes sense after the requirement is deleted.
    target = models.CharField(max_length=255, blank=True)
    changes = models.JSONField(default=dict, help_text='{"field": [old, new]}')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "activities"

    def __str__(self):
        return f"{self.actor} {self.get_action_display()} {self.target}".strip()

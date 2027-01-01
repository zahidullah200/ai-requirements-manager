from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Activity, Comment, Project, ProjectMember, ProjectVersion, Requirement, Role
from .services.design import COLUMN_TYPES, COMPONENT_KINDS, identifier
from .services.quality import reaches
from .services.srs_generator import DETAIL_LEVELS

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def validate(self, attrs):
        candidate = User(username=attrs["username"], email=attrs.get("email", ""))
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class AuthResponseSerializer(serializers.Serializer):
    token = serializers.CharField()
    user = UserSerializer()


class GenerateProjectSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    brief = serializers.CharField(max_length=4000, required=False, allow_blank=True, default="")
    detail = serializers.ChoiceField(
        choices=list(DETAIL_LEVELS),
        default="standard",
        help_text="How many requirements to write: about 20, 40 or 65.",
    )


class RequirementCodesField(serializers.ListField):
    """Shows related requirements as codes, such as ["FR-01", "FR-02"]."""

    child = serializers.CharField(max_length=255)

    def to_representation(self, requirements):
        return sorted(item.code for item in requirements.all())


class RequirementSerializer(serializers.ModelSerializer):
    depends_on = RequirementCodesField(required=False)
    comment_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Requirement
        fields = [
            "id",
            "project",
            "kind",
            "code",
            "title",
            "priority",
            "depends_on",
            "status",
            "comment_count",
            "created_at",
            "updated_at",
        ]
        # Replaced by validate(), which also fills in blank codes.
        validators = []

    def validate_project(self, project):
        user = self.context["request"].user
        if project.role_for(user) is None:
            raise serializers.ValidationError("Project not found.")
        if not project.can_edit(user):
            raise serializers.ValidationError("Your role does not allow changes to this project.")
        if self.instance and self.instance.project_id != project.pk:
            raise serializers.ValidationError("A requirement cannot move to another project.")
        return project

    def validate_kind(self, kind):
        if self.instance and self.instance.kind != kind:
            raise serializers.ValidationError("The type of a requirement cannot change.")
        return kind

    def validate(self, attrs):
        project = attrs.get("project") or self.instance.project
        kind = attrs.get("kind") or self.instance.kind
        if "code" in attrs or not self.instance:
            # A blank code means "give it the next number".
            attrs["code"] = attrs.get("code") or Requirement.next_code(project, kind)
            same_code = Requirement.objects.filter(project=project, code__iexact=attrs["code"])
            if self.instance:
                same_code = same_code.exclude(pk=self.instance.pk)
            if same_code.exists():
                raise serializers.ValidationError(
                    {"code": "This code is already used in the project."}
                )
        if "depends_on" in attrs:
            attrs["depends_on"] = self.find_dependencies(project, attrs["depends_on"])
        return attrs

    def find_dependencies(self, project, codes):
        """Turn codes into requirements of the same project, and refuse a new loop."""
        by_code = {item.code.upper(): item for item in project.requirements.all()}
        found = {}
        for code in codes:
            item = by_code.get(code.upper())
            if item is None:
                raise serializers.ValidationError(
                    {"depends_on": f"{code} does not exist in this project."}
                )
            if item == self.instance:
                raise serializers.ValidationError(
                    {"depends_on": "A requirement cannot depend on itself."}
                )
            found[item.pk] = item
        if self.instance:
            links = Requirement.depends_on.through.objects.filter(from_requirement__project=project)
            graph = {}
            for start, end in links.values_list("from_requirement_id", "to_requirement_id"):
                graph.setdefault(start, []).append(end)
            # Links that exist already may stay, so an older loop does not block other edits.
            for pk in found.keys() - set(graph.get(self.instance.pk, ())):
                if reaches(graph, [pk], self.instance.pk):
                    raise serializers.ValidationError(
                        {"depends_on": f"{found[pk].code} already depends on this requirement."}
                    )
        return list(found.values())


class BulkStatusSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=500)
    status = serializers.ChoiceField(choices=Requirement.Status.choices)


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "author", "text", "created_at"]


class MemberSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")

    class Meta:
        model = ProjectMember
        fields = ["id", "username", "role", "created_at"]

    def validate_username(self, username):
        if self.instance:
            raise serializers.ValidationError("Remove this person and add the other one.")
        user = User.objects.filter(username=username).first()
        if user is None:
            raise serializers.ValidationError("No user has this username.")
        project = self.context["project"]
        if project.role_for(user):
            raise serializers.ValidationError("This person is already on the team.")
        return user

    def create(self, validated_data):
        user = validated_data.pop("user")["username"]
        return ProjectMember.objects.create(user=user, **validated_data)


class ActorSerializer(serializers.Serializer):
    name = serializers.CharField()
    description = serializers.CharField()


class UseCaseSerializer(serializers.Serializer):
    name = serializers.CharField()
    actors = serializers.ListField(child=serializers.CharField())
    requirements = serializers.ListField(child=serializers.CharField())


class ComponentSerializer(serializers.Serializer):
    name = serializers.CharField()
    kind = serializers.ChoiceField(choices=COMPONENT_KINDS)
    description = serializers.CharField()
    uses = serializers.ListField(child=serializers.CharField())


class FlowStepSerializer(serializers.Serializer):
    source = serializers.CharField()
    target = serializers.CharField()
    message = serializers.CharField()


class NameField(serializers.CharField):
    """A table or column name in snake_case. "Due date" becomes due_date."""

    def to_internal_value(self, data):
        name = identifier(super().to_internal_value(data))
        if not name and not self.allow_blank:
            raise serializers.ValidationError("Use letters, numbers and underscores for names.")
        return name


class ColumnSerializer(serializers.Serializer):
    name = NameField(max_length=100)
    type = serializers.ChoiceField(choices=COLUMN_TYPES)
    primary_key = serializers.BooleanField(default=False)
    unique = serializers.BooleanField(default=False)
    nullable = serializers.BooleanField(default=False)
    references = NameField(max_length=100, allow_blank=True, default="")


class TableSerializer(serializers.Serializer):
    name = NameField(max_length=100)
    description = serializers.CharField(max_length=255, allow_blank=True, default="")
    columns = ColumnSerializer(many=True, allow_empty=False, max_length=40)

    def validate(self, table):
        names = [column["name"] for column in table["columns"]]
        for name in names:
            if names.count(name) > 1:
                raise serializers.ValidationError(
                    f"The table {table['name']} has two columns named {name}."
                )
        return table


class TablesSerializer(serializers.Serializer):
    tables = TableSerializer(many=True, max_length=40)

    def validate_tables(self, tables):
        names = [table["name"] for table in tables]
        for table in tables:
            if names.count(table["name"]) > 1:
                raise serializers.ValidationError(f"There are two tables named {table['name']}.")
            for column in table["columns"]:
                if column["references"] and column["references"] not in names:
                    raise serializers.ValidationError(
                        f"{table['name']}.{column['name']} refers to {column['references']}, "
                        "which does not exist."
                    )
        return tables


class DesignContentSerializer(serializers.Serializer):
    summary = serializers.CharField()
    actors = ActorSerializer(many=True)
    use_cases = UseCaseSerializer(many=True)
    components = ComponentSerializer(many=True)
    flow = FlowStepSerializer(many=True)
    tables = TableSerializer(many=True)


class SavedDesignSerializer(DesignContentSerializer):
    is_sample = serializers.BooleanField()


class DesignSerializer(serializers.Serializer):
    """Every field is null while the project has no design."""

    content = DesignContentSerializer(allow_null=True)
    is_sample = serializers.BooleanField(allow_null=True)
    is_outdated = serializers.BooleanField(
        allow_null=True, help_text="The requirements changed after the design was made."
    )
    uncovered = serializers.ListField(
        child=serializers.CharField(),
        allow_null=True,
        help_text="Functional requirements that no use case covers.",
    )
    sql = serializers.CharField(allow_null=True)
    django_models = serializers.CharField(allow_null=True)
    created_at = serializers.DateTimeField(allow_null=True)


class SnapshotRequirementSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    kind = serializers.ChoiceField(choices=Requirement.Kind.choices)
    code = serializers.CharField()
    title = serializers.CharField()
    priority = serializers.ChoiceField(choices=Requirement.Priority.choices)
    depends_on = serializers.ListField(child=serializers.CharField())
    status = serializers.ChoiceField(choices=Requirement.Status.choices)


class SnapshotSerializer(serializers.Serializer):
    name = serializers.CharField()
    introduction = serializers.CharField()
    overview = serializers.CharField()
    is_sample = serializers.BooleanField()
    requirements = SnapshotRequirementSerializer(many=True)
    # Versions saved before the design feature existed have no design.
    design = SavedDesignSerializer(allow_null=True, default=None)


class VersionSerializer(serializers.ModelSerializer):
    created_by = serializers.CharField(source="created_by.username", default=None, read_only=True)
    requirement_count = serializers.SerializerMethodField()
    accepted_count = serializers.SerializerMethodField()

    class Meta:
        model = ProjectVersion
        fields = [
            "id",
            "number",
            "note",
            "created_by",
            "created_at",
            "requirement_count",
            "accepted_count",
        ]
        read_only_fields = ["number"]

    def get_requirement_count(self, version) -> int:
        return len(version.snapshot["requirements"])

    def get_accepted_count(self, version) -> int:
        return sum(item["status"] == "accepted" for item in version.snapshot["requirements"])


class VersionDetailSerializer(VersionSerializer):
    snapshot = SnapshotSerializer(read_only=True)

    class Meta(VersionSerializer.Meta):
        fields = [*VersionSerializer.Meta.fields, "snapshot"]


class CodeAndTitleSerializer(serializers.Serializer):
    code = serializers.CharField()
    title = serializers.CharField()


class ChangedRequirementSerializer(serializers.Serializer):
    code = serializers.CharField()
    changes = serializers.DictField(child=serializers.ListField(child=serializers.CharField()))


class ComparisonSerializer(serializers.Serializer):
    document = serializers.ListField(child=serializers.CharField())
    added = CodeAndTitleSerializer(many=True)
    removed = CodeAndTitleSerializer(many=True)
    changed = ChangedRequirementSerializer(many=True)


class ActivitySerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.username", default=None, read_only=True)

    class Meta:
        model = Activity
        fields = ["id", "actor", "action", "target", "changes", "created_at"]


class QualityIssueSerializer(serializers.Serializer):
    requirement = serializers.IntegerField()
    code = serializers.CharField()
    rule = serializers.CharField()
    message = serializers.CharField()


class QualityReportSerializer(serializers.Serializer):
    score = serializers.IntegerField(allow_null=True)
    checked = serializers.IntegerField()
    issues = QualityIssueSerializer(many=True)


class ProjectSerializer(serializers.ModelSerializer):
    """A project in a list, with its review progress."""

    owner = serializers.CharField(source="owner.username", read_only=True)
    role = serializers.ChoiceField(choices=Role.choices, read_only=True)
    requirement_count = serializers.IntegerField(read_only=True, default=0)
    accepted_count = serializers.IntegerField(read_only=True, default=0)
    rejected_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "owner",
            "role",
            "brief",
            "introduction",
            "overview",
            "is_sample",
            "requirement_count",
            "accepted_count",
            "rejected_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["is_sample"]


class ProjectDetailSerializer(ProjectSerializer):
    """A single project, including every requirement."""

    requirements = RequirementSerializer(many=True, read_only=True)

    class Meta(ProjectSerializer.Meta):
        fields = [*ProjectSerializer.Meta.fields, "requirements"]

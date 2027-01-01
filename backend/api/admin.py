from django.contrib import admin

from .models import (
    Activity,
    Comment,
    Project,
    ProjectMember,
    ProjectVersion,
    Requirement,
    SystemDesign,
)

admin.site.site_header = "AI Requirements Generator"
admin.site.site_title = "AI Requirements Generator"
admin.site.index_title = "Administration"


class MemberInline(admin.TabularInline):
    model = ProjectMember
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "is_sample", "created_at"]
    list_filter = ["is_sample", "created_at"]
    search_fields = ["name", "owner__username"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [MemberInline]


@admin.register(Requirement)
class RequirementAdmin(admin.ModelAdmin):
    list_display = ["code", "title", "kind", "priority", "status", "project"]
    list_filter = ["kind", "priority", "status"]
    list_select_related = ["project"]
    search_fields = ["code", "title", "project__name"]
    autocomplete_fields = ["depends_on"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["requirement", "author", "text", "created_at"]
    list_select_related = ["requirement", "author"]


@admin.register(SystemDesign)
class SystemDesignAdmin(admin.ModelAdmin):
    list_display = ["project", "is_sample", "created_at", "updated_at"]
    list_select_related = ["project"]


class ReadOnlyAdmin(admin.ModelAdmin):
    """For records that the admin can read but not change."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(ProjectVersion)
class ProjectVersionAdmin(ReadOnlyAdmin):
    list_display = ["project", "number", "note", "created_by", "created_at"]
    list_select_related = ["project", "created_by"]


@admin.register(Activity)
class ActivityAdmin(ReadOnlyAdmin):
    list_display = ["created_at", "project", "actor", "action", "target"]
    list_filter = ["action"]
    list_select_related = ["project", "actor"]

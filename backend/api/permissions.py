from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Project, Role


class ProjectRolePermission(BasePermission):
    """Viewers read, editors also write, and only the owner deletes the project.

    People without any role never get this far: the querysets hide the project
    from them, so they see a 404 that does not reveal it exists.
    """

    message = "Your role in this project does not allow this."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if isinstance(obj, Project):
            role = obj.role_for(request.user)
            if request.method == "DELETE":
                return role == Role.OWNER
            return role in {Role.OWNER, Role.EDITOR}
        return obj.project.can_edit(request.user)

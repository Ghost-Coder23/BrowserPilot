from rest_framework.permissions import BasePermission


class IsWorkspaceMember(BasePermission):
    message = "You do not have access to this workspace."

    def has_permission(self, request, view):
        workspace_id = view.kwargs.get("workspace_id")
        if not workspace_id or not request.user.is_authenticated:
            return False
        return request.user.workspace_memberships.filter(workspace_id=workspace_id).exists()

from rest_framework.permissions import BasePermission


class CanManageTests(BasePermission):
    message = "You do not have permission to manage tests in this workspace."

    def has_permission(self, request, view):
        membership = request.user.workspace_memberships.filter(
            workspace_id=view.kwargs.get("workspace_id")
        ).first()
        if not membership:
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return membership.role in ("owner", "admin", "developer", "business")

from urllib.parse import urlsplit

from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError

from workspaces.models import Workspace
from workspaces.permissions import IsWorkspaceMember
from .models import Project, ProjectEnvironment
from .permissions import CanManageWorkspaceProjects
from .serializers import ProjectEnvironmentSerializer, ProjectSerializer


class WorkspaceScopedMixin:
    permission_classes = [permissions.IsAuthenticated, IsWorkspaceMember, CanManageWorkspaceProjects]

    def get_workspace(self):
        return get_object_or_404(
            Workspace.objects.filter(memberships__user=self.request.user).distinct(),
            pk=self.kwargs["workspace_id"],
        )

    def get_queryset(self):
        return Project.objects.filter(workspace=self.get_workspace()).prefetch_related("allowed_domains", "environments")

    def perform_create(self, serializer):
        serializer.save(workspace=self.get_workspace(), created_by=self.request.user)


class ProjectListCreateView(WorkspaceScopedMixin, generics.ListCreateAPIView):
    serializer_class = ProjectSerializer


class ProjectDetailView(WorkspaceScopedMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProjectSerializer
    lookup_url_kwarg = "project_id"

    def perform_destroy(self, instance):
        role = self.request.user.workspace_memberships.get(workspace=instance.workspace).role
        if role not in ("owner", "admin"):
            raise PermissionDenied("Only workspace owners and admins may delete projects.")
        instance.delete()


class EnvironmentListCreateView(generics.ListCreateAPIView):
    serializer_class = ProjectEnvironmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsWorkspaceMember, CanManageWorkspaceProjects]

    def get_project(self):
        return get_object_or_404(
            Project.objects.filter(
                workspace__memberships__user=self.request.user,
                workspace_id=self.kwargs["workspace_id"],
            ),
            pk=self.kwargs["project_id"],
        )

    def get_queryset(self):
        return ProjectEnvironment.objects.filter(project=self.get_project())

    def perform_create(self, serializer):
        project = self.get_project()
        requested_host = (urlsplit(serializer.validated_data["base_url"]).hostname or "").lower().rstrip(".")
        allowed_hosts = set(project.allowed_domains.values_list("hostname", flat=True))
        if requested_host not in allowed_hosts:
            raise ValidationError({"base_url": "This hostname is not in the project's allowed-domain list."})
        serializer.save(project=project)

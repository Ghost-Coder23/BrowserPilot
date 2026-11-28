from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from workspaces.models import Workspace
from workspaces.permissions import IsWorkspaceMember
from .models import Project, ProjectEnvironment, ProjectSecret
from .permissions import CanManageWorkspaceProjects
from .vault import encrypt_secret, validate_alias


class EnvironmentSecretMixin:
    permission_classes = [permissions.IsAuthenticated, IsWorkspaceMember, CanManageWorkspaceProjects]

    def get_environment(self):
        workspace = get_object_or_404(
            Workspace.objects.filter(memberships__user=self.request.user).distinct(),
            pk=self.kwargs["workspace_id"],
        )
        project = get_object_or_404(Project.objects.filter(workspace=workspace), pk=self.kwargs["project_id"])
        return get_object_or_404(ProjectEnvironment, project=project, pk=self.kwargs["environment_id"])


class EnvironmentSecretListCreateView(EnvironmentSecretMixin, APIView):
    def get(self, request, workspace_id, project_id, environment_id):
        environment = self.get_environment()
        secrets = ProjectSecret.objects.filter(environment=environment).order_by("name")
        return Response([{
            "id": str(secret.id),
            "name": secret.name,
            "created_at": secret.created_at,
            "updated_at": secret.updated_at,
        } for secret in secrets])

    def post(self, request, workspace_id, project_id, environment_id):
        environment = self.get_environment()
        try:
            name = validate_alias(request.data.get("name"))
            encrypted_value = encrypt_secret(request.data.get("value"))
        except ValueError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        except ImproperlyConfigured as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        secret, created = ProjectSecret.objects.update_or_create(
            environment=environment,
            name=name,
            defaults={"encrypted_value": encrypted_value, "updated_by": request.user},
        )
        return Response({
            "id": str(secret.id),
            "name": secret.name,
            "created_at": secret.created_at,
            "updated_at": secret.updated_at,
            "message": "Credential saved. Its value will not be returned again.",
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class EnvironmentSecretDetailView(EnvironmentSecretMixin, APIView):
    def delete(self, request, workspace_id, project_id, environment_id, secret_id):
        environment = self.get_environment()
        secret = get_object_or_404(ProjectSecret, environment=environment, pk=secret_id)
        secret.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

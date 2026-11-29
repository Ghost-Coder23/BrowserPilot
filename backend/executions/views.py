from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from projects.models import Project, ProjectEnvironment
from ai_planner.schemas import classify_sensitive_steps, trusted_execution_check
from workspaces.models import Workspace
from workspaces.permissions import IsWorkspaceMember
from tests_app.models import TestCase, TestVersion
from .models import ExecutionRun
from .permissions import CanRequestExecution
from .serializers import ExecutionRunSerializer


class WorkspaceExecutionMixin:
    permission_classes = [permissions.IsAuthenticated, IsWorkspaceMember, CanRequestExecution]

    def get_workspace(self):
        return get_object_or_404(
            Workspace.objects.filter(memberships__user=self.request.user).distinct(),
            pk=self.kwargs["workspace_id"],
        )

    def get_project(self):
        return get_object_or_404(Project.objects.filter(workspace=self.get_workspace()), pk=self.kwargs["project_id"])


class ExecutionRunListCreateView(WorkspaceExecutionMixin, generics.ListCreateAPIView):
    serializer_class = ExecutionRunSerializer

    def get_queryset(self):
        return ExecutionRun.objects.filter(
            workspace=self.get_workspace(), project=self.get_project()
        ).select_related("project", "test_case", "test_version", "requested_by", "environment")

    def create(self, request, *args, **kwargs):
        version_id = request.data.get("test_version")
        if not version_id:
            raise ValidationError({"test_version": "Choose a published test version to execute."})
        version = get_object_or_404(
            TestVersion.objects.select_related("test_case"),
            pk=version_id,
            test_case__workspace=self.get_workspace(),
            test_case__project=self.get_project(),
        )
        project = self.get_project()
        if project.status != Project.Status.ACTIVE:
            raise ValidationError({"detail": "Only active projects can be executed."})
        if version.test_case.status == TestCase.Status.ARCHIVED:
            raise ValidationError("Archived tests cannot be executed.")
        environment_id = request.data.get("environment_id")
        environment = get_object_or_404(ProjectEnvironment, project=project, pk=environment_id) if environment_id else project.environments.filter(is_default=True).first()
        environment_type = environment.environment_type if environment else project.environment
        sensitive_steps = classify_sensitive_steps(version.spec.get("steps", []))
        reusable_instruction = " ".join((version.title, version.description, version.test_case.title, version.test_case.description))
        allowed, reason = trusted_execution_check(reusable_instruction, sensitive_steps, environment_type)
        if not allowed:
            raise ValidationError({"detail": reason, "sensitive_steps": sensitive_steps})
        run = ExecutionRun.objects.create(
            workspace=self.get_workspace(),
            project=project,
            test_case=version.test_case,
            test_version=version,
            requested_by=request.user,
            environment=environment,
        )
        return Response(self.get_serializer(run).data, status=status.HTTP_201_CREATED)


class ExecutionRunDetailView(WorkspaceExecutionMixin, generics.RetrieveAPIView):
    serializer_class = ExecutionRunSerializer
    lookup_url_kwarg = "run_id"

    def get_queryset(self):
        return ExecutionRun.objects.filter(
            workspace=self.get_workspace(), project=self.get_project()
        ).select_related("project", "test_case", "test_version", "requested_by")


class ExecutionArtifactView(WorkspaceExecutionMixin, APIView):
    def get(self, request, workspace_id, project_id, run_id, filename):
        run = get_object_or_404(
            ExecutionRun.objects.filter(
                workspace=self.get_workspace(), project=self.get_project()
            ),
            pk=run_id,
        )
        allowed = set(run.result.get("artifact_names", []))
        if filename not in allowed or Path(filename).name != filename:
            raise Http404
        artifact_path = Path(settings.MEDIA_ROOT) / "browserpilot-runs" / str(run.id) / filename
        if not artifact_path.is_file():
            raise Http404
        content_type = "video/webm" if artifact_path.suffix.lower() == ".webm" else "image/png"
        if content_type == "video/webm":
            file_size = artifact_path.stat().st_size
            range_header = request.headers.get("Range")
            if range_header:
                try:
                    unit, value = range_header.split("=", 1)
                    if unit != "bytes" or "," in value:
                        raise ValueError
                    start_text, end_text = value.split("-", 1)
                    if start_text:
                        start = int(start_text)
                        end = min(int(end_text), file_size - 1) if end_text else file_size - 1
                    else:
                        length = int(end_text)
                        start, end = max(file_size - length, 0), file_size - 1
                    if start < 0 or end < start or start >= file_size:
                        raise ValueError
                except (ValueError, TypeError):
                    return HttpResponse(status=416, headers={"Content-Range": f"bytes */{file_size}"})
                with artifact_path.open("rb") as video_file:
                    video_file.seek(start)
                    payload = video_file.read(end - start + 1)
                response = HttpResponse(payload, status=206, content_type=content_type)
                response["Content-Range"] = f"bytes {start}-{end}/{file_size}"
                response["Content-Length"] = str(len(payload))
            else:
                response = FileResponse(artifact_path.open("rb"), content_type=content_type, filename=filename)
            response["Accept-Ranges"] = "bytes"
            return response
        return FileResponse(artifact_path.open("rb"), content_type=content_type, filename=filename)

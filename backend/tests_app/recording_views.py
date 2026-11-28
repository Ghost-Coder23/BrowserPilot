from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from projects.models import Project
from workspaces.models import Workspace
from workspaces.permissions import IsWorkspaceMember
from .models import TestCase
from .permissions import CanManageTests
from .recording import build_recorded_spec


class ImportRecordingView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsWorkspaceMember, CanManageTests]

    def post(self, request, workspace_id, project_id):
        workspace = get_object_or_404(Workspace.objects.filter(memberships__user=request.user).distinct(), pk=workspace_id)
        project = get_object_or_404(Project, workspace=workspace, pk=project_id)
        allowed_hosts = set(project.allowed_domains.values_list("hostname", flat=True))
        if not allowed_hosts:
            raise ValidationError({"project": "Add at least one allowed hostname before importing a recording."})
        spec = build_recorded_spec(request.data.get("events"), allowed_hosts)
        title = request.data.get("title") or f"Recorded workflow - {project.name}"
        if not isinstance(title, str) or not title.strip() or len(title) > 180:
            raise ValidationError({"title": "Title must contain 1 to 180 characters."})
        if TestCase.objects.filter(project=project, title=title.strip()).exists():
            raise ValidationError({"title": "A test with this title already exists in the project."})
        test_case = TestCase.objects.create(
            workspace=workspace, project=project, title=title.strip(),
            description="Created from a BrowserPilot browser recording. Review selectors and replace placeholder values before publishing.",
            status=TestCase.Status.DRAFT, draft_spec=spec, created_by=request.user,
        )
        from .serializers import TestCaseSerializer
        return Response(TestCaseSerializer(test_case).data, status=status.HTTP_201_CREATED)

from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from projects.models import Project
from workspaces.models import Workspace
from workspaces.permissions import IsWorkspaceMember
from tests_app.permissions import CanManageTests

from .provider import generate_plan
from .schemas import validate_plan
from .serializers import PlanRequestSerializer


class AIPlanView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsWorkspaceMember, CanManageTests]

    def post(self, request, workspace_id, project_id):
        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        workspace = get_object_or_404(
            Workspace.objects.filter(memberships__user=request.user).distinct(),
            pk=workspace_id,
        )
        project = get_object_or_404(
            Project.objects.filter(workspace=workspace).prefetch_related("allowed_domains"),
            pk=project_id,
        )
        generated = generate_plan(
            instruction=serializer.validated_data["instruction"],
            project=project,
            page_context=serializer.validated_data.get("page_context", ""),
            mode=serializer.validated_data["mode"],
        )
        validated = validate_plan(generated, project)
        sensitive = validated.pop("sensitive_steps")
        questions = validated.pop("questions")
        ready = not questions and bool(validated["spec"]["steps"])
        return Response({
            "mode": serializer.validated_data["mode"],
            "approval_policy": "trusted",
            "execution_policy": "trusted_with_sensitive_action_gate",
            "ready_for_review": ready,
            "questions": questions,
            "summary": validated["summary"],
            "spec": validated["spec"],
            "sensitive_steps": sensitive,
            "eligible_for_trusted_execution": ready and not sensitive,
            "execution_available": False,
            "message": (
                "Plan generated. Review it before execution."
                if ready else "More information is required before this plan can be executed."
            ),
        }, status=status.HTTP_200_OK)

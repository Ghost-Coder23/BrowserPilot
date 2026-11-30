from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from projects.models import Project
from workspaces.models import Workspace
from workspaces.permissions import IsWorkspaceMember
from .models import TestCase, TestVersion
from .serializers import TestCaseSerializer, TestVersionSerializer
from .spec import validate_test_spec
from .permissions import CanManageTests


class WorkspaceTestMixin:
    permission_classes = [permissions.IsAuthenticated, IsWorkspaceMember, CanManageTests]

    def get_workspace(self):
        return get_object_or_404(
            Workspace.objects.filter(memberships__user=self.request.user).distinct(),
            pk=self.kwargs["workspace_id"],
        )

    def get_project(self):
        return get_object_or_404(Project.objects.filter(workspace=self.get_workspace()), pk=self.kwargs["project_id"])

    def get_queryset(self):
        return TestCase.objects.filter(
            workspace=self.get_workspace(), project=self.get_project()
        ).select_related("project", "current_version").prefetch_related("versions")


class TestCaseListCreateView(WorkspaceTestMixin, generics.ListCreateAPIView):
    serializer_class = TestCaseSerializer

    def perform_create(self, serializer):
        serializer.save(
            workspace=self.get_workspace(),
            project=self.get_project(),
            created_by=self.request.user,
        )


class TestCaseDetailView(WorkspaceTestMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TestCaseSerializer
    lookup_url_kwarg = "test_id"

    def perform_update(self, serializer):
        if self.get_object().status == TestCase.Status.ARCHIVED:
            raise ValidationError("Archived tests are read-only.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.versions.exists():
            raise ValidationError("A test with published versions cannot be deleted. Archive it instead.")
        instance.delete()


class PublishTestView(WorkspaceTestMixin, APIView):
    @transaction.atomic
    def post(self, request, workspace_id, project_id, test_id):
        test_case = get_object_or_404(self.get_queryset(), pk=test_id)
        if test_case.status == TestCase.Status.ARCHIVED:
            raise ValidationError("Archived tests cannot be published.")
        spec = validate_test_spec(test_case.draft_spec)
        latest = test_case.versions.order_by("-number").first()
        version = TestVersion.objects.create(
            test_case=test_case,
            number=(latest.number + 1) if latest else 1,
            title=test_case.title,
            description=test_case.description,
            spec=spec,
            published_by=request.user,
        )
        test_case.current_version = version
        test_case.status = TestCase.Status.PUBLISHED
        test_case.save(update_fields=["current_version", "status", "updated_at"])
        return Response(TestVersionSerializer(version).data, status=status.HTTP_201_CREATED)


class TestVersionListView(WorkspaceTestMixin, generics.ListAPIView):
    serializer_class = TestVersionSerializer

    def get_queryset(self):
        test_case = get_object_or_404(self.get_queryset_base(), pk=self.kwargs["test_id"])
        return TestVersion.objects.filter(test_case=test_case).select_related("published_by")

    def get_queryset_base(self):
        return TestCase.objects.filter(
            workspace=self.get_workspace(), project=self.get_project()
        )



class ArchiveTestView(WorkspaceTestMixin, APIView):
    @transaction.atomic
    def post(self, request, workspace_id, project_id, test_id):
        test_case = get_object_or_404(self.get_queryset(), pk=test_id)
        test_case.status = TestCase.Status.ARCHIVED
        test_case.save(update_fields=["status", "updated_at"])
        return Response(TestCaseSerializer(test_case).data, status=status.HTTP_200_OK)


class TestSuiteListCreateView(WorkspaceTestMixin, generics.ListCreateAPIView):
    from .models import TestSuite
    from .serializers import TestSuiteSerializer
    serializer_class = TestSuiteSerializer

    def get_queryset(self):
        from .models import TestSuite
        return TestSuite.objects.filter(
            workspace=self.get_workspace(), project=self.get_project()
        ).select_related("project", "created_by").prefetch_related(
            "items__test_version__test_case"
        )

    def perform_create(self, serializer):
        serializer.save(
            workspace=self.get_workspace(),
            project=self.get_project(),
            created_by=self.request.user,
        )


class TestSuiteDetailView(WorkspaceTestMixin, generics.RetrieveUpdateDestroyAPIView):
    from .models import TestSuite
    from .serializers import TestSuiteSerializer
    serializer_class = TestSuiteSerializer
    lookup_url_kwarg = "suite_id"

    def get_queryset(self):
        from .models import TestSuite
        return TestSuite.objects.filter(
            workspace=self.get_workspace(), project=self.get_project()
        ).select_related("project", "created_by").prefetch_related(
            "items__test_version__test_case"
        )

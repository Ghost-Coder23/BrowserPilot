from django.db import transaction
from rest_framework import serializers

from projects.models import Project
from .models import Workspace, WorkspaceMembership


class WorkspaceSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Workspace
        fields = ["id", "name", "slug", "plan", "role", "created_at"]
        read_only_fields = ["id", "slug", "plan", "role", "created_at"]

    def get_role(self, obj):
        request = self.context.get("request")
        if not request:
            return None
        membership = obj.memberships.filter(user=request.user).only("role").first()
        return membership.role if membership else None

    def create(self, validated_data):
        request = self.context["request"]
        with transaction.atomic():
            workspace = Workspace.objects.create(created_by=request.user, **validated_data)
            WorkspaceMembership.objects.create(
                workspace=workspace, user=request.user, role=WorkspaceMembership.Role.OWNER
            )
        return workspace


class ProjectSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["id", "name", "application_url", "environment", "status", "created_at"]

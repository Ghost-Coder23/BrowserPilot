from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers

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
        base_slug = slugify(validated_data["name"])[:120] or "workspace"
        slug = base_slug
        suffix = 2
        while Workspace.objects.filter(slug=slug).exists():
            slug = f"{base_slug[:130]}-{suffix}"
            suffix += 1
        with transaction.atomic():
            workspace = Workspace.objects.create(
                created_by=request.user, slug=slug, **validated_data
            )
            WorkspaceMembership.objects.create(
                workspace=workspace, user=request.user, role=WorkspaceMembership.Role.OWNER
            )
        return workspace

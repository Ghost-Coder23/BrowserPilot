from django.urls import include, path
from projects.views import ProjectDetailView, ProjectListCreateView, EnvironmentListCreateView
from .views import WorkspaceListCreateView

urlpatterns = [
    path("", WorkspaceListCreateView.as_view(), name="workspace-list-create"),
    path("<uuid:workspace_id>/projects/", ProjectListCreateView.as_view(), name="project-list-create"),
    path("<uuid:workspace_id>/projects/<uuid:project_id>/", ProjectDetailView.as_view(), name="project-detail"),
    path("<uuid:workspace_id>/projects/<uuid:project_id>/environments/", EnvironmentListCreateView.as_view(), name="environment-list-create"),
    path("<uuid:workspace_id>/projects/<uuid:project_id>/tests/", include("tests_app.urls")),
]

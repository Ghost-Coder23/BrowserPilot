from django.urls import path
from .views import ExecutionArtifactView, ExecutionRunDetailView, ExecutionRunListCreateView

urlpatterns = [
    path("", ExecutionRunListCreateView.as_view(), name="execution-list-create"),
    path("<uuid:run_id>/", ExecutionRunDetailView.as_view(), name="execution-detail"),
    path("<uuid:run_id>/artifacts/<str:filename>/", ExecutionArtifactView.as_view(), name="execution-artifact"),
]

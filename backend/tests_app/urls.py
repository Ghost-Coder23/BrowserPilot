from django.urls import path
from .views import ArchiveTestView, TestCaseDetailView, TestCaseListCreateView, PublishTestView, TestVersionListView
from .recording_views import ImportRecordingView

urlpatterns = [
    path("recordings/import/", ImportRecordingView.as_view(), name="recording-import"),
    path("", TestCaseListCreateView.as_view(), name="test-list-create"),
    path("<uuid:test_id>/", TestCaseDetailView.as_view(), name="test-detail"),
    path("<uuid:test_id>/publish/", PublishTestView.as_view(), name="test-publish"),
    path("<uuid:test_id>/archive/", ArchiveTestView.as_view(), name="test-archive"),
    path("<uuid:test_id>/versions/", TestVersionListView.as_view(), name="test-versions"),
]

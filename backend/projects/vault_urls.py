from django.urls import path

from .vault_views import EnvironmentSecretDetailView, EnvironmentSecretListCreateView

urlpatterns = [
    path("environments/<uuid:environment_id>/secrets/", EnvironmentSecretListCreateView.as_view(), name="environment-secrets"),
    path("environments/<uuid:environment_id>/secrets/<uuid:secret_id>/", EnvironmentSecretDetailView.as_view(), name="environment-secret-detail"),
]

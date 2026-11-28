from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

from config.auth_views import CurrentUserView
from config.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health, name="health"),
    path("api/v1/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/v1/auth/token/blacklist/", TokenBlacklistView.as_view(), name="token_blacklist"),
    path("api/v1/auth/me/", CurrentUserView.as_view(), name="current-user"),
    path("api/v1/workspaces/", include("workspaces.urls")),
    path("api/v1/workspaces/<uuid:workspace_id>/projects/<uuid:project_id>/", include("projects.vault_urls")),
    path("api/v1/workspaces/<uuid:workspace_id>/projects/<uuid:project_id>/ai/", include("ai_planner.urls")),
    path("api/v1/workspaces/<uuid:workspace_id>/projects/<uuid:project_id>/", include("projects.vault_urls")),
    path("api/v1/workspaces/<uuid:workspace_id>/projects/<uuid:project_id>/runs/", include("executions.urls")),
]

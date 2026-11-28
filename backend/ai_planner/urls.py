from django.urls import path

from .views import AIPlanView

urlpatterns = [
    path("plan/", AIPlanView.as_view(), name="ai-plan"),
]

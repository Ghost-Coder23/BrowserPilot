from django.urls import path

from .views import AIExecuteTaskView, AIObserveView, AIPlanView

urlpatterns = [
    path("observe/", AIObserveView.as_view(), name="ai-observe"),
    path("plan/", AIPlanView.as_view(), name="ai-plan"),
    path("execute/", AIExecuteTaskView.as_view(), name="ai-execute"),
]

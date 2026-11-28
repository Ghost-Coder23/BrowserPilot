from django.contrib import admin
from .models import AllowedDomain, Project, ProjectEnvironment

admin.site.register(Project)
admin.site.register(AllowedDomain)
admin.site.register(ProjectEnvironment)

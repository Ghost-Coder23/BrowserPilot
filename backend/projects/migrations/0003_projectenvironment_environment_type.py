from django.db import migrations, models


def copy_project_environment_type(apps, schema_editor):
    ProjectEnvironment = apps.get_model("projects", "ProjectEnvironment")
    for environment in ProjectEnvironment.objects.select_related("project").filter(is_default=True):
        environment.environment_type = environment.project.environment
        environment.save(update_fields=["environment_type"])


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0002_projectsecret"),
    ]

    operations = [
        migrations.AddField(
            model_name="projectenvironment",
            name="environment_type",
            field=models.CharField(
                choices=[("development", "Development"), ("staging", "Staging"), ("production", "Production")],
                default="staging",
                max_length=20,
            ),
        ),
        migrations.RunPython(copy_project_environment_type, migrations.RunPython.noop),
    ]

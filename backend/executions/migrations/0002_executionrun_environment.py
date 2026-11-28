from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0002_projectsecret"),
        ("executions", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="executionrun",
            name="environment",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="execution_runs", to="projects.projectenvironment"),
        ),
    ]

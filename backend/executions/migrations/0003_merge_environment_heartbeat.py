from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("executions", "0002_executionrun_environment"),
        ("executions", "0002_executionrun_heartbeat_at"),
    ]

    operations = []

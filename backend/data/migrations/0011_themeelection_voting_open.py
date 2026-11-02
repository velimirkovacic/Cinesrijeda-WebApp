from django.db import migrations, models


def preserve_open_ballots(apps, schema_editor):
    """Keep proposal editing locked for elections with existing ballots."""
    election = apps.get_model("data", "ThemeElection")
    election.objects.filter(finalized_at__isnull=True, ballots__isnull=False).update(voting_open=True)


class Migration(migrations.Migration):
    dependencies = [
        ("data", "0010_themeelection_themeproposal_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="themeelection",
            name="voting_open",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(preserve_open_ballots, migrations.RunPython.noop),
        # Reminder scheduling was removed; retain 0010's history for existing databases.
        migrations.DeleteModel(name="ThemeVoteReminder"),
    ]
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("data", "0008_film_poster"),
    ]

    operations = [
        # Existing proposers must be explicitly opted in before they can vote.
        migrations.AddField(
            model_name="proposer",
            name="can_vote",
            field=models.BooleanField(default=False),
        ),
    ]
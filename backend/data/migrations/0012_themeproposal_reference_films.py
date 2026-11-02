from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("data", "0011_themeelection_voting_open"),
    ]

    operations = [
        # Existing proposals receive an empty string; film references are optional.
        migrations.AddField(
            model_name="themeproposal",
            name="reference_films",
            field=models.TextField(blank=True),
        ),
    ]
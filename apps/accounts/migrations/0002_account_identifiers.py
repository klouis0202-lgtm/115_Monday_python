from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="private_username",
            field=models.CharField(blank=True, default="", max_length=254),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="legacy_username_login",
            field=models.BooleanField(default=False),
        ),
        migrations.CreateModel(
            name="LegacyLoginCutover",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("last_user_id", models.PositiveBigIntegerField()),
            ],
        ),
    ]

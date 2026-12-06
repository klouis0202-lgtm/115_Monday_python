from django.conf import settings
from django.db import migrations


def classify_existing_accounts(apps, schema_editor):
    alias = schema_editor.connection.alias
    cutovers = apps.get_model("accounts", "LegacyLoginCutover").objects.using(alias)
    if cutovers.filter(pk=1).exists():
        return

    users = apps.get_model(settings.AUTH_USER_MODEL).objects.using(alias)
    profiles = apps.get_model("accounts", "UserProfile").objects.using(alias)
    last_user_id = users.order_by("-pk").values_list("pk", flat=True).first() or 0
    cutovers.create(pk=1, last_user_id=last_user_id)
    profiles.filter(user_id__lte=last_user_id).update(legacy_username_login=True)

    pending = (
        users.filter(pk__lte=last_user_id, profile__isnull=True)
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    profile = profiles.model
    batch = []
    for user_id in pending.iterator(chunk_size=500):
        batch.append(profile(user_id=user_id, legacy_username_login=True))
        if len(batch) == 500:
            profiles.bulk_create(batch)
            batch.clear()
    profiles.bulk_create(batch)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_account_identifiers")]

    operations = [migrations.RunPython(classify_existing_accounts, migrations.RunPython.noop)]

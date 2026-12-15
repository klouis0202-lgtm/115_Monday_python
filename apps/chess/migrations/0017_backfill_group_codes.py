from secrets import choice

from django.db import IntegrityError, migrations, transaction


def backfill_group_codes(apps, schema_editor):
    groups = apps.get_model("chess", "RoomGroup").objects.using(schema_editor.connection.alias)
    missing = groups.filter(join_code__isnull=True).order_by("pk")
    for group_id in missing.values_list("pk", flat=True).iterator(chunk_size=500):
        for _ in range(5):
            code = "".join(choice("23456789ABCDEFGHJKMNPQRSTUVWXYZ") for _ in range(12))
            try:
                with transaction.atomic(using=groups.db):
                    missing.filter(pk=group_id).update(join_code=code)
                break
            except IntegrityError:
                if not groups.filter(join_code=code).exists():
                    raise
        else:
            raise RuntimeError(f"Could not generate a code for group {group_id}")


class Migration(migrations.Migration):
    dependencies = [("chess", "0016_roomgroup_code_default")]
    operations = [migrations.RunPython(backfill_group_codes, migrations.RunPython.noop)]

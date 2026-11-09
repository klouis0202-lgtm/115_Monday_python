from django.db import migrations, models
import apps.chess.models


def populate(apps, schema_editor):
    Game = apps.get_model("chess", "Game")
    for game in Game.objects.using(schema_editor.connection.alias).all().iterator():
        game.name = f"對局 #{game.pk}"
        game.code = f"game-{game.pk}"
        game.save(using=schema_editor.connection.alias, update_fields=["name", "code"])


class Migration(migrations.Migration):
    dependencies = [("chess", "0009_roomgroup_room_group_and_more")]
    operations = [
        migrations.AddField(model_name="game", name="name", field=models.CharField(max_length=100, default="未命名對局", verbose_name="對局名稱")),
        migrations.AddField(model_name="game", name="code", field=models.SlugField(max_length=32, null=True, unique=True, verbose_name="對局代碼")),
        migrations.RunPython(populate, migrations.RunPython.noop),
        migrations.AlterField(model_name="game", name="code", field=models.SlugField(max_length=32, unique=True, default=apps.chess.models.new_game_code, verbose_name="對局代碼")),
    ]

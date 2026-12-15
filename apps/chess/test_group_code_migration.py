from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class GroupCodeMigrationTests(TransactionTestCase):
    def migrate(self, name):
        target = [("chess", name)]
        executor = MigrationExecutor(connection)
        executor.migrate(target)
        return executor.loader.project_state(target).apps

    def restore_migrations(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    # spectra-scenario: group-membership / Existing groups receive codes
    def test_expand_preserves_existing_groups_and_rooms(self):
        self.addCleanup(self.restore_migrations)
        old = self.migrate("0014_game_review_key_moves_complete")
        owner = get_user_model().objects.create_user(username="migration-owner")
        group = old.get_model("chess", "RoomGroup").objects.create(owner_id=owner.pk, name="Old")
        room = old.get_model("chess", "Room").objects.create(
            owner_id=owner.pk, group_id=group.pk, name="Old room", code="OLD"
        )
        expanded = self.migrate("0015_roomgroup_join_code")
        self.assertIsNone(expanded.get_model("chess", "RoomGroup").objects.get(pk=group.pk).join_code)
        self.assertEqual(expanded.get_model("chess", "Room").objects.get(pk=room.pk).group_id, group.pk)

    # spectra-scenario: group-membership / Existing groups receive codes
    def test_backfill_assigns_distinct_codes_and_keeps_existing_codes(self):
        self.addCleanup(self.restore_migrations)
        old = self.migrate("0016_roomgroup_code_default")
        owner = get_user_model().objects.create_user(username="backfill-owner")
        groups = old.get_model("chess", "RoomGroup").objects
        first = groups.create(owner_id=owner.pk, name="First", join_code=None)
        second = groups.create(owner_id=owner.pk, name="Second", join_code=None)
        preset = groups.create(owner_id=owner.pk, name="Preset", join_code="222222222222")
        room = old.get_model("chess", "Room").objects.create(
            owner_id=owner.pk, group_id=first.pk, name="Kept", code="KEPT"
        )

        upgraded = self.migrate("0017_backfill_group_codes")
        groups = upgraded.get_model("chess", "RoomGroup").objects.in_bulk()
        self.assertEqual(len({groups[first.pk].join_code, groups[second.pk].join_code, groups[preset.pk].join_code}), 3)
        self.assertEqual(groups[preset.pk].join_code, "222222222222")
        self.assertEqual(groups[first.pk].owner_id, owner.pk)
        self.assertEqual(upgraded.get_model("chess", "Room").objects.get(pk=room.pk).group_id, first.pk)

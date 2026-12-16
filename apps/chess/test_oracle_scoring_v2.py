from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from .challenge_scoring import _settlement
from .models import Challenge, ChallengeAnswer, ChallengeQuestion, RoomGroup, STARTING_FEN


class OracleScoringTests(TestCase):
    def setUp(self):
        self.player = get_user_model().objects.create_user(username="oracle-scorer")
        self.group = RoomGroup.objects.create(owner=self.player, name="Oracle")

    def score(self, baseline, played, *, same=False, multiplayer=False, version="2", black=False):
        trial = Challenge.objects.create(
            host=self.player, group=self.group if multiplayer else None,
            reveal_at=timezone.now() if multiplayer else None, scoring_version=version,
        )
        recommended, answer = ("e7e5", "d7d5") if black else ("e2e4", "d2d4")
        question = ChallengeQuestion.objects.create(
            challenge=trial, number=1, position_key="position", history_fen=STARTING_FEN,
            history_moves=["g1f3"] if black else [],
            solution=[
                {"move": recommended, "line": [recommended], "evaluation": baseline},
                {"move": answer, "line": [answer], "evaluation": played},
            ],
        )
        submission = ChallengeAnswer.objects.create(
            question=question, player=self.player, move=recommended if same else answer,
        )
        points, feedback = _settlement(submission)
        submission.score = points
        submission.feedback = feedback
        submission.save(update_fields=["score", "feedback"])
        return ChallengeAnswer.objects.get(pk=submission.pk).score

    # spectra-scenario: blind-chess-challenges / The first-ranked move earns full credit in both modes
    def test_exact_move_earns_20_for_both_modes(self):
        for multiplayer in (False, True):
            with self.subTest(multiplayer=multiplayer):
                self.assertEqual(self.score({"kind": "cp", "cp": 120}, {"kind": "cp", "cp": 120},
                                            same=True, multiplayer=multiplayer), 20)

    # spectra-scenario: blind-chess-challenges / Alternative moves receive differentiated scores
    # spectra-scenario: blind-chess-challenges / Alternative moves receive differentiated scores / Alternatives to a saved top move
    def test_alternatives(self):
        mate = {"kind": "mate", "side": "player", "distance": 2}
        cases = [
            ({"kind": "cp", "cp": 120}, {"kind": "cp", "cp": 120}, 19),
            ({"kind": "cp", "cp": 120}, {"kind": "cp", "cp": 105}, 16),
            ({"kind": "cp", "cp": 120}, {"kind": "cp", "cp": 20}, 0),
            (mate, {"kind": "mate", "side": "player", "distance": 3}, 19),
            (mate, {"kind": "cp", "cp": 120}, 10),
            (mate, {"kind": "mate", "side": "opponent", "distance": 3}, 0),
        ]
        for baseline, played, expected in cases:
            with self.subTest(baseline=baseline, played=played):
                self.assertEqual(self.score(baseline, played, black=True), expected)

    # spectra-scenario: blind-chess-challenges / A previously opened trial retains its version
    def test_old_version_keeps_original_score(self):
        self.assertEqual(self.score({"kind": "cp", "cp": 120}, {"kind": "cp", "cp": 105},
                                    version="1"), 2)


class OracleMigrationTests(TransactionTestCase):
    # spectra-scenario: blind-chess-challenges / A previously opened trial retains its version
    def test_existing_trial_and_score_survive_original_schema_upgrade(self):
        old = [("chess", "0028_revoke_record_access"), ("core", "0001_initial")]
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(latest))
        executor.migrate(old)
        old_apps = executor.loader.project_state(old).apps
        player = get_user_model().objects.create_user(username="oracle-before-invitations")
        trial = old_apps.get_model("chess", "Challenge").objects.create(host_id=player.pk, scoring_version="1")
        question = old_apps.get_model("chess", "ChallengeQuestion").objects.create(
            challenge=trial, number=1, position_key="old", history_fen=STARTING_FEN,
            history_moves=[], solution=[],
        )
        answer = old_apps.get_model("chess", "ChallengeAnswer").objects.create(
            question=question, player_id=player.pk, move="e2e4", score=2, feedback={},
        )
        MigrationExecutor(connection).migrate(latest)
        upgraded = Challenge.objects.get(pk=trial.pk)
        self.assertEqual(upgraded.scoring_version, "1")
        self.assertIsNone(upgraded.invitation_key)
        self.assertEqual(ChallengeAnswer.objects.get(pk=answer.pk).score, 2)

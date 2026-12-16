from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Game, Room, STARTING_FEN


class ChallengeModelsTest(TestCase):
    def setUp(self):
        self.player = get_user_model().objects.create_user(username="challenge-player")
        owner = get_user_model().objects.create_user(username="source-owner")
        room = Room.objects.create(owner=owner, name="Private source")
        self.game = Game.objects.create(room=room, status=Game.Status.FINISHED)
        match = apps.get_model("chess", "Challenge")
        question = apps.get_model("chess", "ChallengeQuestion")
        self.answer = apps.get_model("chess", "ChallengeAnswer")
        self.match = match.objects.create(host=self.player, scoring_version="1")
        self.question = question.objects.create(
            challenge=self.match, number=1, position_key="sample", history_fen=STARTING_FEN,
            history_moves=[], solution={"move": "e2e4"},
        )

    # spectra-scenario: blind-chess-challenges / Invalid and repeated moves leave the submission consistent
    def test_duplicate_answers_are_rejected_in_storage(self):
        self.answer.objects.create(question=self.question, player=self.player, move="e2e4")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.answer.objects.create(question=self.question, player=self.player, move="d2d4")

    # spectra-scenario: blind-chess-challenges / A completed challenge is reopened later
    def test_source_deletion_does_not_delete_question_or_result(self):
        answer = self.answer.objects.create(
            question=self.question, player=self.player, move="e2e4", score=2,
            feedback={"move": "e2e4", "line": ["e2e4", "e7e5"]},
        )
        self.game.room.delete()
        self.question.refresh_from_db()
        answer.refresh_from_db()
        self.assertEqual(self.question.solution, {"move": "e2e4"})
        self.assertEqual(answer.score, 2)
        self.assertEqual(answer.feedback["line"], ["e2e4", "e7e5"])

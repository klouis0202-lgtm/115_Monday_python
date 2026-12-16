from datetime import timedelta
from unittest.mock import patch

import chess
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .challenge_analysis import engine_configuration
from .challenge_sessions import ready_positions, refresh_pool
from .models import Challenge, ChallengeAnalysis, ChallengePoolPosition, Game, Room, RoomGroup, STARTING_FEN


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class ChallengeStartTest(TestCase):
    def setUp(self):
        users = get_user_model()
        self.player = users.objects.create_user(username="new-challenger")
        owner = users.objects.create_user(username="private-source-owner")
        group = RoomGroup.objects.create(name="Source group", owner=owner)
        first = Room.objects.create(name="Secret study", owner=owner)
        second = Room.objects.create(name="Unshared group study", owner=owner, group=group)
        for room, moves in (
            (first, ["e2e4", "e7e5", "g1f3", "b8c6"]),
            (second, ["d2d4", "d7d5", "c2c4", "e7e6"]),
        ):
            board = chess.Board()
            for move in moves:
                board.push_uci(move)
            Game.objects.create(room=room, moves=moves, current_fen=board.fen(),
                                status=Game.Status.FINISHED, result=Game.Result.DRAW)
        self.client.force_login(self.player)
        cache.clear()

    def finish_analyses(self):
        for record in ChallengeAnalysis.objects.filter(result__isnull=True):
            board = chess.Board(record.history_fen)
            for move in record.history_moves:
                board.push_uci(move)
            moves = list(board.legal_moves)[:2]
            record.result = [
                {"move": first.uci(), "line": [first.uci()], "evaluation": {"kind": "cp", "cp": score}}
                for first, score in zip(moves, (60, 20), strict=True)
            ]
            record.save(update_fields=["result"])

    # spectra-scenario: blind-chess-challenges / A new player receives positions from private and group games
    def test_starts_exactly_five_for_player_without_games_and_resumes(self):
        refresh_pool()
        self.finish_analyses()
        url = reverse("chess:challenge-start")
        first = self.client.post(url)
        self.assertEqual(first.status_code, 302)
        session = Challenge.objects.get(host=self.player)
        self.assertEqual(session.questions.count(), 5)
        first_moves = {question.history_moves[0] for question in session.questions.all() if question.history_moves}
        self.assertEqual(first_moves, {"e2e4", "d2d4"})
        self.assertEqual(self.client.post(url).url, first.url)
        self.assertEqual(Challenge.objects.count(), 1)
        page = self.client.get(first.url)
        self.assertNotContains(page, "Secret study")
        self.assertNotContains(page, "Unshared group study")
        self.assertNotContains(page, "private-source-owner")

    # spectra-scenario: blind-chess-challenges / Fewer than five positions qualify
    # spectra-scenario: blind-chess-challenges / Fewer than five positions qualify / Four ready positions
    def test_four_distinct_ready_positions_never_create_partial_challenge(self):
        refresh_pool()
        self.finish_analyses()
        keys = list(ChallengePoolPosition.objects.values_list("position_key", flat=True).distinct()[:4])
        waiting = ChallengePoolPosition.objects.exclude(position_key__in=keys)
        fifth = waiting.select_related("analysis").first()
        evidence = fifth.analysis.result
        ChallengeAnalysis.objects.filter(pk__in=waiting.values("analysis_id")).update(result=None)
        with patch("apps.chess.challenge_views.wake_challenge_worker") as wake:
            response = self.client.post(reverse("chess:challenge-start"))
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, 'data-state="preparing"', status_code=503)
        self.assertFalse(Challenge.objects.exists())
        wake.assert_called_once()
        ChallengeAnalysis.objects.filter(pk=fifth.analysis_id).update(result=evidence)
        self.assertEqual(self.client.post(reverse("chess:challenge-start")).status_code, 302)
        self.assertEqual(Challenge.objects.get().questions.count(), 5)

    def test_large_pool_can_select_positions_from_older_finished_games(self):
        source = Game.objects.order_by("pk").first()
        configuration = engine_configuration()
        evidence = [{"move": "e2e4", "line": ["e2e4"], "evaluation": {"kind": "cp", "cp": 40}}]
        for number in range(101):
            key = f"{number:064x}"
            analysis = ChallengeAnalysis.objects.create(
                key=key, history_fen=STARTING_FEN, history_moves=[], engine_settings=configuration, result=evidence,
            )
            ChallengePoolPosition.objects.create(source=source, analysis=analysis, position_key=key)
        with patch("apps.chess.challenge_sessions.token_hex", return_value="0" * 64, create=True):
            ready = ready_positions(configuration)
        self.assertIn("0" * 64, [position.position_key for position in ready])

    def test_deferred_analyses_do_not_prevent_new_games_from_entering_the_pool(self):
        configuration = engine_configuration()
        for number in range(24):
            ChallengeAnalysis.objects.create(
                key=f"{number:064x}", history_fen=STARTING_FEN, history_moves=[], engine_settings=configuration,
                expires_at=timezone.now() + timedelta(minutes=1),
            )
        refresh_pool()
        self.assertTrue(ChallengePoolPosition.objects.exists())

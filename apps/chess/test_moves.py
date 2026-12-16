from unittest.mock import patch
from .engine import EngineError
import json
from hashlib import md5
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import Game, GameReview, Room
from .review import review_fingerprint

class MoveTest(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='move-owner')
        self.room = Room.objects.create(name='Room', code='move-room', owner=self.user)
        self.game = Game.objects.create(room=self.room)
        self.client.force_login(self.user)

    # spectra-scenario: two-sided-chess-play / Open an existing control-both-sides game
    # spectra-scenario: two-sided-chess-play / Both sides move
    def test_both_sides_and_stale_move(self):
        url = reverse('chess:game-move', args=[self.game.pk])
        page_url = reverse('chess:game-detail', args=[self.game.pk])
        self.assertContains(self.client.get(page_url), 'data-game-mode="both"')
        start = self.game.current_fen
        response = self.client.post(url, json.dumps({'move': 'e2e4', 'fen': start}), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()['move_notice'])
        after = response.json()['fen']
        self.assertEqual(self.client.post(url, json.dumps({'move': 'e7e5', 'fen': start}), content_type='application/json').status_code, 409)
        self.assertEqual(self.client.post(url, json.dumps({'move': 'e7e5', 'fen': after}), content_type='application/json').status_code, 200)
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, ['e2e4', 'e7e5'])
        squares = {square["coordinate"]: square["piece"] for square in self.client.get(page_url).context["squares"]}
        self.assertEqual((squares["e2"], squares["e4"], squares["e7"], squares["e5"]), ("", "P", "", "p"))

    def test_illegal_move_and_other_user_are_rejected(self):
        url = reverse('chess:game-move', args=[self.game.pk])
        data = json.dumps({'move': 'e2e5', 'fen': self.game.current_fen})
        response = self.client.post(url, data, content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'error': 'invalid_move'})
        other = get_user_model().objects.create_user(username='other-mover')
        self.client.force_login(other)
        self.assertEqual(self.client.post(url, data, content_type='application/json').status_code, 404)
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, [])

    # spectra-scenario: two-sided-chess-play / Illegal or stale move
    # spectra-scenario: two-sided-chess-play / Illegal or stale move / An illegal opening move in each mode
    def test_illegal_opening_move_preserves_position_and_allows_retry_in_each_mode(self):
        for mode in Game.Mode:
            with self.subTest(mode=mode):
                game = Game.objects.create(room=self.room, mode=mode, player_color=Game.Color.WHITE)
                url = reverse("chess:game-move", args=[game.pk])
                start = game.current_fen
                self.assertContains(
                    self.client.get(reverse("chess:game-detail", args=[game.pk])),
                    'id="move-warning" role="alert"',
                )
                invalid = self.client.post(url, {"move": "e2e5", "fen": start}, content_type="application/json")
                self.assertEqual(invalid.status_code, 400)
                self.assertEqual(invalid.json(), {"error": "invalid_move"})
                game.refresh_from_db()
                self.assertEqual((game.current_fen, game.moves), (start, []))
                retry = self.client.post(url, {"move": "e2e4", "fen": start}, content_type="application/json")
                self.assertEqual(retry.status_code, 200)
                game.refresh_from_db()
                self.assertEqual(game.moves, ["e2e4"])

    @patch('apps.chess.tasks.analyse_game_review.apply_async')
    def test_checkmate_ends_game(self, dispatch):
        url = reverse('chess:game-move', args=[self.game.pk])
        for move in ['f2f3', 'e7e5', 'g2g4', 'd8h4']:
            self.game.refresh_from_db()
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(url, json.dumps({'move': move, 'fen': self.game.current_fen}), content_type='application/json')
                if move != 'd8h4':
                    self.assertFalse(GameReview.objects.exists())
                dispatch.assert_not_called()
            self.assertEqual(response.status_code, 200)
        self.game.refresh_from_db()
        self.assertEqual((self.game.status, self.game.result), ('finished', '0-1'))
        self.assertEqual(response.json()['move_notice'], {'kind': 'checkmate', 'color': 'black'})
        self.assertEqual(self.client.post(url, json.dumps({'move': 'e2e4', 'fen': self.game.current_fen}), content_type='application/json').status_code, 400)
        review = GameReview.objects.get(game=self.game, fingerprint=review_fingerprint(self.game))
        dispatch.assert_called_once_with(args=(review.pk, str(review.attempt)), retry=False)

    # spectra-scenario: post-game-computer-review / A completed game opens its review automatically / Endings that open the dialog
    @patch("apps.chess.tasks.dispatch_review")
    def test_white_checkmate_supplies_the_terminal_review_transition(self, dispatch):
        fen = "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
        self.game.history_fen = self.game.current_fen = fen
        self.game.save(update_fields=["history_fen", "current_fen"])
        url = reverse("chess:game-move", args=[self.game.pk])
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(url, {"move": "g6g7", "fen": fen}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "finished")
        self.assertEqual(response.json()["result"], "1-0")
        self.assertEqual(response.json()["move_notice"], {"kind": "checkmate", "color": "white"})
        review = GameReview.objects.get(game=self.game)
        dispatch.assert_called_once_with(review.pk, review.attempt)

    @patch('apps.chess.tasks.analyse_game_review.apply_async')
    def test_claim_draw(self, dispatch):
        url = reverse('chess:game-claim-draw', args=[self.game.pk])
        self.assertEqual(self.client.post(url).status_code, 400)
        self.game.history_fen = '8/8/8/8/8/8/R6k/K7 w - - 100 51'
        self.game.current_fen = self.game.history_fen
        self.game.save()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json().get('move_notice'))
        self.game.refresh_from_db()
        self.assertEqual(self.game.result, '1/2-1/2')
        review = GameReview.objects.get(game=self.game, fingerprint=review_fingerprint(self.game))
        dispatch.assert_called_once_with(args=(review.pk, str(review.attempt)), retry=False)

    def test_player_check_and_automatic_draw(self):
        url = reverse('chess:game-move', args=[self.game.pk])
        for halfmove, status, notice in [
            (0, 'ongoing', {'kind': 'check', 'color': 'black'}),
            (149, 'finished', None),
        ]:
            with self.subTest(halfmove=halfmove):
                fen = f'7k/8/8/8/8/8/R7/K7 w - - {halfmove} 80'
                self.game.history_fen = self.game.current_fen = fen
                self.game.moves = []
                self.game.save()
                response = self.client.post(url, {'move': 'a2h2', 'fen': fen}, content_type='application/json')
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['status'], status)
                self.assertEqual(response.json()['move_notice'], notice)

    def test_computer_turn_rejects_manual_move_and_eligible_draw(self):
        self.game.mode = 'computer'
        self.game.player_color = 'black'
        self.game.computer_strength = 'beginner'
        self.game.history_fen = self.game.current_fen = '8/8/8/8/8/8/R6k/K7 w - - 100 51'
        self.game.save()
        move_url = reverse('chess:game-move', args=[self.game.pk])
        draw_url = reverse('chess:game-claim-draw', args=[self.game.pk])
        data = {'move': 'a2a3', 'fen': self.game.current_fen}
        for response in (self.client.post(move_url, data, content_type='application/json'), self.client.post(draw_url)):
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json(), {'error': 'wrong_turn'})
        self.game.refresh_from_db()
        self.assertEqual((self.game.moves, self.game.status), ([], 'ongoing'))

    def test_player_can_open_as_white_in_computer_mode(self):
        self.game.mode = 'computer'
        self.game.computer_strength = 'beginner'
        self.game.save()
        url = reverse('chess:game-move', args=[self.game.pk])
        response = self.client.post(url, {
            'move': 'e2e4', 'fen': self.game.current_fen,
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, ['e2e4'])

    def test_board_exposes_move_controls(self):
        response = self.client.get(reverse('chess:game-detail', args=[self.game.pk]))
        self.assertContains(response, reverse('chess:game-move', args=[self.game.pk]))
        self.assertContains(response, '宣告和棋')

    def test_saved_position_shows_checked_side_until_check_is_resolved(self):
        fen = 'rnbqkbnr/ppp3pp/8/1B1ppp2/3PP3/2P5/PP3PPP/RNBQK1NR b KQkq - 1 4'
        self.game.history_fen = self.game.current_fen = fen
        self.game.save()
        detail = reverse('chess:game-detail', args=[self.game.pk])
        self.assertContains(self.client.get(detail), '黑方被將軍')

        url = reverse('chess:game-move', args=[self.game.pk])
        response = self.client.post(url, {'move': 'c7c6', 'fen': fen}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        page = self.client.get(detail)
        self.assertContains(page, '目前輪到：白方')
        self.assertNotContains(page, '被將軍')

    def test_finished_board_shows_game_over_without_check_status(self):
        self.game.current_fen = '7k/6Q1/5K2/8/8/8/8/8 b - - 1 1'
        self.game.status = Game.Status.FINISHED
        self.game.result = Game.Result.WHITE_WIN
        self.game.save()
        page = self.client.get(reverse('chess:game-detail', args=[self.game.pk]))
        self.assertContains(page, '對局已結束')
        self.assertNotContains(page, '被將軍')

    # spectra-scenario: two-sided-chess-play / Engine cannot start
    def test_engine_start_failure_is_visible(self):
        url = reverse('chess:game-engine-start', args=[self.game.pk])
        with patch('apps.chess.gameplay.manager.start', side_effect=EngineError('startup_failed')):
            self.assertEqual(self.client.post(url).status_code, 503)

    def test_promotion(self):
        self.game.history_fen = '7k/P7/8/8/8/8/8/7K w - - 0 1'
        self.game.current_fen = self.game.history_fen
        self.game.save()
        response = self.client.post(reverse('chess:game-move', args=[self.game.pk]), json.dumps({'move': 'a7a8q', 'fen': self.game.current_fen}), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['fen'].startswith('Q6k/'))

    def test_castling_and_en_passant(self):
        cases = [
            ('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1', 'e1g1', 'r3k2r/8/8/8/8/8/8/R4RK1'),
            ('7k/8/8/3pP3/8/8/8/7K w - d6 0 1', 'e5d6', '7k/8/3P4/8/8/8/8/7K'),
        ]
        url = reverse('chess:game-move', args=[self.game.pk])
        for fen, move, expected in cases:
            self.game.history_fen = self.game.current_fen = fen
            self.game.moves = []
            self.game.status = 'ongoing'
            self.game.save()
            response = self.client.post(url, json.dumps({'move': move, 'fen': fen}), content_type='application/json')
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()['fen'].startswith(expected))

    def test_owner_protection_for_engine_and_board(self):
        other = get_user_model().objects.create_user(username='outsider')
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('chess:game-detail', args=[self.game.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('chess:game-engine-start', args=[self.game.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('chess:game-engine-lease', args=[self.game.pk]), '{}', content_type='application/json').status_code, 404)

    # spectra-scenario: post-game-computer-review / A completed game opens its review automatically / Endings that open the dialog
    def test_threefold_repetition_can_be_claimed(self):
        url = reverse('chess:game-move', args=[self.game.pk])
        moves = ['g1f3', 'g8f6', 'f3g1', 'f6g8'] * 2
        for move in moves:
            self.game.refresh_from_db()
            response = self.client.post(url, json.dumps({'move': move, 'fen': self.game.current_fen}), content_type='application/json')
            self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse('chess:game-claim-draw', args=[self.game.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "finished", "result": "1/2-1/2"})
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, moves)

    def test_anonymous_access_is_rejected(self):
        self.client.logout()
        for name in ['game-detail', 'game-move', 'game-engine-start', 'game-engine-lease']:
            url = reverse('chess:' + name, args=[self.game.pk])
            response = self.client.get(url) if name == 'game-detail' else self.client.post(url)
            self.assertEqual(response.status_code, 302)

    def test_failed_start_can_be_retried(self):
        url = reverse('chess:game-engine-start', args=[self.game.pk])
        with patch('apps.chess.gameplay.manager.start', side_effect=[EngineError('startup_failed'), 'retry-token']):
            self.assertEqual(self.client.post(url).status_code, 503)
            response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['token'], 'retry-token')

    def test_expired_engine_lease_is_reported(self):
        session = self.client.session
        session['engine_leases'] = {'expired-token': self.game.pk}
        session.save()
        with patch('apps.chess.gameplay.manager.renew', return_value=False):
            response = self.client.post(reverse('chess:game-engine-lease', args=[self.game.pk]), json.dumps({'token': 'expired-token', 'action': 'renew'}), content_type='application/json')
        self.assertEqual(response.status_code, 404)

    def test_concurrent_update_is_rejected(self):
        url = reverse('chess:game-move', args=[self.game.pk])
        data = json.dumps({'move': 'e2e4', 'fen': self.game.current_fen})
        with patch('django.db.models.query.QuerySet.update', return_value=0):
            response = self.client.post(url, data, content_type='application/json')
        self.assertEqual(response.status_code, 409)
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, [])

    @override_settings(DEBUG=True)
    def test_board_assets_use_versioned_urls(self):
        response = self.client.get(reverse('chess:game-detail', args=[self.game.pk]))
        for asset in ['chess/js/game_detail.js', 'chess/css/game_detail.css']:
            with self.subTest(asset=asset):
                digest = md5(Path(finders.find(asset)).read_bytes(), usedforsecurity=False).hexdigest()[:12]
                self.assertContains(response, f'{asset}?v={digest}')

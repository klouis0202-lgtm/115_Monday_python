from unittest.mock import patch

import chess
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .engine import EngineError
from .models import Game, GameReview, Room


class ComputerMoveTest(TestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username='computer-game-owner')
        room = Room.objects.create(owner=owner, name='Computer games', code='computer-games')
        self.game = Game.objects.create(
            room=room, mode='computer', player_color='black', computer_strength='intermediate',
        )
        self.client.force_login(owner)
        session = self.client.session
        session['engine_leases'] = {'test-lease': self.game.pk, 'wrong-game': self.game.pk + 1}
        session.save()

    def play(self, token='test-lease'):
        url = reverse('chess:game-detail', args=[self.game.pk]) + 'engine/move/'
        return self.client.post(url, {'token': token, 'fen': self.game.current_fen}, content_type='application/json')

    def test_stockfish_opens_with_exact_move_and_duplicate_is_rejected(self):
        move = chess.Move.from_uci('e2e4')
        with patch('apps.chess.gameplay.manager.play', return_value=move) as play:
            response = self.play()
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.play().json(), {'error': 'stale_position'})
        _, board, seconds, strength = play.call_args.args
        self.assertEqual(board.root().fen(), chess.STARTING_FEN)
        self.assertEqual((seconds, strength), (settings.STOCKFISH_ANALYSIS_SECONDS, 'intermediate'))
        play.assert_called_once()
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, ['e2e4'])
        self.assertEqual(response.json()['fen'], self.game.current_fen)
        self.assertIsNone(response.json()['move_notice'])
        self.assertEqual(chess.Board(self.game.current_fen).turn, chess.BLACK)

    def test_reply_retries_on_saved_position_at_saved_strength(self):
        self.game.player_color = 'white'
        self.game.save(update_fields=['player_color'])
        self.client.post(reverse('chess:game-move', args=[self.game.pk]), {
            'fen': self.game.current_fen, 'move': 'e2e4',
        }, content_type='application/json')
        self.game.refresh_from_db()
        with patch('apps.chess.gameplay.manager.play', side_effect=[
            EngineError('analysis_timeout'), None, chess.Move.from_uci('c7c5'),
        ]) as play:
            self.assertEqual(self.play().status_code, 504)
            self.assertEqual(self.play().status_code, 503)
            self.game.refresh_from_db()
            self.assertEqual(self.game.moves, ['e2e4'])
            self.assertEqual(self.client.get(reverse('chess:game-detail', args=[self.game.pk])).status_code, 200)
            self.assertEqual(self.play().status_code, 200)
        self.assertEqual([call.args[3] for call in play.call_args_list], ['intermediate'] * 3)
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, ['e2e4', 'c7c5'])

    # spectra-scenario: post-game-computer-review / A completed game opens its review automatically / Endings that open the dialog
    @patch('apps.chess.tasks.analyse_game_review.apply_async')
    def test_computer_checkmate_ends_game(self, dispatch):
        board = chess.Board()
        opening = ['f2f3', 'e7e5', 'g2g4']
        for move in opening:
            board.push_uci(move)
        self.game.player_color = 'white'
        self.game.moves = opening
        self.game.current_fen = board.fen()
        self.game.save()
        with patch('apps.chess.gameplay.manager.play', return_value=chess.Move.from_uci('d8h4')) as play:
            with self.captureOnCommitCallbacks(execute=True):
                result = self.play().json()
            self.assertEqual(result['result'], '0-1')
            self.assertEqual(result['move_notice'], {'kind': 'checkmate', 'color': 'black'})
            self.game.refresh_from_db()
            self.assertEqual(self.play().json(), {'error': 'game_finished'})
        play.assert_called_once()
        self.assertEqual((self.game.status, self.game.moves[-1]), ('finished', 'd8h4'))
        review = GameReview.objects.get(game=self.game)
        dispatch.assert_called_once_with(args=(review.pk, str(review.attempt)), retry=False)

    def test_computer_move_checks_white(self):
        self.game.player_color = 'white'
        self.game.history_fen = self.game.current_fen = 'k7/r7/8/8/8/8/8/7K b - - 0 1'
        self.game.save()
        with patch('apps.chess.gameplay.manager.play', return_value=chess.Move.from_uci('a7h7')):
            response = self.play()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['move_notice'], {'kind': 'check', 'color': 'white'})

    def test_rejects_non_owner_wrong_lease_and_player_turn_before_search(self):
        with patch('apps.chess.gameplay.manager.play') as play:
            self.assertEqual(self.play('wrong-game').status_code, 404)
            self.game.player_color = 'white'
            self.game.save(update_fields=['player_color'])
            self.assertEqual(self.play().json(), {'error': 'wrong_turn'})
            other = get_user_model().objects.create_user(username='computer-game-outsider')
            self.client.force_login(other)
            self.assertEqual(self.play().status_code, 404)
        play.assert_not_called()

    def test_search_result_cannot_overwrite_newer_position(self):
        def other_request_finishes(*args):
            board = chess.Board()
            board.push_uci('d2d4')
            Game.objects.filter(pk=self.game.pk).update(current_fen=board.fen(), moves=['d2d4'])
            return chess.Move.from_uci('e2e4')

        with patch('apps.chess.gameplay.manager.play', side_effect=other_request_finishes):
            self.assertEqual(self.play().json(), {'error': 'stale_position'})
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, ['d2d4'])

    # spectra-scenario: stockfish-position-analysis / Toggle advice during the computer's turn
    def test_computer_page_disables_moves_on_engine_turn_and_hides_analysis(self):
        response = self.client.get(reverse('chess:game-detail', args=[self.game.pk]))
        self.assertContains(response, 'data-computer-turn="true"')
        self.assertContains(response, '中級')
        self.assertContains(response, 'id="analysis-result" hidden')
        self.assertContains(response, 'id="analysis-toggle"')
        self.assertContains(response, 'id="analysis-panel" hidden')
        self.assertContains(response, 'id="claim-draw" disabled')

    # spectra-scenario: stockfish-position-analysis / Open a computer game with advice hidden
    def test_computer_page_offers_position_analysis_on_player_turn(self):
        self.game.player_color = Game.Color.WHITE
        self.game.save(update_fields=['player_color'])
        response = self.client.get(reverse('chess:game-detail', args=[self.game.pk]))
        analysis_url = reverse('chess:game-engine-analysis', args=[self.game.pk])
        self.assertContains(response, f'data-engine-analysis="{analysis_url}"')
        self.assertContains(response, 'data-computer-turn="false"')
        self.assertContains(response, 'id="analysis-toggle"')
        self.assertContains(response, 'id="analysis-panel" hidden')
        self.assertContains(response, '局面評分（白方視角）')

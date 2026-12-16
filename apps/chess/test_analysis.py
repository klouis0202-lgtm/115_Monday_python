from unittest.mock import patch

import chess
import chess.engine
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .engine import EngineError
from .models import Game, Room


class PositionAnalysisTest(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username='analysis-owner')
        self.other = users.create_user(username='analysis-outsider')
        self.room = Room.objects.create(name='Analysis room', code='analysis', owner=self.owner)
        self.game = Game.objects.create(room=self.room)
        self.client.force_login(self.owner)
        session = self.client.session
        session['engine_leases'] = {'test-token': self.game.pk, 'wrong-game': self.game.pk + 1}
        session.save()
        self.url = reverse('chess:game-engine-analysis', args=[self.game.pk])
        analyse = patch('apps.chess.gameplay.manager.analyse')
        self.analyse = analyse.start()
        self.addCleanup(analyse.stop)
        self.analyse.return_value = {
            'pv': [chess.Move.from_uci('e2e4')],
            'score': chess.engine.PovScore(chess.engine.Cp(75), chess.WHITE),
        }

    def post(self, **overrides):
        payload = {'fen': self.game.current_fen, 'token': 'test-token'}
        return self.client.post(self.url, payload | overrides, content_type='application/json')

    def test_only_owner_can_start_search_with_an_active_lease(self):
        self.client.logout()
        self.assertEqual(self.post().status_code, 302)
        self.client.force_login(self.other)
        self.assertEqual(self.post().status_code, 404)
        self.analyse.assert_not_called()

    def test_missing_or_wrong_lease_cannot_start_search(self):
        for token, code in ((None, 'engine_not_ready'), ('wrong-game', 'invalid_lease'), ('unknown', 'invalid_lease')):
            with self.subTest(token=token):
                self.assertEqual(self.post(token=token).json(), {'error': code})
        self.analyse.assert_not_called()

    def test_computer_turn_cannot_start_analysis(self):
        Game.objects.filter(pk=self.game.pk).update(mode=Game.Mode.COMPUTER, player_color=Game.Color.BLACK)
        response = self.post()
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {'error': 'wrong_turn'})
        self.analyse.assert_not_called()

    # spectra-scenario: stockfish-position-analysis / Open a computer game on the player's turn
    # spectra-scenario: stockfish-position-analysis / A computer move returns the turn to the player
    # spectra-scenario: stockfish-position-analysis / A computer move returns the turn to the player / The player chooses Black
    def test_player_can_analyze_their_side_in_a_computer_game(self):
        cases = (
            (Game.Color.WHITE, [], 'e2e4', 'e4', chess.WHITE, '白方的兵從 e2 走到 e4。', 75),
            (Game.Color.BLACK, ['e2e4'], 'e7e5', 'e5', chess.BLACK, '黑方的兵從 e7 走到 e5。', -75),
        )
        for color, moves, uci, san, turn, description, expected_score in cases:
            with self.subTest(color=color):
                board = chess.Board()
                for move in moves:
                    board.push_uci(move)
                self.game.current_fen = board.fen()
                Game.objects.filter(pk=self.game.pk).update(
                    mode=Game.Mode.COMPUTER, player_color=color, moves=moves, current_fen=board.fen(),
                )
                self.analyse.return_value = {
                    'pv': [chess.Move.from_uci(uci)],
                    'score': chess.engine.PovScore(chess.engine.Cp(75), turn),
                }
                response = self.post()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {
                    'fen': self.game.current_fen, 'san': san, 'uci': uci,
                    'move_description': description, 'centipawn': expected_score,
                })
                self.assertEqual(self.analyse.call_args.args[1].move_stack, board.move_stack)
                self.game.refresh_from_db()
                self.assertEqual(self.game.moves, moves)

    def test_computer_game_requires_owner_lease_and_current_ongoing_position(self):
        game = Game.objects.filter(pk=self.game.pk)
        game.update(mode=Game.Mode.COMPUTER)
        self.assertEqual(self.post(token='wrong-game').json(), {'error': 'invalid_lease'})
        self.assertEqual(self.post(fen='stale').json(), {'error': 'stale_position'})
        game.update(status=Game.Status.FINISHED, result=Game.Result.DRAW)
        self.assertEqual(self.post().json(), {'error': 'game_finished'})
        self.client.force_login(self.other)
        self.assertEqual(self.post().status_code, 404)
        self.analyse.assert_not_called()

    def test_stale_fen_and_corrupt_history_are_rejected_before_search(self):
        self.assertEqual(self.post(fen='stale').json(), {'error': 'stale_position'})
        Game.objects.filter(pk=self.game.pk).update(moves=['e2e4'])
        self.assertEqual(self.post().json(), {'error': 'invalid_position'})
        self.analyse.assert_not_called()

    @staticmethod
    def line(uci, score, turn=chess.WHITE):
        return {'pv': [chess.Move.from_uci(uci)], 'score': chess.engine.PovScore(score, turn)}

    # spectra-scenario: stockfish-position-analysis / Analyze when opening an ongoing game / Open an existing game after e4
    # spectra-scenario: stockfish-position-analysis / Analyze after a move / Compare Black responses after e4
    def test_saved_history_after_e4_is_sent_to_the_engine(self):
        board = chess.Board()
        board.push_uci('e2e4')
        self.game.moves = ['e2e4']
        self.game.current_fen = board.fen()
        self.game.save()
        self.analyse.return_value = [
            self.line('c7c5', chess.engine.Cp(-18), chess.BLACK),
            self.line('e7e5', chess.engine.Cp(-25), chess.BLACK),
            self.line('e7e6', chess.engine.Cp(-42), chess.BLACK),
        ]
        response = self.post()
        self.assertEqual(response.status_code, 200)
        token, analysed, seconds = self.analyse.call_args.args
        self.assertEqual(token, 'test-token')
        self.assertEqual(analysed.turn, chess.BLACK)
        self.assertEqual([move.uci() for move in analysed.move_stack], ['e2e4'])
        self.assertEqual(seconds, 1.0)
        self.assertEqual(self.analyse.call_args.kwargs, {'multipv': 3})
        self.assertEqual(response.json()['fen'], self.game.current_fen)
        self.assertEqual(response.json()['candidates'], [
            {'san': 'c5', 'uci': 'c7c5', 'centipawn': 18},
            {'san': 'e5', 'uci': 'e7e5', 'centipawn': 25},
            {'san': 'e6', 'uci': 'e7e6', 'centipawn': 42},
        ])
        self.assertEqual(response.json()['san'], 'c5')
        self.assertEqual(response.json()['centipawn'], 18)
        self.assertEqual(response.json()['move_description'], '黑方的兵從 c7 走到 c5。')

    # spectra-scenario: stockfish-position-analysis / Fewer than three legal responses
    def test_search_uses_the_available_number_of_legal_moves(self):
        for fen, moves in (
            ('7k/8/8/8/8/8/8/K5Q1 b - - 0 1', [('h8h7', 'Kh7')]),
            ('7k/8/8/8/8/8/8/KQ6 b - - 0 1', [('h8g8', 'Kg8'), ('h8g7', 'Kg7')]),
        ):
            with self.subTest(fen=fen):
                self.game.history_fen = self.game.current_fen = fen
                self.game.save(update_fields=['history_fen', 'current_fen'])
                self.analyse.return_value = [
                    self.line(uci, chess.engine.Mate(3)) for uci, _ in moves
                ]
                response = self.post()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.analyse.call_args.kwargs, {'multipv': len(moves)})
                self.assertEqual(response.json()['candidates'], [
                    {'san': san, 'uci': uci, 'mate': 3} for uci, san in moves
                ])

    # spectra-scenario: stockfish-position-analysis / Pending or unavailable candidates
    def test_incomplete_or_invalid_candidates_fail_the_analysis(self):
        e4 = self.line('e2e4', chess.engine.Cp(75))
        d4 = self.line('d2d4', chess.engine.Cp(60))
        for bad_output in (
            [e4, d4],
            [e4, d4, e4],
            [e4, d4, self.line('e2e5', chess.engine.Cp(1))],
            [e4, d4, {'pv': [chess.Move.from_uci('c2c4')]}],
        ):
            with self.subTest(output=bad_output):
                self.analyse.return_value = bad_output
                response = self.post()
                self.assertEqual((response.status_code, response.json()), (503, {'error': 'analysis_unavailable'}))

    def test_move_during_search_discards_result(self):
        self.assert_move_during_search_discards_result()

    def test_computer_game_move_during_search_discards_result(self):
        Game.objects.filter(pk=self.game.pk).update(mode=Game.Mode.COMPUTER)
        self.assert_move_during_search_discards_result()

    def assert_move_during_search_discards_result(self):
        move_url = reverse('chess:game-move', args=[self.game.pk])
        def move_while_searching(*args, **kwargs):
            response = self.client.post(
                move_url, {'move': 'e2e4', 'fen': self.game.current_fen}, content_type='application/json',
            )
            self.assertEqual(response.status_code, 200)
            return self.analyse.return_value

        self.analyse.side_effect = move_while_searching
        response = self.post()
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {'error': 'stale_position'})

    def test_best_move_description_uses_the_saved_position(self):
        castling_position = 'r3k2r/8/8/8/8/8/8/R3K2R {} KQkq - 0 1'
        cases = (
            (chess.STARTING_FEN, [], 'g1f3', 'Nf3', '白方的馬從 g1 走到 f3。'),
            (chess.STARTING_FEN, ['e2e4'], 'e7e5', 'e5', '黑方的兵從 e7 走到 e5。'),
            (chess.STARTING_FEN, ['e2e4', 'd7d5', 'e4d5'], 'd8d5', 'Qxd5',
             '黑方的后從 d8 走到 d5，吃掉白方的兵。'),
            (chess.STARTING_FEN, ['e2e4', 'a7a6', 'e4e5', 'd7d5'], 'e5d6', 'exd6',
             '白方的兵從 e5 走到 d6，吃掉 d5 的黑方兵（吃過路兵）。'),
            (castling_position.format('w'), [], 'e1g1', 'O-O',
             '白方進行王翼易位，王從 e1 走到 g1，車從 h1 走到 f1。'),
            (castling_position.format('b'), [], 'e8c8', 'O-O-O',
             '黑方進行后翼易位，王從 e8 走到 c8，車從 a8 走到 d8。'),
            ('1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1', [], 'a7b8q', 'axb8=Q+',
             '白方的兵從 a7 走到 b8，吃掉黑方的車，升變為后，並將軍。'),
            ('1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1', [], 'a7a8n', 'a8=N',
             '白方的兵從 a7 走到 a8，升變為馬。'),
            ('4k3/8/8/8/8/8/R7/6K1 w - - 0 1', [], 'a2e2', 'Re2+',
             '白方的車從 a2 走到 e2，並將軍。'),
            (chess.STARTING_FEN, ['f2f3', 'e7e5', 'g2g4'], 'd8h4', 'Qh4#',
             '黑方的后從 d8 走到 h4，並將殺。'),
        )
        for history_fen, moves, uci, san, description in cases:
            with self.subTest(uci=uci):
                board = chess.Board(history_fen)
                for saved_move in moves:
                    board.push_uci(saved_move)
                self.game.history_fen = history_fen
                self.game.moves = moves
                self.game.current_fen = board.fen()
                self.game.mode = Game.Mode.COMPUTER
                self.game.player_color = Game.Color.WHITE if board.turn else Game.Color.BLACK
                self.game.save(update_fields=['history_fen', 'moves', 'current_fen', 'mode', 'player_color'])
                self.analyse.return_value['pv'] = [chess.Move.from_uci(uci)]
                response = self.post()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {
                    'fen': self.game.current_fen, 'san': san, 'uci': uci,
                    'move_description': description, 'centipawn': 75,
                })

    def test_finished_game_does_not_search(self):
        Game.objects.filter(pk=self.game.pk).update(status=Game.Status.FINISHED, result=Game.Result.DRAW)
        self.assertEqual(self.post().json(), {'error': 'game_finished'})
        self.analyse.assert_not_called()

    def test_engine_errors_are_distinguished_and_manual_moves_still_work(self):
        for code, status in (('analysis_timeout', 504), ('engine_exited', 503), ('invalid_lease', 404), ('analysis_busy', 409)):
            with self.subTest(code=code):
                self.analyse.side_effect = EngineError(code)
                response = self.post()
                self.assertEqual((response.status_code, response.json()), (status, {'error': code}))
        response = self.client.post(
            reverse('chess:game-move', args=[self.game.pk]), {'move': 'e2e4', 'fen': self.game.current_fen},
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)

    def test_scores_use_white_perspective_and_mutually_exclusive_units(self):
        board = chess.Board()
        board.push_uci('e2e4')
        self.game.moves = ['e2e4']
        self.game.current_fen = board.fen()
        self.game.mode = Game.Mode.COMPUTER
        self.game.player_color = Game.Color.BLACK
        self.game.save()
        for score, expected in (
            (chess.engine.Cp(-75), {'centipawn': 75}),
            (chess.engine.Cp(75), {'centipawn': -75}),
            (chess.engine.Mate(3), {'mate': -3}),
        ):
            with self.subTest(score=score):
                self.analyse.return_value = {
                    'pv': [chess.Move.from_uci('e7e5')],
                    'score': chess.engine.PovScore(score, chess.BLACK),
                }
                response = self.post()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {
                    'fen': self.game.current_fen, 'san': 'e5', 'uci': 'e7e5',
                    'move_description': '黑方的兵從 e7 走到 e5。',
                } | expected)

    def test_white_move_and_failed_engine_output(self):
        Game.objects.filter(pk=self.game.pk).update(mode=Game.Mode.COMPUTER)
        self.assertEqual(self.post().json(), {
            'fen': self.game.current_fen, 'san': 'e4', 'uci': 'e2e4',
            'move_description': '白方的兵從 e2 走到 e4。', 'centipawn': 75,
        })
        self.analyse.return_value['pv'] = [chess.Move.from_uci('e2e5')]
        response = self.post()
        self.assertEqual((response.status_code, response.json()), (503, {'error': 'analysis_unavailable'}))

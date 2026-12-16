import json
from functools import partial

import chess
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from .board import NAMES, saved_board
from .engine import EngineError, manager
from .models import Game
from .review import is_review_eligible, review_fingerprint
from .review_store import queue_review


def player_to_move(game, board):
    return board.turn == (game.player_color == Game.Color.WHITE)


def schedule_finished_review(game):
    if is_review_eligible(game):
        from .tasks import dispatch_review

        review, attempt = queue_review(game, review_fingerprint(game))
        if attempt is not None:
            transaction.on_commit(partial(dispatch_review, review.pk, attempt))


def save_move(game, board, move):
    position = Game.objects.filter(
        pk=game.pk, current_fen=game.current_fen, history_fen=game.history_fen,
        moves=game.moves, status=Game.Status.ONGOING,
        mode=game.mode, player_color=game.player_color, computer_strength=game.computer_strength,
    )
    board.push(move)
    moves = [*game.moves, move.uci()]
    fen = board.fen()
    outcome = board.outcome()
    status = Game.Status.FINISHED if outcome else Game.Status.ONGOING
    result = outcome.result() if outcome else game.result
    with transaction.atomic():
        if not position.update(moves=moves, current_fen=fen, status=status, result=result):
            return JsonResponse({'error': 'stale_position'}, status=409)
        if outcome:
            game.moves, game.current_fen, game.status, game.result = moves, fen, status, result
            schedule_finished_review(game)
    move_notice = None
    if outcome and outcome.termination == chess.Termination.CHECKMATE:
        color = Game.Color.WHITE if outcome.winner == chess.WHITE else Game.Color.BLACK
        move_notice = {'kind': 'checkmate', 'color': color}
    elif outcome is None and board.is_check():
        color = Game.Color.WHITE if board.turn == chess.WHITE else Game.Color.BLACK
        move_notice = {'kind': 'check', 'color': color}
    return JsonResponse({'fen': fen, 'status': status, 'result': result, 'move_notice': move_notice})


def describe_move(board, move, san):
    side, opponent = ('白方', '黑方') if board.turn == chess.WHITE else ('黑方', '白方')
    origin = chess.square_name(move.from_square)
    destination = chess.square_name(move.to_square)
    if board.is_castling(move):
        rank = origin[1]
        if board.is_kingside_castling(move):
            wing, rook_from, rook_to = '王翼', 'h', 'f'
        else:
            wing, rook_from, rook_to = '后翼', 'a', 'd'
        parts = [
            f'{side}進行{wing}易位',
            f'王從 {origin} 走到 {destination}',
            f'車從 {rook_from}{rank} 走到 {rook_to}{rank}',
        ]
    else:
        piece = NAMES[chess.piece_symbol(board.piece_type_at(move.from_square))]
        parts = [f'{side}的{piece}從 {origin} 走到 {destination}']
        if board.is_en_passant(move):
            captured_square = destination[0] + origin[1]
            parts.append(f'吃掉 {captured_square} 的{opponent}兵（吃過路兵）')
        elif (captured := board.piece_type_at(move.to_square)) is not None:
            parts.append(f'吃掉{opponent}的{NAMES[chess.piece_symbol(captured)]}')
        if move.promotion:
            parts.append(f'升變為{NAMES[chess.piece_symbol(move.promotion)]}')
    if san.endswith('#'):
        parts.append('並將殺')
    elif san.endswith('+'):
        parts.append('並將軍')
    return '，'.join(parts) + '。'


@login_required
@require_POST
def game_move(request, game_id):
    try:
        data = json.loads(request.body)
        move_text = data['move']
        expected_fen = data['fen']
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'error': 'invalid_request'}, status=400)
    with transaction.atomic():
        game = get_object_or_404(Game.objects.visible().select_for_update(), pk=game_id, room__owner=request.user)
        if game.current_fen != expected_fen:
            return JsonResponse({'error': 'stale_position'}, status=409)
        if game.status != Game.Status.ONGOING:
            return JsonResponse({'error': 'game_finished'}, status=400)
        try:
            board = saved_board(game)
            if game.mode == Game.Mode.COMPUTER and not player_to_move(game, board):
                return JsonResponse({'error': 'wrong_turn'}, status=409)
            move = chess.Move.from_uci(move_text)
            if move not in board.legal_moves:
                raise ValueError('Illegal move')
        except (ValueError, TypeError):
            return JsonResponse({'error': 'invalid_move'}, status=400)
        return save_move(game, board, move)

@login_required
@require_POST
def game_claim_draw(request, game_id):
    with transaction.atomic():
        game = get_object_or_404(Game.objects.visible().select_for_update(), pk=game_id, room__owner=request.user)
        if game.status != Game.Status.ONGOING:
            return JsonResponse({'error': 'game_finished'}, status=400)
        try:
            board = saved_board(game)
            if game.mode == Game.Mode.COMPUTER and not player_to_move(game, board):
                return JsonResponse({'error': 'wrong_turn'}, status=409)
            if not board.can_claim_draw():
                return JsonResponse({'error': 'draw_unavailable'}, status=400)
        except ValueError:
            return JsonResponse({'error': 'invalid_position'}, status=400)
        game.status = Game.Status.FINISHED
        game.result = Game.Result.DRAW
        game.save(update_fields=['status', 'result'])
        schedule_finished_review(game)
    return JsonResponse({'status': game.status, 'result': game.result})



@login_required
@require_POST
def engine_start(request, game_id):
    game = get_object_or_404(Game.objects.visible(), pk=game_id, room__owner=request.user)
    if not game.uses_stockfish:
        return JsonResponse({'error': 'invalid_mode'}, status=409)
    try:
        token = manager.start(settings.STOCKFISH_PATH)
    except EngineError:
        return JsonResponse({'error': 'engine_unavailable'}, status=503)
    leases = request.session.get('engine_leases', {})
    leases[token] = game_id
    request.session['engine_leases'] = leases
    return JsonResponse({'token': token})


@login_required
@require_POST
def engine_lease(request, game_id):
    game = get_object_or_404(Game.objects.visible(), pk=game_id, room__owner=request.user)
    if not game.uses_stockfish:
        return JsonResponse({'error': 'invalid_mode'}, status=409)
    try:
        data = json.loads(request.body)
        token = data['token']
        action = data['action']
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'error': 'invalid_request'}, status=400)
    leases = request.session.get('engine_leases', {})
    if not isinstance(token, str) or leases.get(token) != game_id:
        return JsonResponse({'error': 'invalid_lease'}, status=404)
    if action == 'renew':
        ok = manager.renew(token)
    elif action == 'stop':
        ok = manager.stop(token)
        leases.pop(token, None)
        request.session['engine_leases'] = leases
    else:
        return JsonResponse({'error': 'invalid_action'}, status=400)
    return JsonResponse({'ok': ok}, status=200 if ok else 404)

def engine_error_response(exc):
    code = str(exc)
    status = {'invalid_lease': 404, 'analysis_busy': 409, 'analysis_timeout': 504}.get(code, 503)
    return JsonResponse({'error': code}, status=status)


@login_required
@require_POST
def computer_move(request, game_id):
    owned = Game.objects.visible().filter(pk=game_id, room__owner=request.user)
    game = get_object_or_404(owned)
    try:
        data = json.loads(request.body)
        expected_fen, token = data['fen'], data['token']
        if not isinstance(expected_fen, str) or not isinstance(token, str):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'error': 'invalid_request'}, status=400)
    if game.mode != Game.Mode.COMPUTER:
        return JsonResponse({'error': 'invalid_mode'}, status=409)
    if game.status != Game.Status.ONGOING:
        return JsonResponse({'error': 'game_finished'}, status=409)
    if game.current_fen != expected_fen:
        return JsonResponse({'error': 'stale_position'}, status=409)
    if request.session.get('engine_leases', {}).get(token) != game_id:
        return JsonResponse({'error': 'invalid_lease'}, status=404)
    try:
        board = saved_board(game)
        if not board.is_valid():
            raise ValueError
    except (ValueError, TypeError):
        return JsonResponse({'error': 'invalid_position'}, status=409)
    if board.is_game_over():
        return JsonResponse({'error': 'game_finished'}, status=409)
    if player_to_move(game, board):
        return JsonResponse({'error': 'wrong_turn'}, status=409)

    try:
        move = manager.play(token, board, settings.STOCKFISH_ANALYSIS_SECONDS, game.computer_strength)
    except EngineError as exc:
        return engine_error_response(exc)
    if not isinstance(move, chess.Move) or move not in board.legal_moves:
        return JsonResponse({'error': 'move_unavailable'}, status=503)

    with transaction.atomic():
        get_object_or_404(owned.select_for_update())
        return save_move(game, board, move)


@login_required
@require_POST
def engine_analysis(request, game_id):
    owned = Game.objects.visible().filter(pk=game_id, room__owner=request.user)
    game = get_object_or_404(owned)
    if not game.uses_stockfish:
        return JsonResponse({'error': 'invalid_mode'}, status=409)
    try:
        data = json.loads(request.body)
        expected_fen = data['fen']
        token = data.get('token')
        if not isinstance(expected_fen, str) or (token is not None and not isinstance(token, str)):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({'error': 'invalid_request'}, status=400)

    if game.status == Game.Status.FINISHED:
        return JsonResponse({'error': 'game_finished'}, status=409)
    if game.current_fen != expected_fen:
        return JsonResponse({'error': 'stale_position'}, status=409)
    if not token:
        return JsonResponse({'error': 'engine_not_ready'}, status=409)
    if request.session.get('engine_leases', {}).get(token) != game_id:
        return JsonResponse({'error': 'invalid_lease'}, status=404)
    try:
        board = saved_board(game)
        if not board.is_valid() or game.status != Game.Status.ONGOING:
            raise ValueError
    except (ValueError, TypeError):
        return JsonResponse({'error': 'invalid_position'}, status=409)
    if board.is_game_over():
        return JsonResponse({'error': 'game_finished'}, status=409)
    if game.mode == Game.Mode.COMPUTER and not player_to_move(game, board):
        return JsonResponse({'error': 'wrong_turn'}, status=409)

    both_sides = game.mode == Game.Mode.BOTH
    candidate_count = min(3, board.legal_moves.count()) if both_sides else 1
    options = {'multipv': candidate_count} if both_sides else {}
    try:
        info = manager.analyse(token, board, settings.STOCKFISH_ANALYSIS_SECONDS, **options)
    except EngineError as exc:
        return engine_error_response(exc)

    # Search runs outside a transaction. A move or draw can finish while the engine works.
    if not owned.filter(
        current_fen=expected_fen, history_fen=game.history_fen, moves=game.moves, status=Game.Status.ONGOING,
    ).exists():
        if not owned.exists():
            raise Http404
        return JsonResponse({'error': 'stale_position'}, status=409)
    lines = info if both_sides else [info]
    if len(lines) != candidate_count:
        return JsonResponse({'error': 'analysis_unavailable'}, status=503)

    candidates = []
    seen = set()
    for line in lines:
        variation = line.get('pv')
        evaluation = line.get('score')
        if not variation or variation[0] not in board.legal_moves or evaluation is None:
            return JsonResponse({'error': 'analysis_unavailable'}, status=503)
        move = variation[0]
        score = evaluation.white()
        mate = score.mate()
        if move in seen or mate == 0:
            return JsonResponse({'error': 'analysis_unavailable'}, status=503)
        seen.add(move)
        scoring = {'mate': mate} if mate is not None else {'centipawn': score.score()}
        candidates.append({'san': board.san(move), 'uci': move.uci()} | scoring)

    best = candidates[0]
    result = {
        'fen': expected_fen,
        'move_description': describe_move(board, lines[0]['pv'][0], best['san']),
    } | best
    if both_sides:
        result['candidates'] = candidates
    return JsonResponse(result)

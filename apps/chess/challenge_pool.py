"""Find internal question snapshots in finished games across the site."""

from hashlib import sha256

from .models import Game, GameReview
from .review import replay_positions, review_board, review_fingerprint


MAX_CANDIDATES_PER_GAME = 12


def finished_games(after_id=0, limit=20):
    return Game.objects.filter(status=Game.Status.FINISHED, pk__gt=after_id).order_by("pk")[:limit]


def _key_positions(game, review, move_count):
    if (review is None or review.game_id != game.pk or review.status != GameReview.Status.COMPLETE
            or review.fingerprint != review_fingerprint(game)):
        return {}
    positions = {}
    for priority, key_move in enumerate(review.key_moves):
        index = key_move["index"]
        if 1 <= index <= move_count:
            # A computer mistake creates a question on its reply, not on the mistake itself.
            ply = index if key_move["kind"] == "computer_chance" else index - 1
            positions.setdefault(ply, priority)
    return positions


def candidate_positions(game, review=None):
    """Yield bounded, distinct snapshots, with reviewed key positions first.

    These snapshots include private move prefixes for server-side validation only.
    Stockfish analysis is required before a candidate can become a question.
    """
    if game.status != Game.Status.FINISHED:
        return
    try:
        board = review_board(game)
    except (AttributeError, TypeError, ValueError):
        return
    outcome = board.outcome()
    if game.result != (outcome.result() if outcome else Game.Result.DRAW):
        return

    move_count = len(board.move_stack)
    key_positions = _key_positions(game, review, move_count)
    ranked_positions = {}
    for ply, position in replay_positions(board):
        if position.is_game_over():
            break
        if ply == move_count and ply not in key_positions:
            break
        if position.legal_moves.count() < 2:
            continue

        # Keep castling and en-passant rights, but not the original move number or clock.
        signature = " ".join(position.fen().split()[:4])
        if ply in key_positions:
            rank = (0, key_positions[ply])
        else:
            tactical = position.is_check() or position.is_capture(board.move_stack[ply])
            rank = (1, not tactical, -ply)
        previous = ranked_positions.get(signature)
        if previous is None or rank < previous[0]:
            ranked_positions[signature] = (rank, ply)

    ranked = sorted(ranked_positions.items(), key=lambda item: item[1][0])
    for signature, (_, ply) in ranked[:MAX_CANDIDATES_PER_GAME]:
        yield {
            "position_key": sha256(signature.encode()).hexdigest(),
            "history_fen": game.history_fen,
            "history_moves": game.moves[:ply],
        }

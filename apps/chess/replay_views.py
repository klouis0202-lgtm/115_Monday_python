from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .board import NAMES, SYMBOLS, board_context
from .manual_review import ManualReview
from .models import Game
from .review import replay_positions, review_board


ENDING_LABELS = {
    "stalemate": "逼和",
    "insufficient_material": "子力不足",
    "seventyfive_moves": "七十五步規則",
    "fivefold_repetition": "五次重複局面",
}
EVENT_LABELS = {
    "capture": "吃子", "check": "將軍", "checkmate": "將殺",
    "castling": "易位", "promotion": "升變",
}


def replay_summary(review, game, board):
    summary = review.summary(game, board)
    ending = ENDING_LABELS.get(summary["ending"], game.get_result_display())
    if summary["ending"] == "checkmate":
        ending = "白方將殺" if game.result == Game.Result.WHITE_WIN else "黑方將殺"
    return {
        "ending": ending,
        "moves": summary["moves"],
        "material_difference": summary["material_difference"],
        "events": [
            {**event, "label": "、".join(EVENT_LABELS[kind] for kind in event["kinds"])}
            for event in summary["events"]
        ],
    }


def replay_context(game, orientation=Game.Color.WHITE, *, include_summary=False, initial_ply=0):
    if game.status == Game.Status.LEGACY:
        return {}
    try:
        board = review_board(game)
    except (TypeError, ValueError):
        return {}

    positions = []
    notation = ""
    summary = ManualReview() if include_summary else None
    for index, position in replay_positions(board):
        positions.append({"fen": position.fen(), "move": notation})
        if index < len(board.move_stack):
            next_move = board.move_stack[index]
            notation = position.variation_san([next_move])
            if summary:
                summary.record(position, next_move, notation, index + 1)
    if not 0 <= initial_ply < len(positions):
        initial_ply = 0
    initial_position = positions[initial_ply]
    context = {
        "replay": {"positions": positions, "symbols": SYMBOLS, "names": NAMES, "initialPly": initial_ply},
        "replay_notation": initial_position["move"],
        **board_context(initial_position["fen"], orientation),
    }
    if summary:
        context["replay_summary"] = replay_summary(summary, game, board)
    return context


@never_cache
@login_required
@require_safe
def game_replay(request, game_id):
    game = get_object_or_404(
        Game.objects.visible(), pk=game_id, room__owner=request.user,
        status__in=(Game.Status.FINISHED, Game.Status.LEGACY),
    )
    try:
        initial_ply = int(request.GET.get("ply", "0"))
    except ValueError:
        initial_ply = 0
    context = replay_context(game, game.player_color, include_summary=True, initial_ply=initial_ply)
    return render(request, "chess/game_replay.html", {"game": game, **context})

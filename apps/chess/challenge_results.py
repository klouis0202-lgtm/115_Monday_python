"""Project revealed challenge evidence onto an anonymous replay board."""
import chess
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum

from apps.accounts.display_names import public_display_name

from .board import NAMES, SYMBOLS, board_context
from .challenge_scoring import line_feedback
from .challenge_sessions import QUESTION_COUNT
from .models import ChallengeAnswer


def question_board(question):
    board = chess.Board(question.history_fen)
    for move in question.history_moves:
        board.push_uci(move)
    return board


def replay_line(board, line):
    positions = [{"fen": board.board_fen(), "move": ""}]
    line_board = board.copy()
    for uci in line:
        move = line_board.parse_uci(uci)
        notation = line_board.san(move)
        line_board.push(move)
        positions.append({"fen": line_board.board_fen(), "move": notation})
    return {"positions": positions, "symbols": SYMBOLS, "names": NAMES}


def answer_result(question, answer, selected_line):
    board = question_board(question)
    orientation = "white" if board.turn else "black"
    context = {
        "question": {"number": question.number},
        **board_context(board.fen(), orientation),
    }
    if not question.solution:
        return context
    recommended = question.solution[0]
    recommended_san, explanation = line_feedback(board, recommended)
    played = answer.feedback if answer else None
    submitted_san = board.san(board.parse_uci(answer.move)) if answer else ""
    show_submitted = selected_line == "submitted" and bool(played)
    line = played["line"] if show_submitted else recommended["line"]
    return context | {
        "replay": replay_line(board, line),
        "result": {
            "recommended": recommended_san, "submitted": submitted_san,
            "score": answer.score if answer else None,
            "comment": played["comment"] if played else explanation,
            "show_submitted": show_submitted, "submitted_line": bool(played),
        },
    }


def leaderboard(challenge):
    rows = list(ChallengeAnswer.objects.filter(question__challenge=challenge).values("player_id").annotate(
        answers=Count("pk"), graded=Count("score"), total=Sum("score"),
    ).filter(answers=QUESTION_COUNT).order_by("-total", "player_id"))
    if any(row["graded"] != QUESTION_COUNT for row in rows):
        return None
    players = get_user_model().objects.select_related("profile").in_bulk(row["player_id"] for row in rows)
    standings = []
    previous_total = None
    rank = 0
    for place, row in enumerate(rows, start=1):
        player = players.get(row["player_id"])
        if player is None:
            continue
        total = row["total"]
        if total != previous_total:
            rank = place
            previous_total = total
        standings.append({"rank": rank, "name": public_display_name(player), "total": total})
    return standings

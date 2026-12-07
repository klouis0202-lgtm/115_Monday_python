from .gameplay import describe_move
from .models import Game
from .review import player_evaluation, replay_positions

MATERIAL_CHANGE = 180
DECIDED_ADVANTAGE = 600
MAX_COMPARISONS = 24


def comparison_value(point):
    if point['kind'] == 'cp':
        return max(-DECIDED_ADVANTAGE, min(point['cp'], DECIDED_ADVANTAGE))
    return 1000 if point['side'] == 'player' else -1000


def direct_assessment(before, after, player_turn):
    if after and after['kind'] == 'terminal':
        return 'checkmate' if after['reason'] == 'checkmate' else 'draw'
    if player_turn or not before or not after:
        return None
    swing = comparison_value(after) - comparison_value(before)
    if abs(swing) >= MATERIAL_CHANGE:
        return 'computer_chance' if swing > 0 else 'computer_advantage'
    return None


def player_candidate_priority(position, before, after, timeline_sign):
    if not before or not after or after['kind'] == 'terminal':
        return None
    before_value, after_value = comparison_value(before), comparison_value(after)
    swing = abs(after_value - before_value)
    if swing >= MATERIAL_CHANGE:
        return (2, swing)
    if timeline_sign * after_value > -DECIDED_ADVANTAGE:
        return (1, int(position.is_check()), -abs(after_value))
    return None


def assess_player_move(position, move, swing, player_color, search):
    alternatives = [alternative for alternative in position.legal_moves if alternative != move]
    if not alternatives:
        return None, True
    played = search(position, root_moves=[move])
    other = search(position, root_moves=alternatives)
    actual = player_evaluation(played.get('score'), player_color)
    alternative = player_evaluation(other.get('score'), player_color)
    line = other.get('pv')
    if actual is None or alternative is None or not line or line[0] not in alternatives:
        return None, False

    difference = comparison_value(actual) - comparison_value(alternative)
    if swing <= -MATERIAL_CHANGE and difference <= -MATERIAL_CHANGE:
        kind = 'blunder'
    elif swing > -MATERIAL_CHANGE and difference >= MATERIAL_CHANGE:
        kind = 'conversion' if comparison_value(actual) >= MATERIAL_CHANGE else 'defense'
    else:
        return None, True
    return {
        'kind': kind, 'actual': actual, 'alternative': alternative,
        'alternative_san': position.san(line[0]),
    }, True


def assess_key_moves(board, points, player_color, assessments, search, checkpoint, *, both_sides=False):
    candidates = []
    for index, position in replay_positions(board):
        key = str(index + 1)
        if key in assessments:
            continue
        before, after = points.get(str(index)), points.get(key)
        player_turn = both_sides or position.turn == (player_color == Game.Color.WHITE)
        kind = direct_assessment(before, after, player_turn)
        if kind:
            assessments[key] = {'kind': kind}
            checkpoint()
        elif player_turn:
            # The timeline stays White-relative in both-sides mode, even on Black's turn.
            timeline_sign = -1 if both_sides and not position.turn else 1
            priority = player_candidate_priority(position, before, after, timeline_sign)
            if priority is not None:
                swing = timeline_sign * (comparison_value(after) - comparison_value(before))
                candidates.append((priority, index, swing))

    # Keep comparison work bounded. Already evaluated candidates consume the same budget on retries.
    compared = sum(entry is None or 'actual' in entry for entry in assessments.values())
    available = max(0, MAX_COMPARISONS - compared)
    selected = {index: swing for _, index, swing in sorted(candidates, reverse=True)[:available]}
    complete = True
    for index, position in replay_positions(board):
        if index not in selected:
            continue
        key = str(index + 1)
        moving_color = (Game.Color.WHITE if position.turn else Game.Color.BLACK) if both_sides else player_color
        assessment, evaluated = assess_player_move(
            position, board.move_stack[index], selected[index], moving_color, search,
        )
        if evaluated:
            assessments[key] = assessment
            checkpoint()
        else:
            complete = False
    return complete


def build_key_moves(board, points, assessments, *, both_sides=False):
    key_moves = []
    for index, position in replay_positions(board):
        decision = assessments.get(str(index + 1))
        if not decision:
            continue

        move = board.move_stack[index]
        san = position.san(move)
        side = 'white' if position.turn else 'black'
        fact = describe_move(position, move, san)
        kind = decision['kind']
        comment = None
        if kind == 'checkmate':
            fact += '白方獲勝。' if position.turn else '黑方獲勝。'
        elif kind == 'draw':
            fact += '這步使對局依規則判定和棋。'
        else:
            if 'actual' in decision:
                labels = ('你方', '電腦')
                if both_sides:
                    labels = ('白方', '黑方') if position.turn else ('黑方', '白方')
                display_sign = -1 if both_sides and not position.turn else 1
                actual = evaluation_text(decision['actual'], *labels, display_sign=display_sign)
                alternative = evaluation_text(decision['alternative'], *labels, display_sign=display_sign)
                comment = f'實戰走法評估為{actual}。若改下 {decision["alternative_san"]}，評估為{alternative}。'
            else:
                before, after = points[str(index)], points[str(index + 1)]
                comment = f'評估從{evaluation_text(before)}變為{evaluation_text(after)}。'

        key_moves.append({
            'index': index + 1, 'round': position.fullmove_number, 'side': side, 'san': san,
            'kind': kind, 'fact': fact, 'engine_comment': comment,
        })
    return key_moves


def evaluation_text(point, player='你方', opponent='電腦', *, display_sign=1):
    if point['kind'] == 'mate':
        side = player if point['side'] == 'player' else opponent
        return f'{side}可在 {point["distance"]} 步內將殺'
    score = point['cp']
    if score == 0:
        return '均勢（0.00）'
    side = player if score > 0 else opponent
    return f'{side}有利（{display_sign * score / 100:+.2f}）'

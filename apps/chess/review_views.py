from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .group_share_views import get_active_group_share
from .models import Game
from .review import is_review_eligible, review_fingerprint, reviews_both_sides
from .review_store import get_review, queue_review, review_state
from .tasks import dispatch_review


def review_response(game, review=None, empty_state="idle"):
    response = {"state": empty_state, "result": game.result, "points": [], "key_moves": []}
    if review is not None:
        response["state"] = review_state(review, require_key_moves=reviews_both_sides(game))
        response["key_moves"] = review.key_moves
        if isinstance(game.moves, list):
            response["points"] = [review.points.get(str(index)) for index in range(len(game.moves) + 1)]
    return JsonResponse(response)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def game_review(request, game_id):
    posting = request.method == "POST"
    games = Game.objects.visible().filter(pk=game_id, room__owner=request.user)
    with transaction.atomic():
        game = get_object_or_404(games.select_for_update() if posting else games)
        if not is_review_eligible(game):
            raise Http404
        fingerprint = review_fingerprint(game)
        if not posting:
            return review_response(game, get_review(game, fingerprint))
        review, attempt = queue_review(game, fingerprint)
    if attempt is not None and not dispatch_review(review.pk, attempt):
        review = get_review(game, fingerprint)
    return review_response(game, review)


@never_cache
@login_required
@require_safe
def group_game_review(request, group_id, share_id):
    share = get_active_group_share(request.user, group_id, share_id)
    if not is_review_eligible(share.game):
        return review_response(share.game, empty_state="disabled")
    return review_response(share.game, get_review(share.game, review_fingerprint(share.game)))

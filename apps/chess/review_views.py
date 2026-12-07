from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import Game
from .review import is_review_eligible, review_fingerprint
from .review_store import get_review, queue_review, review_state
from .tasks import dispatch_review


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def game_review(request, game_id):
    game = get_object_or_404(Game, pk=game_id, room__owner=request.user)
    if not is_review_eligible(game):
        raise Http404
    fingerprint = review_fingerprint(game)
    if request.method == "POST":
        review, attempt = queue_review(game, fingerprint)
        if attempt is not None and not dispatch_review(review.pk, attempt):
            review = get_review(game, fingerprint)
    else:
        review = get_review(game, fingerprint)

    response = {"state": "idle", "result": game.result, "points": [], "key_moves": []}
    if review is not None:
        response["state"] = review_state(review, require_key_moves=game.mode == Game.Mode.BOTH)
        response["key_moves"] = review.key_moves
        if isinstance(game.moves, list):
            response["points"] = [review.points.get(str(index)) for index in range(len(game.moves) + 1)]
    return JsonResponse(response)

import logging

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from kombu.exceptions import OperationalError
from redis.exceptions import TimeoutError as RedisTimeout

from .models import Game
from .review import review_fingerprint
from .review_store import fail_queue, get_review, queue_review, review_state
from .tasks import analyse_game_review

logger = logging.getLogger(__name__)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def game_review(request, game_id):
    if not settings.CHESS_GAME_REVIEW_ENABLED:
        raise Http404
    game = get_object_or_404(
        Game, pk=game_id, room__owner=request.user, mode=Game.Mode.COMPUTER,
        status=Game.Status.FINISHED,
    )
    fingerprint = review_fingerprint(game)
    if request.method == "POST":
        review, attempt = queue_review(game, fingerprint)
        if attempt is not None:
            try:
                analyse_game_review.apply_async(args=(review.pk, str(attempt)), retry=False)
            except (OperationalError, RedisTimeout, TimeoutError):
                logger.warning("Could not dispatch chess review %s", review.pk)
                fail_queue(review.pk, attempt)
                review = get_review(game, fingerprint)
    else:
        review = get_review(game, fingerprint)

    response = {"state": "idle", "result": game.result, "points": [], "key_moves": []}
    if review is not None:
        response["state"] = review_state(review)
        response["key_moves"] = review.key_moves
        if isinstance(game.moves, list):
            response["points"] = [review.points.get(str(index)) for index in range(len(game.moves) + 1)]
    return JsonResponse(response)

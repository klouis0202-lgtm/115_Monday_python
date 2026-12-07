from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import Game, GameReview, Room
from .review_store import (
    claim_review, fail_queue, finish_review, get_review, queue_review,
    review_state, save_review_progress,
)


class ReviewStoreTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        owner = get_user_model().objects.create_user(username="review-store-owner")
        room = Room.objects.create(name="Review store", code="review-store", owner=owner)
        cls.game = Game.objects.create(
            room=room, mode=Game.Mode.COMPUTER, status=Game.Status.FINISHED,
        )
        cls.fingerprint = "a" * 64

    def expire(self, review):
        GameReview.objects.filter(pk=review.pk).update(
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        review.refresh_from_db()

    def test_only_one_attempt_can_queue_and_claim_same_review(self):
        self.assertIsNone(get_review(self.game, self.fingerprint))
        review, attempt = queue_review(self.game, self.fingerprint)
        duplicate, duplicate_attempt = queue_review(self.game, self.fingerprint)
        self.assertEqual(duplicate.pk, review.pk)
        self.assertIsNotNone(attempt)
        self.assertIsNone(duplicate_attempt)
        self.assertEqual(review_state(review), GameReview.Status.QUEUED)
        self.assertEqual(claim_review(review.pk, str(attempt)).status, GameReview.Status.RUNNING)
        self.assertIsNone(claim_review(review.pk, attempt))
        self.assertFalse(fail_queue(review.pk, attempt))
        self.assertTrue(finish_review(review.pk, attempt, GameReview.Status.COMPLETE))
        completed, replacement = queue_review(self.game, self.fingerprint)
        self.assertEqual(review_state(completed), GameReview.Status.COMPLETE)
        self.assertIsNone(replacement)

    def test_expired_worker_retains_progress_and_cannot_overwrite_replacement(self):
        review, first = queue_review(self.game, self.fingerprint)
        claim_review(review.pk, first)
        points = {"0": {"kind": "centipawn", "centipawn": 30}}
        assessments = {"1": None}
        self.assertTrue(save_review_progress(review.pk, first, points=points, assessments=assessments))
        self.expire(review)
        self.assertEqual(review_state(review), GameReview.Status.RETRY)
        self.assertFalse(save_review_progress(review.pk, first, points={}, assessments={}))
        self.assertFalse(finish_review(review.pk, first, GameReview.Status.COMPLETE))

        replacement, second = queue_review(self.game, self.fingerprint)
        self.assertEqual(replacement.pk, review.pk)
        self.assertNotEqual(first, second)
        claimed = claim_review(replacement.pk, str(second))
        self.assertEqual(claimed.points, points)
        self.assertEqual(claimed.assessments, assessments)
        self.assertFalse(save_review_progress(review.pk, first, points={}, assessments={}))
        self.assertFalse(finish_review(review.pk, first, GameReview.Status.COMPLETE))
        key_moves = [{"index": 2}]
        self.assertTrue(finish_review(review.pk, second, GameReview.Status.COMPLETE, key_moves=key_moves))
        self.assertEqual(get_review(self.game, self.fingerprint).key_moves, key_moves)

    def test_timeline_only_review_ignores_stale_key_move_completion(self):
        self.game.mode = Game.Mode.BOTH
        self.game.save(update_fields=["mode"])
        review = GameReview.objects.create(
            game=self.game, fingerprint=self.fingerprint, status=GameReview.Status.COMPLETE,
        )
        _, first = queue_review(self.game, self.fingerprint)
        self.assertIsNotNone(first)
        self.assertIsNotNone(claim_review(review.pk, first))
        self.expire(review)
        _, second = queue_review(self.game, self.fingerprint)
        self.assertIsNotNone(claim_review(review.pk, second))
        self.assertFalse(finish_review(review.pk, first, GameReview.Status.COMPLETE, key_moves=[{"index": 1}]))
        self.assertTrue(finish_review(review.pk, second, GameReview.Status.COMPLETE, key_moves=[]))

        completed, attempt = queue_review(self.game, self.fingerprint)
        self.assertIsNone(attempt)
        self.assertTrue(completed.key_moves_complete)
        self.assertEqual(completed.key_moves, [])

    def test_expired_dispatch_cannot_claim_replacement_and_queue_failure_is_retryable(self):
        review, first = queue_review(self.game, self.fingerprint)
        self.expire(review)
        self.assertIsNone(claim_review(review.pk, first))
        self.assertEqual(review_state(review), GameReview.Status.RETRY)
        _, second = queue_review(self.game, self.fingerprint)
        self.assertFalse(fail_queue(review.pk, first))
        self.assertIsNone(claim_review(review.pk, first))
        self.assertTrue(fail_queue(review.pk, second))
        self.assertEqual(review_state(get_review(self.game, self.fingerprint)), GameReview.Status.RETRY)
        _, third = queue_review(self.game, self.fingerprint)
        self.assertNotEqual(second, third)

    def test_different_fingerprint_has_independent_progress(self):
        first, attempt = queue_review(self.game, self.fingerprint)
        claim_review(first.pk, attempt)
        self.assertTrue(save_review_progress(first.pk, attempt, points={"0": {"kind": "missing"}}, assessments={}))
        second, separate_attempt = queue_review(self.game, "b" * 64)
        self.assertNotEqual(first.pk, second.pk)
        self.assertIsNotNone(separate_attempt)
        self.assertEqual(second.points, {})

    def test_invalid_review_stays_unavailable_for_identical_fingerprint(self):
        review, attempt = queue_review(self.game, self.fingerprint)
        claim_review(review.pk, attempt)
        self.assertTrue(finish_review(review.pk, attempt, GameReview.Status.INVALID))
        invalid, replacement = queue_review(self.game, self.fingerprint)
        self.assertEqual(review_state(invalid), GameReview.Status.INVALID)
        self.assertIsNone(replacement)

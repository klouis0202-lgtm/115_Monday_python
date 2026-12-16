from datetime import timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Challenge, ChallengeAnswer, ChallengeInvitee, ChallengeQuestion, GroupApplication, RoomGroup, STARTING_FEN


class ChallengeResultDisplayTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.host = users.create_user(username="result-display-host")
        cls.member = users.create_user(username="result-display-member")
        cls.group = RoomGroup.objects.create(owner=cls.host, name="Oracle trial results")
        GroupApplication.objects.create(group=cls.group, applicant=cls.member, status=GroupApplication.Status.APPROVED)

    def trial(self, *, scoring_version="2", group=True, standings=None):
        trial = Challenge.objects.create(
            host=self.host, group=self.group if group else None,
            reveal_at=timezone.now() - timedelta(minutes=1) if group else None,
            scoring_version=scoring_version, invitation_key=uuid4() if group else None, standings=standings,
        )
        for number in range(1, 6):
            ChallengeQuestion.objects.create(
                challenge=trial, number=number, position_key=str(number), history_fen=STARTING_FEN,
                history_moves=[], solution=[{"move": "e2e4", "line": ["e2e4"], "evaluation": {"kind": "cp", "cp": 36}}],
            )
        if group:
            ChallengeInvitee.objects.create(challenge=trial, player=self.member)
        return trial

    def answer(self, question, player, score):
        ChallengeAnswer.objects.create(
            question=question, player=player, move="e2e4", score=score,
            feedback={"line": ["e2e4"], "comment": "Recorded answer"} if score is not None else None,
        )

    def page(self, trial, *, route="challenge-play", question=1):
        return self.client.get(reverse(f"chess:{route}", args=[trial.public_id]), {"question": question})

    # spectra-scenario: blind-chess-challenges / Partial and empty attempts are ranked
    def test_persisted_results_display_partial_total_and_zero_for_missing_answer(self):
        board = [{"name": "Board member", "total": 20, "rank": 1, "answered": 1, "player_id": self.member.pk}]
        trial = self.trial(standings=board)
        self.answer(trial.questions.first(), self.member, 20)
        self.client.force_login(self.member)
        page = self.page(trial, question=2)
        self.assertEqual(page.context["standings"], board)
        self.assertEqual(page.context["result"]["score"], 0)
        self.assertContains(page, "0／20")
        self.assertContains(page, "20／100")
        self.assertNotContains(page, "不列入排名")

    # spectra-scenario: blind-chess-challenges / A player without current group eligibility requests the room
    def test_observing_host_and_removed_players_private_history(self):
        board = [{"name": "Persisted name", "total": 20, "rank": 1, "answered": 1, "player_id": self.member.pk}]
        trial = self.trial(standings=board)
        self.answer(trial.questions.first(), self.member, 20)
        self.client.force_login(self.host)
        page = self.page(trial)
        self.assertContains(page, "Persisted name")
        self.assertNotContains(page, "已答")
        self.assertNotContains(page, "我的作答")
        GroupApplication.objects.filter(group=self.group, applicant=self.member).update(
            status=GroupApplication.Status.REMOVED,
        )
        self.client.force_login(self.member)
        private = self.page(trial, route="challenge-history")
        self.assertContains(private, "20／100")
        self.assertNotContains(private, "Persisted name")
        self.assertNotIn("standings", private.context)

    # spectra-scenario: blind-chess-challenges / Scoring is still running at the scheduled reveal
    def test_unsettled_trial_does_not_display_a_live_ranking(self):
        trial = self.trial()
        self.answer(trial.questions.first(), self.member, None)
        self.client.force_login(self.member)
        page = self.page(trial)
        self.assertContains(page, 'data-state="ranking-pending"')
        self.assertContains(page, 'data-state="scoring"')
        self.assertIsNone(page.context["standings"])

    # spectra-scenario: blind-chess-challenges / The first-ranked move earns full credit in both modes
    # spectra-scenario: blind-chess-challenges / A previously opened trial retains its version
    def test_solo_result_uses_its_original_scoring_version(self):
        self.client.force_login(self.host)
        for version, points, maximum in (("1", 2, 10), ("2", 20, 100)):
            with self.subTest(version=version):
                trial = self.trial(scoring_version=version, group=False)
                for question in trial.questions.all():
                    self.answer(question, self.host, points)
                page = self.page(trial)
                self.assertContains(page, f"{maximum}／{maximum}")
                self.assertContains(page, f"{points}／{points}")

from datetime import date, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase

from . import weekly_oracle
from .models import Challenge, RoomGroup


TAIPEI = ZoneInfo("Asia/Taipei")
START = date(2026, 12, 13)
END = datetime(2026, 12, 20, tzinfo=TAIPEI)


class WeeklyOracleTests(TestCase):
    def setUp(self):
        self.player = get_user_model().objects.create_user(username="weekly-oracle")
        self.group = RoomGroup.objects.create(owner=self.player, name="Weekly")
        self.other = RoomGroup.objects.create(owner=self.player, name="Other")
        self.board = weekly_oracle.track_trial_week(self.group, END.replace(day=19))

    def trial(self, points, *, group=None, at=None, version="2"):
        return Challenge.objects.create(
            group=group or self.group, host=self.player, reveal_at=at or END.replace(day=19),
            invitation_key=uuid4(), scoring_version=version, standings=points,
        )

    def row(self, total, player_id=None):
        return {"player_id": player_id or self.player.pk, "name": "Player", "total": total}

    # spectra-scenario: blind-chess-challenges / The weekly board averages eligible trials
    # spectra-scenario: blind-chess-challenges / The weekly board averages eligible trials / Four trials yield a weekly score of 90
    def test_four_trials_yield_90_and_other_groups_do_not_count(self):
        for total in (80, 85, 95, 100):
            self.trial([self.row(total)])
        self.trial([self.row(10)], version="1")
        self.trial([self.row(0)], group=self.other)
        self.assertEqual(weekly_oracle.settle_trial_weeks(at=END), 1)
        self.assertEqual(weekly_oracle.settle_trial_weeks(at=END), 0)
        self.board.refresh_from_db()
        self.assertEqual(self.board.trial_count, 4)
        self.assertEqual([(row["rank"], row["score"], row["count"]) for row in self.board.standings],
                         [(1, "90", 4)])

    # spectra-scenario: blind-chess-challenges / The weekly board averages eligible trials
    def test_mean_preserves_zero_scores_and_exact_ties(self):
        self.trial([self.row(80), self.row(60, 51), self.row(70, 52)])
        self.trial([self.row(0), self.row(50, 52)])
        self.assertEqual(weekly_oracle.settle_trial_weeks(at=END), 1)
        self.board.refresh_from_db()
        self.assertEqual([(row["player_id"], row["rank"], row["score"], row["count"])
                          for row in self.board.standings],
                         [(51, 1, "60", 1), (52, 1, "60", 2), (self.player.pk, 3, "40", 2)])

    # spectra-scenario: blind-chess-challenges / The scheduled cutoff determines the trial's week
    def test_close_at_sunday_midnight_belongs_to_next_week(self):
        last_trial = self.trial(None, at=END.replace(day=19, hour=23, minute=59, second=59))
        self.trial([self.row(100)], at=END)
        self.assertEqual(weekly_oracle.settle_trial_weeks(at=END), 0)
        last_trial.standings = [self.row(80)]
        last_trial.save(update_fields=["standings"])
        self.assertEqual(weekly_oracle.settle_trial_weeks(at=END), 1)
        self.board.refresh_from_db()
        self.assertEqual(self.board.standings[0]["score"], "80")

    # spectra-scenario: blind-chess-challenges / An empty week generates no mail
    def test_week_after_last_trial_deleted(self):
        removed = self.trial([self.row(80)])
        removed.delete()
        self.assertEqual(weekly_oracle.settle_trial_weeks(at=END), 1)
        self.board.refresh_from_db()
        self.assertEqual(self.board.standings, [])

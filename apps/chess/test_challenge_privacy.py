from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import chess
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .challenge_sessions import refresh_pool
from .models import Challenge, ChallengeAnalysis, Game, GroupApplication, Room, RoomGroup
from .tasks import process_chess_challenges


class ChallengePrivacyTest(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.source_owner = users.create_user(username="unique-source-owner-219")
        self.host = users.create_user(username="unique-challenge-host-219")
        self.member = users.create_user(username="unique-challenge-member-219")
        self.outsider = users.create_user(username="unique-challenge-outsider-219")
        self.group = RoomGroup.objects.create(name="Challenge group", owner=self.host)
        source_group = RoomGroup.objects.create(name="Source group secret 219", owner=self.source_owner)
        GroupApplication.objects.create(group=self.group, applicant=self.member, status=GroupApplication.Status.APPROVED)
        self.sources = [
            self.make_game("Source room secret A219", ["e2e4", "e7e5", "g1f3", "b8c6"]),
            self.make_game("Source room secret B219", ["d2d4", "d7d5", "c2c4", "e7e6"], source_group),
        ]
        self.clients = {}
        for actor in (self.host, self.member, self.outsider):
            client = Client()
            client.force_login(actor)
            self.clients[actor] = client
        cache.clear()
        refresh_pool()
        for candidate in ChallengeAnalysis.objects.all():
            board = chess.Board(candidate.history_fen)
            for move in candidate.history_moves:
                board.push_uci(move)
            first = next(iter(board.legal_moves))
            candidate.result = [{"move": first.uci(), "line": [first.uci()], "evaluation": {"kind": "cp", "cp": 43219}}]
            candidate.save(update_fields=["result"])

    def make_game(self, room_name, moves, group=None):
        room = Room.objects.create(owner=self.source_owner, group=group, name=room_name)
        board = chess.Board()
        for move in moves:
            board.push_uci(move)
        return Game.objects.create(room=room, name=room_name + " game", moves=moves, current_fen=board.fen(),
                                   status=Game.Status.FINISHED, result=Game.Result.DRAW)

    def assert_anonymous(self, response):
        content = response.content.decode()
        for source in self.sources:
            self.assertNotIn(source.code, content)
            self.assertNotIn(source.name, content)
            self.assertNotIn(reverse("chess:game-replay", args=[source.pk]), content)
        for value in (
            self.source_owner.username, "Source group secret 219", "Source room secret",
            "history_fen", "history_moves", "position_key",
        ):
            self.assertNotIn(value, content)
        self.assertIn("private", response.headers["Cache-Control"])
        self.assertIn("no-store", response.headers["Cache-Control"])

    # spectra-scenario: blind-chess-challenges / A host or participant opens a challenge before reveal
    # spectra-scenario: blind-chess-challenges / The first-ranked move earns full credit in both modes
    # spectra-scenario: blind-chess-challenges / A previously opened trial retains its version
    def test_source_stays_private_and_challenge_survives_source_deletion(self):
        host = self.clients[self.host]
        opened = host.post(reverse("chess:challenge-start"))
        self.assertEqual(opened.status_code, 302)
        challenge = Challenge.objects.get(host=self.host)
        for question in challenge.questions.all():
            page = host.get(opened.url, {"question": question.number})
            self.assert_anonymous(page)
            self.assertNotContains(page, "43219")
            self.assertNotContains(page, 'data-state="scoring"')
            endpoint = reverse("chess:challenge-answer", args=[challenge.public_id, question.number])
            response = host.post(endpoint, {"move": question.solution[0]["move"]})
            self.assert_anonymous(response)
            self.assertEqual(set(response.json()), {"accepted", "move"})
        Game.objects.filter(pk__in=[source.pk for source in self.sources]).delete()
        process_chess_challenges.run()
        page = host.get(opened.url, {"question": 1})
        self.assert_anonymous(page)
        self.assertEqual(page.context["total"], 100)
        self.assertEqual(len(page.context["question_links"]), 5)

    # spectra-scenario: blind-chess-challenges / A host or participant opens a challenge before reveal
    # spectra-scenario: blind-chess-challenges / The first-ranked move earns full credit in both modes
    def test_multiplayer_pages_and_validation_exclude_hidden_data_at_every_stage(self):
        host, member, outsider = (self.clients[player] for player in (self.host, self.member, self.outsider))
        local_cutoff = timezone.localtime(timezone.now() + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M")
        response = host.post(reverse("chess:challenge-group", args=[self.group.pk]), {
            "name": "Privacy challenge", "reveal_at": local_cutoff,
            "invitation_key": uuid4(), "invitees": [self.host.pk, self.member.pk],
        })
        self.assertEqual(response.status_code, 302)
        url = response.url
        challenge = Challenge.objects.get(group=self.group)
        self.assertEqual(outsider.get(url).status_code, 404)
        question = challenge.questions.first()
        endpoint = reverse("chess:challenge-answer", args=[challenge.public_id, question.number])
        failed = member.post(endpoint, {"move": "a1a8"})
        self.assertEqual(failed.json(), {"error": "illegal_move"})
        self.assert_anonymous(failed)
        for item in challenge.questions.all():
            commit = host.post(reverse("chess:challenge-answer", args=[challenge.public_id, item.number]),
                               {"move": item.solution[0]["move"]})
            self.assertEqual(commit.status_code, 200)
        with patch("apps.chess.challenge_sessions.refresh_pool"):
            process_chess_challenges.run()
        for actor in (host, member):
            before = actor.get(url)
            self.assert_anonymous(before)
            self.assertNotContains(before, "43219")
            self.assertNotContains(before, 'data-state="ranking-complete"')
            self.assertNotIn("result", before.context)
        self.assertEqual(member.get(url).context["answer_count"], 0)
        self.assertEqual(host.get(url).context["answer_count"], 5)

        with patch("apps.chess.challenge_views.timezone.now", return_value=challenge.reveal_at):
            with patch("apps.chess.challenge_sessions.refresh_pool"):
                process_chess_challenges.run()
            for actor in (host, member):
                after = actor.get(url)
                self.assert_anonymous(after)
                self.assertContains(after, 'data-state="ranking-complete"')
                self.assertEqual(after.context["standings"][0]["total"], 100)
            self.assertEqual(member.get(url).context["result"]["submitted"], "")

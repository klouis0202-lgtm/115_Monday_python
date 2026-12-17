import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.templatetags.static import static
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Game, Room


class ReviewPageTest(TestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username='review-page')
        self.client.force_login(owner)
        self.room = Room.objects.create(owner=owner, name='Review page', code='review-page')

    def open_page(self, **kwargs):
        game = Game.objects.create(room=self.room, **kwargs)
        return self.client.get(reverse('chess:game-detail', args=[game.pk]))

    # spectra-scenario: post-game-computer-review / Finished game opens while evaluation is pending
    # spectra-scenario: stockfish-position-analysis / Finished game
    def test_finished_game_shows_result_before_review(self):
        response = self.open_page(mode='computer', status='finished', result='0-1', player_color='black')
        self.assertContains(response, '黑方勝')
        self.assertContains(response, 'id="chess-board"')
        self.assertContains(response, 'id="game-review"')
        self.assertContains(response, '<dialog class="panel review"')
        self.assertContains(response, 'id="open-game-review"')
        self.assertNotContains(response, 'id="analysis-toggle"')
        self.assertContains(response, 'id="review-key-section"')
        page = response.content.decode()
        self.assertLess(page.index('黑方勝'), page.index('id="game-review"'))
        self.assertContains(response, '等待載入賽後分析')

    def test_finished_control_both_sides_game_has_white_perspective_chart_and_key_moves(self):
        response = self.open_page(mode='both', status='finished', result='0-1', player_color='black')
        self.assertContains(response, '黑方勝')
        self.assertContains(response, 'id="review-chart"')
        self.assertContains(response, '<dialog class="panel review"')
        self.assertContains(response, '正分有利白方，負分有利黑方。')
        self.assertContains(response, 'id="review-key-section"')
        self.assertContains(response, 'id="review-key-moves"')

    def test_ongoing_games_do_not_offer_review(self):
        for mode in Game.Mode:
            with self.subTest(mode=mode):
                self.assertNotContains(self.open_page(mode=mode, status='ongoing'), 'id="game-review"')

    # spectra-scenario: post-game-computer-review / All modes link key moves to replay positions
    def test_all_finished_modes_provide_the_owner_replay_route_to_stockfish_analysis(self):
        for mode in Game.Mode:
            with self.subTest(mode=mode):
                response = self.open_page(mode=mode, status="finished", result="0-1", player_color="black")
                game = self.room.games.latest("pk")
                url = reverse("chess:game-replay", args=[game.pk])
                self.assertContains(response, 'id="game-review"')
                self.assertContains(response, f'data-replay-url="{url}"')
                if mode == Game.Mode.MANUAL:
                    self.assertNotContains(response, 'data-engine-start=')
                    self.assertContains(response, 'data-perspective="white"')

    @override_settings(DEBUG=True)
    def test_finished_games_use_content_versioned_review_assets(self):
        for mode in Game.Mode:
            page = self.open_page(mode=mode, status='finished', result='0-1').content.decode()
            for attribute, asset in [('href', 'chess/css/game_review.css'), ('src', 'chess/js/game_review.js')]:
                with self.subTest(mode=mode, asset=asset):
                    content = Path(finders.find(asset)).read_bytes()
                    version = hashlib.md5(content, usedforsecurity=False).hexdigest()[:12]
                    self.assertIn(f'{attribute}="{static(asset)}?v={version}"', page)

    def test_production_game_assets_use_manifest_urls_without_query_versions(self):
        with TemporaryDirectory() as directory, override_settings(
            DEBUG=False,
            STATIC_ROOT=directory,
            STORAGES={'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'}},
        ):
            call_command('collectstatic', interactive=False, verbosity=0)
            response = self.open_page(mode='both', status='finished', result='0-1')
            for attribute, asset in (
                ('href', 'chess/css/game_detail.css'), ('src', 'chess/js/game_detail.js'),
                ('href', 'chess/css/game_review.css'), ('src', 'chess/js/game_review.js'),
            ):
                with self.subTest(asset=asset):
                    stem, extension = asset.rsplit('.', 1)
                    version = hashlib.md5(Path(finders.find(asset)).read_bytes(), usedforsecurity=False).hexdigest()[:12]
                    self.assertContains(response, f'{attribute}="/static/{stem}.{version}.{extension}"')

    @override_settings(CHESS_GAME_REVIEW_ENABLED=False)
    def test_disabled_review_preserves_result(self):
        for mode in ['computer', 'both']:
            with self.subTest(mode=mode):
                response = self.open_page(mode=mode, status='finished', result='0-1')
                self.assertNotContains(response, 'id="game-review"')
                self.assertNotContains(response, 'id="open-game-review"')
                self.assertContains(response, '黑方勝')

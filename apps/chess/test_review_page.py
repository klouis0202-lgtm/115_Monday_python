from django.contrib.auth import get_user_model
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

    def test_finished_game_shows_result_before_review(self):
        response = self.open_page(mode='computer', status='finished', result='0-1', player_color='black')
        self.assertContains(response, '黑方勝')
        self.assertContains(response, 'id="game-review"')
        page = response.content.decode()
        self.assertLess(page.index('黑方勝'), page.index('id="game-review"'))
        self.assertContains(response, '等待載入賽後分析')

    def test_ongoing_and_two_sided_games_do_not_offer_review(self):
        for mode, status in [('computer', 'ongoing'), ('both', 'finished')]:
            with self.subTest(mode=mode, status=status):
                self.assertNotContains(self.open_page(mode=mode, status=status), 'id="game-review"')

    @override_settings(CHESS_GAME_REVIEW_ENABLED=False)
    def test_disabled_review_preserves_result(self):
        response = self.open_page(mode='computer', status='finished', result='0-1')
        self.assertNotContains(response, 'id="game-review"')
        self.assertContains(response, '黑方勝')

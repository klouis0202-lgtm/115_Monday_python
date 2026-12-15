from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.contrib.staticfiles import finders


class SharedNavigationTests(SimpleTestCase):
    def test_workspace_navigation_component_and_static_file(self):
        rendered = render_to_string("core/partials/workspace_header.html")
        self.assertIn("ChessOracle", rendered)
        self.assertIn('/chess/rooms/', rendered)
        self.assertIsNotNone(finders.find("core/css/navigation.css"))
    def test_base_layout_allows_page_blocks(self):
        from django.template import Context, Template
        source = ('{% extends "core/base.html" %}'
                  '{% block title %}Example title{% endblock %}'
                  '{% block extra_head %}<meta name="example">{% endblock %}'
                  '{% block navigation %}<nav>Navigation</nav>{% endblock %}'
                  '{% block content %}<main>Page content</main>{% endblock %}'
                  '{% block extra_body %}<script>example()</script>{% endblock %}')
        rendered = Template(source).render(Context())
        for text in ("Example title", '<meta name="example">', '<nav>Navigation</nav>',
                     '<main>Page content</main>', '<script>example()</script>'):
            self.assertIn(text, rendered)
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class WorkspaceLayoutTests(TestCase):
    def test_room_and_group_pages_share_layout_and_mark_current_section(self):
        self.client.force_login(get_user_model().objects.create_user(username="nav-user"))
        for name, label in (("room-list", "我的房間"), ("group-list", "我的群組")):
            with self.subTest(page=name):
                response = self.client.get(reverse("chess:" + name))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "core/workspace_base.html")
                self.assertContains(response, 'aria-current="page">' + label)
                self.assertContains(response, "ChessOracle")
                self.assertContains(response, "看見棋盤之外的下一步")

class AccountLayoutTests(TestCase):
    def test_account_layout_navigation_and_extension_blocks(self):
        from types import SimpleNamespace
        from django.template import Context, Template
        source = ('{% extends "allauth/layouts/base.html" %}'
                  '{% block head_title %}Account title{% endblock %}'
                  '{% block extra_head %}<meta name="account-test">{% endblock %}'
                  '{% block content %}Account content{% endblock %}'
                  '{% block extra_body %}<script>accountTest()</script>{% endblock %}')
        template = Template(source)
        for authenticated, label in ((True, "我的房間"), (False, "登入")):
            with self.subTest(authenticated=authenticated):
                html = template.render(Context({
                    "user": SimpleNamespace(is_authenticated=authenticated), "csrf_token": "layout-test-token",
                }))
                for value in (label, "返回首頁", "Account title", 'name="account-test"',
                              "Account content", "accountTest()", "core/css/navigation.css"):
                    self.assertIn(value, html)
    def test_page_specific_navigation_uses_shared_brand(self):
        from apps.chess.models import Game, Room
        user = get_user_model().objects.create_user(username="brand-user")
        room = Room.objects.create(name="Brand room", code="brand", owner=user)
        game = Game.objects.create(room=room, player_color="white")
        for url, destination in ((reverse("core:home"), '#features'),
                                 (reverse("account_login"), reverse("core:home"))):
            response = self.client.get(url)
            self.assertTemplateUsed(response, "core/partials/brand.html")
            self.assertContains(response, destination)
        self.client.force_login(user)
        response = self.client.get(reverse("chess:game-detail", args=[game.pk]))
        self.assertTemplateUsed(response, "core/partials/brand.html")
        self.assertContains(response, reverse("chess:room-detail", args=[room.pk]))


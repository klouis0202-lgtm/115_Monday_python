from html.parser import HTMLParser

from django.test import SimpleTestCase
from django.urls import reverse


class LinkCollector(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.destinations = []
        self.heading_ids = set()
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.destinations.append(href)
        elif tag == "h2" and "id" in dict(attrs):
            self.heading_ids.add(dict(attrs)["id"])


class PublicChessRulesTests(SimpleTestCase):
    # spectra-scenario: public-chess-rules / A signed-out visitor opens the rules
    def test_anonymous_visitor_can_open_rules_from_home_or_directly_and_return(self):
        home_url = reverse("core:home")
        rules_url = "/chess-rules/"
        home = self.client.get(home_url)
        self.assertEqual(home.status_code, 200)
        self.assertIn(rules_url, LinkCollector(home.content.decode()).destinations)

        rules = self.client.get(rules_url)
        self.assertEqual(rules.status_code, 200)
        self.assertTemplateUsed(rules, "core/chess_rules.html")
        self.assertIn(home_url, LinkCollector(rules.content.decode()).destinations)

    # spectra-scenario: public-chess-rules / A visitor learns special moves and draw conditions
    # spectra-scenario: public-chess-rules / A visitor checks a formal competition procedure
    def test_section_index_links_to_headings_and_competition_links_to_fide(self):
        response = self.client.get(reverse("core:chess-rules"))
        links = LinkCollector(response.content.decode())
        fragments = [target[1:] for target in links.destinations if target.startswith("#")]
        self.assertIn("special-moves", fragments)
        self.assertIn("game-end", fragments)
        self.assertIn("competition", fragments)
        self.assertCountEqual(fragments, links.heading_ids)
        self.assertIn("https://handbook.fide.com/chapter/E012023", links.destinations)

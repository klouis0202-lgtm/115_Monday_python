from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Room, RoomGroup


@override_settings(CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'TIMEOUT': 60}})
class RoomListCacheTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = get_user_model().objects.create_user(username='cache-owner')
        self.other = get_user_model().objects.create_user(username='cache-other')
        self.group = RoomGroup.objects.create(owner=self.owner, name='Group')
        Room.objects.create(owner=self.owner, group=self.group, name='chess', code='chess')
        self.url = reverse('chess:room-list-data')
        self.client.force_login(self.owner)

    # spectra-scenario: ajax-list-data / Repeated query
    # spectra-scenario: ajax-list-data / Separate users and queries
    def test_repeated_request_reuses_result_and_separates_queries(self):
        first = self.client.get(self.url, {'q': 'chess'}).json()
        Room.objects.create(owner=self.owner, name='chess new', code='new')
        self.assertEqual(self.client.get(self.url, {'q': 'chess'}).json(), first)
        self.assertEqual(self.client.get(self.url).json()['total'], 2)
        self.assertEqual(self.client.get(self.url, {'q': 'chess', 'page': 2}).json()['total'], 2)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url, {'q': 'chess'}).json()['total'], 0)

    def test_cached_group_still_checks_authorization_and_invalid_page(self):
        url = reverse('chess:group-room-list-data', args=[self.group.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(url, {'page': 'bad'}).status_code, 400)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_cache_expires_with_configured_timeout(self):
        with patch('django.core.cache.backends.locmem.time.time') as now:
            now.return_value = 1000
            self.assertEqual(self.client.get(self.url).json()['total'], 1)
            Room.objects.create(owner=self.owner, name='new', code='new')
            now.return_value = 1061
            self.assertEqual(self.client.get(self.url).json()['total'], 2)

    def test_committed_creation_invalidates_search_and_group(self):
        group_url = reverse('chess:group-room-list-data', args=[self.group.pk])
        self.assertEqual(self.client.get(self.url, {'q': 'chess'}).json()['total'], 1)
        self.assertEqual(self.client.get(group_url).json()['total'], 1)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('chess:room-create'),
                {'name': 'chess study', 'code': 'study', 'group': self.group.pk})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(self.url, {'q': 'chess'}).json()['total'], 2)
        self.assertEqual(self.client.get(group_url).json()['total'], 2)

    def test_committed_deletions_invalidate_lists(self):
        self.assertEqual(self.client.get(self.url).json()['items'][0]['group_name'], 'Group')
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(reverse('chess:group-delete', args=[self.group.pk])).status_code, 200)
        self.assertIsNone(self.client.get(self.url).json()['items'][0]['group_name'])
        room = Room.objects.get(code='chess')
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(reverse('chess:room-delete', args=[room.pk])).status_code, 200)
        self.assertEqual(self.client.get(self.url).json()['total'], 0)

    def test_rollback_does_not_invalidate(self):
        from django.db import transaction
        self.client.get(self.url)
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            with transaction.atomic():
                self.client.post(reverse('chess:room-create'), {'name': 'chess study', 'code': 'study'})
                transaction.set_rollback(True)
        self.assertEqual(callbacks, [])
        self.assertEqual(self.client.get(self.url).json()['total'], 1)

    def test_old_read_finishing_after_invalidation_cannot_replace_new_result(self):
        from .room_cache import invalidate_room_lists
        actual_set = cache.set
        def interleaved_set(key, value, *args, **kwargs):
            if key.startswith('room-list:data:'):
                Room.objects.create(owner=self.owner, name='new', code='new')
                invalidate_room_lists(self.owner.pk)
            return actual_set(key, value, *args, **kwargs)
        with patch.object(cache, 'set', side_effect=interleaved_set):
            self.assertEqual(self.client.get(self.url).json()['total'], 1)
        self.assertEqual(self.client.get(self.url).json()['total'], 2)

    def test_invalidation_does_not_affect_other_user(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).json()['total'], 0)
        Room.objects.create(owner=self.other, name='other', code='other')
        self.client.force_login(self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('chess:room-create'), {'name': 'new', 'code': 'new'})
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).json()['total'], 0)

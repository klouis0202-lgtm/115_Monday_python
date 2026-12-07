from unittest.mock import patch

from django.db import OperationalError
from django.test import SimpleTestCase
from redis.exceptions import ConnectionError


class ClassroomHealthTests(SimpleTestCase):
    @patch('config.health.cache')
    @patch('config.health.connection')
    def test_ready_when_database_and_cache_work(self, database, cache):
        cursor = database.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = (1,)
        cache.get.return_value = 'ok'

        response = self.client.get('/healthz/')

        self.assertEqual(response.status_code, 200)
        cursor.execute.assert_called_once_with('SELECT 1')
        cache.set.assert_called_once()

    @patch('config.health.connection')
    def test_database_failure_is_not_ready(self, database):
        database.cursor.side_effect = OperationalError('details stay internal')

        response = self.client.get('/healthz/')

        self.assertEqual(response.status_code, 503)
        self.assertNotContains(response, 'details stay internal', status_code=503)

    @patch('config.health.cache')
    @patch('config.health.connection')
    def test_redis_failure_is_not_ready(self, database, cache):
        database.cursor.return_value.__enter__.return_value.fetchone.return_value = (1,)
        cache.set.side_effect = ConnectionError('details stay internal')

        response = self.client.get('/healthz/')

        self.assertEqual(response.status_code, 503)
        self.assertNotContains(response, 'details stay internal', status_code=503)

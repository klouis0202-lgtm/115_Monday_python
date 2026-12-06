import hashlib
import json
import uuid

from django.core.cache import cache


def room_list_version(user_id):
    key = f'room-list:version:{user_id}'
    while True:
        version = cache.get(key)
        if version is not None:
            return version
        cache.add(key, uuid.uuid4().hex, timeout=None)


def room_list_key(user_id, version, group_id, query, page):
    parts = json.dumps([user_id, version, group_id, query, page], ensure_ascii=True)
    return 'room-list:data:v2:' + hashlib.sha256(parts.encode()).hexdigest()


def invalidate_room_lists(user_id):
    cache.set(f'room-list:version:{user_id}', uuid.uuid4().hex, timeout=None)



import json
import redis

from backend.config import settings

EVENT_CHANNEL = "virelq:batch_events"


def get_redis_client():
    return redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


def publish_batch_event(event_type, batch_id, data=None):
    event = {
        "event": event_type,
        "batch_id": batch_id,
        "data": data or {},
    }

    client = get_redis_client()

    try:
        client.publish(EVENT_CHANNEL, json.dumps(event))
        print(f"[REDIS EVENT] {event_type} | {batch_id}")

    except redis.RedisError as error:
        print(f"[REDIS EVENT ERROR] {error}")

    finally:
        client.close()

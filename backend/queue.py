
import json

import pika

from backend.config import settings


MAIN_QUEUE = "virelq.batches.raw"
RETRY_QUEUE = "virelq.batches.retry"
DLQ_QUEUE = "virelq.batches.dlq"

DLX_EXCHANGE = "virelq.batches.dlx"


def get_connection():
    parameters = pika.URLParameters(settings.rabbitmq_url)
    parameters.heartbeat = 300
    parameters.blocked_connection_timeout = 300

    return pika.BlockingConnection(parameters)


def declare_queues():
    connection = get_connection()

    try:
        channel = connection.channel()

        channel.exchange_declare(
            exchange=DLX_EXCHANGE,
            exchange_type="direct",
            durable=True,
        )

        channel.queue_declare(
            queue=DLQ_QUEUE,
            durable=True,
        )

        channel.queue_bind(
            exchange=DLX_EXCHANGE,
            queue=DLQ_QUEUE,
            routing_key=MAIN_QUEUE,
        )

        channel.queue_declare(
            queue=MAIN_QUEUE,
            durable=True,
            arguments={
                "x-dead-letter-exchange": DLX_EXCHANGE,
                "x-dead-letter-routing-key": MAIN_QUEUE,
            },
        )

        channel.queue_declare(
            queue=RETRY_QUEUE,
            durable=True,
            arguments={
                "x-message-ttl": 5000,
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": MAIN_QUEUE,
            },
        )

        print("VIRELQ batch queues declared successfully.")

    finally:
        connection.close()


def publish_batch(batch):
    connection = get_connection()

    try:
        channel = connection.channel()
        channel.confirm_delivery()

        channel.basic_publish(
            exchange="",
            routing_key=MAIN_QUEUE,
            body=json.dumps(batch).encode("utf-8"),
            properties=pika.BasicProperties(
                delivery_mode=2,
                content_type="application/json",
                message_id=batch["batch_id"],
            ),
            mandatory=True,
        )

        return True

    finally:
        connection.close()


if __name__ == "__main__":
    declare_queues()

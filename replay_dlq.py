
import json
import pika

from backend.queue import (
    get_connection,
    MAIN_QUEUE,
    DLQ_QUEUE,
)
from backend.database import SessionLocal
from backend.models import ProcessedBatch

def replay_dlq():
    connection = get_connection()

    try:
        channel = connection.channel()
        channel.confirm_delivery()

        replayed = 0

        while True:
            method, properties, body = channel.basic_get(
                queue=DLQ_QUEUE,
                auto_ack=False,
            )

            if method is None:
                break

            metadata = json.loads(body.decode("utf-8"))
            batch_id = metadata["batch_id"]

            # Publish again with a fresh retry count.
            new_properties = pika.BasicProperties(
                delivery_mode=2,
                content_type="application/json",
                message_id=batch_id,
                headers={"x-retry-count": 0},
            )

            channel.basic_publish(
                exchange="",
                routing_key=MAIN_QUEUE,
                body=body,
                properties=new_properties,
                mandatory=True,
            )

            with SessionLocal() as db:
                batch = db.get(ProcessedBatch, batch_id)
                if batch is not None:
                    batch.status = "pending"
                    db.commit()

            channel.basic_ack(method.delivery_tag)

            replayed += 1
            print(f"[REPLAYED] {batch_id}")

        print(f"\nTotal batches replayed: {replayed}")

    finally:
        connection.close()


if __name__ == "__main__":
    replay_dlq()

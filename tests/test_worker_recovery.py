
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from backend.worker import on_message


def create_message(retry_count):
    metadata = {
        "batch_id": "recovery-test-batch",
        "source": "csv",
        "data_type": "energy",
        "site_id": "FACTORY_01",
    }

    properties = SimpleNamespace(
        headers={"x-retry-count": retry_count},
        message_id="recovery-test-batch",
    )

    method = SimpleNamespace(delivery_tag=101)

    return metadata, properties, method


def test_worker_retries_failed_batch():
    metadata, properties, method = create_message(0)

    channel = MagicMock()

    with (
        patch("backend.worker.process_batch", side_effect=Exception("Test failure")),
        patch("backend.worker.update_batch_status") as mock_status,
        patch("backend.worker.publish_retry") as mock_retry,
        patch("backend.worker.publish_batch_event"),
    ):
        on_message(
            channel,
            method,
            properties,
            __import__("json").dumps(metadata).encode(),
        )

    assert mock_status.call_args_list[0].args == ("recovery-test-batch", "processing")
    assert mock_status.call_args_list[1].args == ("recovery-test-batch", "pending")
    mock_retry.assert_called_once()
    channel.basic_ack.assert_called_once_with(delivery_tag=101)
    channel.basic_nack.assert_not_called()


def test_worker_moves_batch_to_dlq_after_max_retries():
    metadata, properties, method = create_message(2)

    channel = MagicMock()

    with (
        patch("backend.worker.process_batch", side_effect=Exception("Test failure")),
        patch("backend.worker.update_batch_status") as mock_status,
        patch("backend.worker.publish_to_dlq") as mock_dlq,
        patch("backend.worker.publish_batch_event"),
        patch("backend.worker.batches_failed_total") as mock_failed,
    ):
        on_message(
            channel,
            method,
            properties,
            __import__("json").dumps(metadata).encode(),
        )

    assert mock_status.call_args_list[0].args == ("recovery-test-batch", "processing")
    assert mock_status.call_args_list[1].args == ("recovery-test-batch", "failed")
    mock_dlq.assert_called_once()
    channel.basic_ack.assert_called_once_with(delivery_tag=101)
    channel.basic_nack.assert_not_called()
    mock_failed.inc.assert_called_once()


def test_worker_requeues_when_retry_publish_fails():
    metadata, properties, method = create_message(0)

    channel = MagicMock()

    with (
        patch("backend.worker.process_batch", side_effect=Exception("Test failure")),
        patch("backend.worker.update_batch_status"),
        patch(
            "backend.worker.publish_retry",
            side_effect=Exception("RabbitMQ unavailable"),
        ),
        patch("backend.worker.publish_batch_event"),
    ):
        on_message(
            channel,
            method,
            properties,
            __import__("json").dumps(metadata).encode(),
        )

    channel.basic_ack.assert_not_called()
    channel.basic_nack.assert_called_once_with(
        delivery_tag=101,
        requeue=True,
    )

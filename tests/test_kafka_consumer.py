import json
from unittest.mock import MagicMock, patch
from zlib import compress

from kafka.structs import OffsetAndMetadata, TopicPartition

from gsy_framework.kafka_communication import kafka_consumer


@patch("gsy_framework.kafka_communication.kafka_consumer.KafkaConsumer")
def test_execute_cycle_processes_message_and_commits_next_offset(consumer_class):
    message = MagicMock(topic="d3a-results", partition=0, offset=41,
                        value=compress(json.dumps({"job_id": "job"}).encode("utf-8")))
    consumer = consumer_class.return_value
    consumer.__iter__.return_value = iter([message])
    consumer.assignment.return_value = {TopicPartition("d3a-results", 0)}
    callback = MagicMock()

    kafka_consumer.KafkaConnection(callback).execute_cycle()

    callback.assert_called_once_with({"job_id": "job"})
    committed = consumer.commit.call_args[0][0]
    offset = committed[TopicPartition("d3a-results", 0)]
    assert isinstance(offset, OffsetAndMetadata)
    assert offset.offset == 42

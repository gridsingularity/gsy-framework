from gsy_framework.kafka_communication import kafka_producer


def test_kafka_producer_module_imports():
    # kafka-python 2.0.2 fails to import on Python 3.12+
    assert kafka_producer.KafkaProducer is not None

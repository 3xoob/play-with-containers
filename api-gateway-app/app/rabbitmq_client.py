import json
import os

import pika
from dotenv import load_dotenv

load_dotenv()


def publish_billing_message(payload):
    rabbit_user = os.getenv("RABBITMQ_USER")
    rabbit_password = os.getenv("RABBITMQ_PASSWORD")
    rabbit_host = os.getenv("RABBITMQ_HOST")
    rabbit_port = os.getenv("RABBITMQ_PORT")

    if not all([rabbit_user, rabbit_password, rabbit_host, rabbit_port]):
        raise RuntimeError("Missing required RabbitMQ environment variables")

    credentials = pika.PlainCredentials(
        rabbit_user,
        rabbit_password,
    )
    params = pika.ConnectionParameters(
        host=rabbit_host,
        port=int(rabbit_port),
        credentials=credentials,
    )

    queue_name = os.getenv("RABBITMQ_QUEUE", "billing_queue")

    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)

    channel.basic_publish(
        exchange="",
        routing_key=queue_name,
        body=json.dumps(payload),
        properties=pika.BasicProperties(delivery_mode=2),
    )

    connection.close()

import json
import os
import time

import pika
from dotenv import load_dotenv

from app.db import init_db, insert_order

load_dotenv()


def _rabbitmq_params():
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

    return pika.ConnectionParameters(
        host=rabbit_host,
        port=int(rabbit_port),
        credentials=credentials,
    )


def _handle_message(ch, method, _properties, body):
    try:
        payload = json.loads(body.decode("utf-8"))
        insert_order(
            payload["user_id"],
            payload["number_of_items"],
            payload["total_amount"],
        )
        ch.basic_ack(delivery_tag=method.delivery_tag)
        print(f"Processed billing message: {payload}")
    except Exception as exc:
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        print(f"Failed to process message: {exc}")


def run_consumer():
    init_db()
    queue_name = os.getenv("RABBITMQ_QUEUE", "billing_queue")

    while True:
        try:
            connection = pika.BlockingConnection(_rabbitmq_params())
            channel = connection.channel()
            channel.queue_declare(queue=queue_name, durable=True)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=queue_name, on_message_callback=_handle_message)

            print("Billing consumer started. Waiting for messages...")
            channel.start_consuming()
        except Exception as exc:
            print(f"RabbitMQ connection error: {exc}. Retrying in 5s...")
            time.sleep(5)

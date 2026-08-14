import json
from typing import Awaitable, Callable

import aio_pika

EXCHANGE_NAME = "ridenow.events"


async def get_connection(rabbitmq_url: str) -> aio_pika.RobustConnection:
    """Open a connection that auto-reconnects if RabbitMQ restarts."""
    return await aio_pika.connect_robust(rabbitmq_url)


async def publish_event(channel: aio_pika.Channel, routing_key: str, payload: dict) -> None:
    """Publish an event onto the shared topic exchange.

    routing_key is the event name, e.g. "ride.requested". Any service with
    a queue bound to that key (or a wildcard pattern) will receive it.
    """
    exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)
    message = aio_pika.Message(
        body=json.dumps(payload).encode(),
        content_type="application/json",
        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
    )
    await exchange.publish(message, routing_key=routing_key)


async def consume_events(
    channel: aio_pika.Channel,
    queue_name: str,
    routing_keys: list[str],
    handler: Callable[[str, dict], Awaitable[None]],
) -> None:
    """Bind `queue_name` to each routing key and call `handler(routing_key, payload)` per message.

    Runs forever (until cancelled) — call this as a background task at
    service startup, not something you await-and-return-from.
    """
    exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)
    queue = await channel.declare_queue(queue_name, durable=True)
    for key in routing_keys:
        await queue.bind(exchange, routing_key=key)

    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            async with message.process():
                payload = json.loads(message.body.decode())
                await handler(message.routing_key, payload)

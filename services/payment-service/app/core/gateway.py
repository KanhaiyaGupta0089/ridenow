import random

MOCK_FAILURE_RATE = 0.1


def process_mock_payment(amount: float) -> bool:
    """Simulates calling a real payment gateway (e.g. Stripe/Razorpay).

    Returns True on success. ~10% simulated failure rate so payment.failed
    is an actually-reachable path, not dead code that only exists on paper.
    """
    return random.random() > MOCK_FAILURE_RATE

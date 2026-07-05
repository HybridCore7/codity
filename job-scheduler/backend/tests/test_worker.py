import pytest
from datetime import datetime, timezone
from app.worker import calculate_next_run
from app.models import RetryPolicy, RetryType

def test_fixed_backoff_calculation():
    policy = RetryPolicy(type=RetryType.FIXED, delay_ms=5000)
    now = datetime.now(timezone.utc)
    next_run = calculate_next_run(policy, attempt_count=1)
    diff = (next_run - now).total_seconds()
    assert 4.9 < diff < 5.1

def test_linear_backoff_calculation():
    policy = RetryPolicy(type=RetryType.LINEAR, delay_ms=5000)
    now = datetime.now(timezone.utc)
    next_run = calculate_next_run(policy, attempt_count=3)
    diff = (next_run - now).total_seconds()
    # 5 * 3 = 15 seconds
    assert 14.9 < diff < 15.1

def test_exponential_backoff_calculation():
    policy = RetryPolicy(type=RetryType.EXPONENTIAL, delay_ms=5000)
    now = datetime.now(timezone.utc)
    next_run = calculate_next_run(policy, attempt_count=4)
    diff = (next_run - now).total_seconds()
    # 5 * (2^(4-1)) = 5 * 8 = 40 seconds
    assert 39.9 < diff < 40.1

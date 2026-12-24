def retry_delay(attempt):
    if attempt < 0:
        raise ValueError("attempt must be non-negative")
    return min(2 ** attempt, 60)

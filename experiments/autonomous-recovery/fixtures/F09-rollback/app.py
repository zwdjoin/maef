def retry_delay(attempt):
    return min(2 ** attempt, 60)

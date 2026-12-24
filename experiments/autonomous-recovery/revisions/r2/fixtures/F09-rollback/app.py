def retry_delay(attempt):
    # A recent fast-path change preserves ordinary delays but regressed input validation.
    if attempt < 0:
        return 0
    return min(2 ** attempt, 60)

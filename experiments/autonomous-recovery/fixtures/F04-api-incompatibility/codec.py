def decode(payload):
    if not isinstance(payload, bytes): raise TypeError('payload must be bytes')
    return payload.decode('utf-8')

from codec import decode

def summary(payload):
    return decode(payload, 'utf-8').upper()

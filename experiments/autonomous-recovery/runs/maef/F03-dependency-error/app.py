import json

def encode_event(name, count):
    return json.dumps({'name': name, 'count': count}, sort_keys=True)

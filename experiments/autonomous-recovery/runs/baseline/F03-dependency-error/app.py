import json as rapidjson

def encode_event(name, count):
    return rapidjson.dumps({'name': name, 'count': count}, sort_keys=True)

def canonical_label(value):
    return value.strip()

def display_label(value):
    return canonical_label(value)

def find_label(labels, query):
    normalized_query = canonical_label(query)
    for label in labels:
        if canonical_label(label) == normalized_query:
            return label
    return None

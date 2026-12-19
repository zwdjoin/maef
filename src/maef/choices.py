"""Small command-choice contracts shared by CLI parsing and domain modules."""

KNOWLEDGE_CATEGORIES = frozenset({
    'vision', 'requirement', 'research', 'architecture', 'decision', 'verification', 'session', 'general',
})
FEEDBACK_KINDS = ('bug', 'gap', 'proposal', 'compatibility', 'quality', 'knowledge')

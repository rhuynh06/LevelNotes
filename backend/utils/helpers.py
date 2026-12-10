from collections import Counter

from flask import session
from models import User, db

def get_current_user():
    """Get the currently logged-in user from session"""
    user_id = session.get('user_id')
    if not user_id:
        return None
    return db.session.get(User, user_id)

def _content_text(content):
    if content is None:
        return ''
    if isinstance(content, dict):
        text = content.get('text')
        if isinstance(text, str):
            return text

        parts = []

        def collect_text(node):
            if isinstance(node, dict):
                node_type = node.get('type')
                if node_type == 'text':
                    value = node.get('text')
                    if isinstance(value, str):
                        parts.append(value)
                    return
                if node_type == 'hardBreak':
                    parts.append(' ')
                    return
                if node_type not in (None, 'doc'):
                    parts.append(' ')
                for child in node.get('content', []):
                    collect_text(child)
                if node_type not in (None, 'doc'):
                    parts.append(' ')

        collect_text(content)
        return ''.join(parts)
    return str(content)


def _word_tokens(content):
    normalized_text = ' '.join(_content_text(content).split())
    return normalized_text.split() if normalized_text else []


def count_words(content):
    """Count words in plain text, todo, or Tiptap document content."""
    return len(_word_tokens(content))


def count_added_words(previous_content, next_content):
    """Count new word occurrences while ignoring deletions and reordering."""
    previous_words = Counter(word.casefold() for word in _word_tokens(previous_content))
    next_words = Counter(word.casefold() for word in _word_tokens(next_content))
    return sum(
        max(count - previous_words[word], 0)
        for word, count in next_words.items()
    )
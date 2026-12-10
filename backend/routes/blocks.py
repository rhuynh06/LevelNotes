from flask import Blueprint, request, jsonify
from models import db, Block, Page
from sqlalchemy.exc import SQLAlchemyError
from utils.helpers import get_current_user, count_words, count_added_words

blocks_bp = Blueprint('blocks', __name__)

_TIPTAP_NODES = {
    'doc', 'paragraph', 'text', 'hardBreak', 'heading', 'bulletList',
    'orderedList', 'listItem', 'blockquote', 'codeBlock', 'horizontalRule',
}
_TIPTAP_MARKS = {'bold', 'italic', 'strike', 'code', 'underline'}

def _valid_tiptap_document(document):
    def valid_node(node, is_root=False):
        if not isinstance(node, dict):
            return False
        node_type = node.get('type')
        if node_type not in _TIPTAP_NODES or (is_root and node_type != 'doc'):
            return False
        if node_type == 'text' and not isinstance(node.get('text'), str):
            return False
        attrs = node.get('attrs')
        if attrs is not None and not isinstance(attrs, dict):
            return False
        marks = node.get('marks', [])
        if not isinstance(marks, list) or any(
            not isinstance(mark, dict)
            or mark.get('type') not in _TIPTAP_MARKS
            or (mark.get('attrs') is not None and not isinstance(mark.get('attrs'), dict))
            for mark in marks
        ):
            return False
        content = node.get('content', [])
        return isinstance(content, list) and all(valid_node(child) for child in content)

    return (
        isinstance(document, dict)
        and isinstance(document.get('content', []), list)
        and valid_node(document, is_root=True)
    )


def _validated_content(block_type, content):
    if block_type == 'todo':
        if not isinstance(content, dict):
            return None
        checked = content.get('checked', False)
        text = content.get('text', '')
        if not isinstance(checked, bool) or not isinstance(text, str):
            return None
        return {'checked': checked, 'text': text}

    if isinstance(content, str):
        return content
    if _valid_tiptap_document(content):
        return content
    return None

@blocks_bp.route('/blocks', methods=['POST'])
def create_block():
    """Create a new block"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400

    page_id = data.get('page_id')
    block_type = data.get('type', 'text')
    if type(page_id) is not int or block_type not in ('text', 'todo'):
        return jsonify({'error': 'Invalid page_id or block type'}), 400

    content = _validated_content(block_type, data.get('content'))
    if content is None:
        return jsonify({'error': 'Invalid block content'}), 400

    order_index = data.get('order_index')
    if order_index is not None and (type(order_index) is not int or order_index < 0):
        return jsonify({'error': 'order_index must be a non-negative integer'}), 400

    page = db.session.get(Page, page_id)
    if not page or page.user_id != user.id:
        return jsonify({'error': 'Page not found or unauthorized'}), 404

    if order_index is None:
        order_index = len(page.blocks)

    block = Block(
        page_id=page_id,
        type=block_type,
        content=content,
        order_index=order_index
    )
    db.session.add(block)

    words = count_words(content)
    user.word_count = (user.word_count or 0) + words

    db.session.commit()

    return jsonify(block.to_dict()), 201

@blocks_bp.route('/blocks/<int:block_id>', methods=['PUT'])
def update_block(block_id):
    """Update a block's content"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401

    block = db.session.get(Block, block_id)
    if not block or block.page.user_id != user.id:
        return jsonify({'error': 'Block not found'}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or 'content' not in data:
        return jsonify({'error': 'A JSON object with content is required'}), 400

    content = _validated_content(block.type, data['content'])
    if content is None:
        return jsonify({'error': 'Invalid block content'}), 400

    added_words = count_added_words(block.content, content)
    block.content = content
    user.word_count = (user.word_count or 0) + added_words
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    return jsonify(block.to_dict())

@blocks_bp.route('/blocks/<int:block_id>', methods=['DELETE'])
def delete_block(block_id):
    """Delete a block"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401

    block = db.session.get(Block, block_id)
    if not block or block.page.user_id != user.id:
        return jsonify({'error': 'Block not found'}), 404

    db.session.delete(block)
    db.session.commit()
    
    return '', 204
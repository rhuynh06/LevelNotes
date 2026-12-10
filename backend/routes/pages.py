from flask import Blueprint, request, jsonify
from models import db, Page
from sqlalchemy.exc import SQLAlchemyError
from utils.helpers import get_current_user

pages_bp = Blueprint('pages', __name__)

def _valid_title(title):
    return isinstance(title, str) and bool(title.strip()) and len(title) <= 100

@pages_bp.route('/pages', methods=['GET'])
def get_pages():
    """Get all pages for current user"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401
    
    pages = Page.query.filter_by(user_id=user.id).order_by(
        Page.order_index,
        Page.id,
    ).all()
    return jsonify([p.to_dict() for p in pages])

@pages_bp.route('/pages', methods=['POST'])
def create_page():
    """Create a new page"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not _valid_title(data.get('title')):
        return jsonify({'error': 'A non-empty page title of at most 100 characters is required'}), 400
    last_order = db.session.query(db.func.max(Page.order_index)).filter_by(
        user_id=user.id
    ).scalar()
    page = Page(
        title=data['title'].strip(),
        user_id=user.id,
        order_index=(last_order if last_order is not None else -1) + 1,
    )
    db.session.add(page)
    db.session.commit()
    
    return jsonify(page.to_dict()), 201

@pages_bp.route('/pages/reorder', methods=['PUT'])
def reorder_pages():
    """Persist the current user's page order"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.get_json(silent=True)
    page_ids = data.get('page_ids') if isinstance(data, dict) else None
    if (
        not isinstance(page_ids, list)
        or any(type(page_id) is not int for page_id in page_ids)
        or len(page_ids) != len(set(page_ids))
    ):
        return jsonify({'error': 'page_ids must be a list of unique page IDs'}), 400

    pages = Page.query.filter_by(user_id=user.id).all()
    pages_by_id = {page.id: page for page in pages}
    if set(page_ids) != set(pages_by_id):
        return jsonify({'error': 'page_ids must include all of your pages'}), 400

    for order_index, page_id in enumerate(page_ids):
        pages_by_id[page_id].order_index = order_index
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    ordered_pages = [pages_by_id[page_id] for page_id in page_ids]
    return jsonify([page.to_dict() for page in ordered_pages])

@pages_bp.route('/pages/<int:page_id>', methods=['PUT'])
def update_page(page_id):
    """Rename a page"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401

    page = Page.query.get_or_404(page_id)
    if page.user_id != user.id:
        return jsonify({'error': 'Forbidden'}), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not _valid_title(data.get('title')):
        return jsonify({'error': 'A non-empty page title of at most 100 characters is required'}), 400
    page.title = data['title'].strip()
    db.session.commit()
    
    return jsonify(page.to_dict())

@pages_bp.route('/pages/<int:page_id>', methods=['DELETE'])
def delete_page(page_id):
    """Delete a page"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401

    page = Page.query.get_or_404(page_id)
    if page.user_id != user.id:
        return jsonify({'error': 'Forbidden'}), 403

    db.session.delete(page)
    db.session.commit()
    
    return '', 204

@pages_bp.route('/pages/<int:page_id>/blocks')
def get_blocks(page_id):
    """Get all blocks for a page"""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401

    page = db.session.get(Page, page_id)
    if not page or page.user_id != user.id:
        return jsonify({'error': 'Page not found or unauthorized'}), 404

    blocks = [block.to_dict() for block in page.blocks]
    return jsonify(blocks)
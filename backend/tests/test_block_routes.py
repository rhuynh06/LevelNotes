import unittest
from unittest.mock import patch

from app import create_app
from models import Block, Page, User, db
from sqlalchemy.exc import SQLAlchemyError


class BlockRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'SESSION_COOKIE_SAMESITE': 'Lax',
        })
        with self.app.app_context():
            db.create_all()
        self.client = self.app.test_client()

        with self.app.app_context():
            self.owner = User(username='owner', word_count=10)
            self.owner.set_password('password')
            self.other = User(username='other', word_count=0)
            self.other.set_password('password')
            db.session.add_all([self.owner, self.other])
            db.session.flush()
            self.page = Page(user_id=self.owner.id, title='Owner page')
            db.session.add(self.page)
            db.session.flush()
            self.block = Block(
                page_id=self.page.id,
                type='text',
                content='old words',
                order_index=0,
            )
            db.session.add(self.block)
            db.session.commit()
            self.owner_id = self.owner.id
            self.other_id = self.other.id
            self.page_id = self.page.id
            self.block_id = self.block.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _login_as(self, user_id):
        with self.client.session_transaction() as session:
            session['user_id'] = user_id

    def test_user_cannot_update_or_delete_another_users_block(self):
        self._login_as(self.other_id)

        page_blocks = self.client.get(f'/pages/{self.page_id}/blocks')
        update = self.client.put(
            f'/blocks/{self.block_id}',
            json={'content': 'changed content'},
        )
        delete = self.client.delete(f'/blocks/{self.block_id}')

        self.assertEqual(page_blocks.status_code, 404)
        self.assertEqual(update.status_code, 404)
        self.assertEqual(delete.status_code, 404)
        with self.app.app_context():
            block = db.session.get(Block, self.block_id)
            owner = db.session.get(User, self.owner_id)
            self.assertEqual(block.content, 'old words')
            self.assertEqual(owner.word_count, 10)

    def test_update_commits_content_and_lifetime_word_delta_together(self):
        self._login_as(self.owner_id)

        response = self.client.put(
            f'/blocks/{self.block_id}',
            json={'content': 'three new words'},
        )

        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            block = db.session.get(Block, self.block_id)
            owner = db.session.get(User, self.owner_id)
            self.assertEqual(block.content, 'three new words')
            self.assertEqual(owner.word_count, 12)

    def test_failed_commit_rolls_back_content_and_word_count(self):
        self._login_as(self.owner_id)

        with patch.object(db.session, 'commit', side_effect=SQLAlchemyError('commit failed')):
            with self.assertRaises(SQLAlchemyError):
                self.client.put(
                    f'/blocks/{self.block_id}',
                    json={'content': 'three new words'},
                )

        with self.app.app_context():
            block = db.session.get(Block, self.block_id)
            owner = db.session.get(User, self.owner_id)
            self.assertEqual(block.content, 'old words')
            self.assertEqual(owner.word_count, 10)

    def test_same_count_replacements_add_words_to_lifetime_total(self):
        self._login_as(self.owner_id)

        response = self.client.put(
            f'/blocks/{self.block_id}',
            json={'content': 'new text'},
        )

        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            owner = db.session.get(User, self.owner_id)
            self.assertEqual(owner.word_count, 12)

    def test_shortening_or_deleting_content_never_reduces_lifetime_total(self):
        self._login_as(self.owner_id)

        shortened = self.client.put(
            f'/blocks/{self.block_id}',
            json={'content': 'old'},
        )
        deleted = self.client.delete(f'/blocks/{self.block_id}')

        self.assertEqual(shortened.status_code, 200)
        self.assertEqual(deleted.status_code, 204)
        with self.app.app_context():
            owner = db.session.get(User, self.owner_id)
            self.assertEqual(owner.word_count, 10)

    def test_invalid_payload_does_not_change_content_or_word_count(self):
        self._login_as(self.owner_id)

        response = self.client.put(
            f'/blocks/{self.block_id}',
            json={'content': {'not': 'a text block'}},
        )

        self.assertEqual(response.status_code, 400)
        with self.app.app_context():
            block = db.session.get(Block, self.block_id)
            owner = db.session.get(User, self.owner_id)
            self.assertEqual(block.content, 'old words')
            self.assertEqual(owner.word_count, 10)

    def test_tiptap_rejects_nodes_outside_the_editor_schema(self):
        self._login_as(self.owner_id)

        response = self.client.put(
            f'/blocks/{self.block_id}',
            json={
                'content': {
                    'type': 'doc',
                    'content': [{'type': 'unsupportedNode'}],
                },
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_tiptap_document_counts_text_without_counting_markup(self):
        self._login_as(self.owner_id)
        document = {
            'type': 'doc',
            'content': [
                {
                    'type': 'paragraph',
                    'content': [
                        {'type': 'text', 'text': 'three '},
                        {
                            'type': 'text',
                            'text': 'new',
                            'marks': [{'type': 'bold'}],
                        },
                        {'type': 'text', 'text': ' words'},
                    ],
                },
            ],
        }

        response = self.client.put(
            f'/blocks/{self.block_id}',
            json={'content': document},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['content'], document)
        with self.app.app_context():
            owner = db.session.get(User, self.owner_id)
            self.assertEqual(owner.word_count, 12)


if __name__ == '__main__':
    unittest.main()

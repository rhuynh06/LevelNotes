import unittest

from app import create_app
from models import Page, User, db


class PageOrderTests(unittest.TestCase):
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
            owner = User(username='owner')
            owner.set_password('password')
            other = User(username='other')
            other.set_password('password')
            db.session.add_all([owner, other])
            db.session.flush()
            first = Page(
                user_id=owner.id,
                title='First',
                order_index=0,
            )
            second = Page(
                user_id=owner.id,
                title='Second',
                order_index=1,
            )
            other_page = Page(
                user_id=other.id,
                title='Other user page',
                order_index=0,
            )
            db.session.add_all([first, second, other_page])
            db.session.commit()
            self.owner_id = owner.id
            self.first_id = first.id
            self.second_id = second.id
            self.other_page_id = other_page.id

        with self.client.session_transaction() as session:
            session['user_id'] = self.owner_id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_reorder_persists_for_the_current_user(self):
        response = self.client.put(
            '/pages/reorder',
            json={'page_ids': [self.second_id, self.first_id]},
        )
        pages = self.client.get('/pages').get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual([page['id'] for page in pages], [self.second_id, self.first_id])
        self.assertEqual([page['order_index'] for page in pages], [0, 1])

    def test_reorder_rejects_incomplete_duplicate_or_foreign_page_ids(self):
        requests = [
            {'page_ids': [self.first_id]},
            {'page_ids': [self.first_id, self.first_id]},
            {'page_ids': [self.first_id, self.other_page_id]},
        ]

        responses = [
            self.client.put('/pages/reorder', json=payload)
            for payload in requests
        ]

        self.assertEqual([response.status_code for response in responses], [400, 400, 400])
        pages = self.client.get('/pages').get_json()
        self.assertEqual([page['id'] for page in pages], [self.first_id, self.second_id])

    def test_new_page_is_appended_to_custom_order(self):
        self.client.put(
            '/pages/reorder',
            json={'page_ids': [self.second_id, self.first_id]},
        )

        response = self.client.post('/pages', json={'title': 'Third'})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()['order_index'], 2)
        pages = self.client.get('/pages').get_json()
        self.assertEqual(
            [page['id'] for page in pages],
            [self.second_id, self.first_id, response.get_json()['id']],
        )


if __name__ == '__main__':
    unittest.main()

import unittest

from app import create_app
from models import User, db


class InputValidationTests(unittest.TestCase):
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

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_auth_routes_reject_missing_or_malformed_json_fields(self):
        register = self.client.post('/register', json={'username': '  ', 'password': 'p'})
        login = self.client.post('/login', json={'username': 'user'})

        self.assertEqual(register.status_code, 400)
        self.assertEqual(login.status_code, 400)

    def test_page_routes_reject_empty_and_overlong_titles(self):
        with self.app.app_context():
            user = User(username='writer')
            user.set_password('password')
            db.session.add(user)
            db.session.commit()
            user_id = user.id

        with self.client.session_transaction() as session:
            session['user_id'] = user_id

        empty_title = self.client.post('/pages', json={'title': '  '})
        overlong_title = self.client.post('/pages', json={'title': 'x' * 101})

        self.assertEqual(empty_title.status_code, 400)
        self.assertEqual(overlong_title.status_code, 400)

    def test_authenticated_page_block_and_stats_flow(self):
        register = self.client.post(
            '/register',
            json={'username': 'writer', 'password': 'password'},
        )
        login = self.client.post(
            '/login',
            json={'username': 'writer', 'password': 'password'},
        )
        page = self.client.post('/pages', json={'title': 'First page'})
        block = self.client.post(
            '/blocks',
            json={
                'page_id': page.get_json()['id'],
                'type': 'text',
                'content': '',
                'order_index': 0,
            },
        )
        updated = self.client.put(
            f"/blocks/{block.get_json()['id']}",
            json={'content': 'hello there'},
        )
        stats = self.client.get('/user/stats')
        logout = self.client.post('/logout')
        unauthenticated_stats = self.client.get('/user/stats')

        self.assertEqual(register.status_code, 201)
        self.assertEqual(login.status_code, 200)
        self.assertEqual(page.status_code, 201)
        self.assertEqual(block.status_code, 201)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(stats.get_json()['word_count'], 2)
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(unauthenticated_stats.status_code, 401)


if __name__ == '__main__':
    unittest.main()

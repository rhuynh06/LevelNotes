import unittest

from sqlalchemy import create_engine, text

from utils.migrations import ensure_page_order_column


class PageOrderMigrationTests(unittest.TestCase):
    def test_existing_pages_keep_their_title_order(self):
        engine = create_engine('sqlite://')
        with engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE page (
                    id INTEGER PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    title VARCHAR(100) NOT NULL
                )
            """))
            connection.execute(
                text('INSERT INTO page (id, user_id, title) VALUES (1, 1, :title)'),
                {'title': 'Zulu'},
            )
            connection.execute(
                text('INSERT INTO page (id, user_id, title) VALUES (2, 1, :title)'),
                {'title': 'Alpha'},
            )
            connection.execute(
                text('INSERT INTO page (id, user_id, title) VALUES (3, 2, :title)'),
                {'title': 'Only page'},
            )

        ensure_page_order_column(engine)

        with engine.connect() as connection:
            rows = connection.execute(text(
                'SELECT id, order_index FROM page ORDER BY user_id, order_index'
            )).all()

        self.assertEqual(rows, [(2, 0), (1, 1), (3, 0)])
        engine.dispose()


if __name__ == '__main__':
    unittest.main()

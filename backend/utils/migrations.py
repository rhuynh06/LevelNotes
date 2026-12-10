from sqlalchemy import inspect, text


def ensure_page_order_column(engine):
    inspector = inspect(engine)
    if 'page' not in inspector.get_table_names():
        return
    columns = {column['name'] for column in inspector.get_columns('page')}
    if 'order_index' in columns:
        return

    with engine.begin() as connection:
        connection.execute(text(
            'ALTER TABLE page ADD COLUMN order_index INTEGER NOT NULL DEFAULT 0'
        ))
        connection.execute(text("""
            UPDATE page
            SET order_index = (
                SELECT COUNT(*) - 1
                FROM page AS earlier
                WHERE earlier.user_id = page.user_id
                  AND (
                    earlier.title < page.title
                    OR (earlier.title = page.title AND earlier.id <= page.id)
                  )
            )
        """))

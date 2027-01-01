from sqlalchemy import inspect, text

from database.session import engine


def migrate():
    inspector = inspect(engine)

    columns = {column["name"] for column in inspector.get_columns("collection_logs")}

    with engine.begin() as connection:
        if "items_duplicate" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE collection_logs "
                    "ADD COLUMN items_duplicate INTEGER NOT NULL DEFAULT 0"
                )
            )

        if "items_ignored" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE collection_logs "
                    "ADD COLUMN items_ignored INTEGER NOT NULL DEFAULT 0"
                )
            )

    print("Migração concluída.")


if __name__ == "__main__":
    migrate()

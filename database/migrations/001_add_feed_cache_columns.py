from sqlalchemy import inspect, text

from database.session import engine


def migrate():
    inspector = inspect(engine)

    columns = {column["name"] for column in inspector.get_columns("sources")}

    with engine.begin() as connection:
        if "etag" not in columns:
            connection.execute(text("ALTER TABLE sources ADD COLUMN etag VARCHAR(500)"))

        if "last_modified" not in columns:
            connection.execute(
                text("ALTER TABLE sources ADD COLUMN last_modified VARCHAR(200)")
            )

    print("Migração concluída.")


if __name__ == "__main__":
    migrate()

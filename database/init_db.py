from database.base import Base
from database.session import engine

# Importa os modelos para registrá-los no metadata do SQLAlchemy.
import database.models  # noqa: F401


def initialize_database():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    initialize_database()
    print("Banco de dados inicializado com sucesso.")

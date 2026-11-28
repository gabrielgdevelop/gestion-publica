import pytest
from django.db import connection

SCHEMAS = [
    "seguridad",
    "identidad",
    "institucional",
    "catalogo",
    "expedientes",
    "pagos",
    "verificaciones",
    "historial",
]


@pytest.fixture(scope="session")
def django_db_modify_db_settings(django_db_modify_db_settings_parallel_suffix):
    """Garantiza los 8 esquemas PostgreSQL antes de ejecutar migraciones de pytest."""
    pass


def pytest_configure():
    """Hook temprano: si se corre con --keepdb o test db, crea esquemas al crear BD."""
    from django.db.backends.base.creation import BaseDatabaseCreation

    orig_create = BaseDatabaseCreation._create_test_db

    def _create_with_schemas(self, verbosity, autoclobber, keepdb=False):
        test_db_name = orig_create(self, verbosity, autoclobber, keepdb=keepdb)
        old_name = self.connection.settings_dict["NAME"]
        self.connection.close()
        self.connection.settings_dict["NAME"] = test_db_name
        with self.connection.cursor() as cur:
            for schema in SCHEMAS:
                cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}";')
        self.connection.close()
        self.connection.settings_dict["NAME"] = old_name
        return test_db_name

    BaseDatabaseCreation._create_test_db = _create_with_schemas

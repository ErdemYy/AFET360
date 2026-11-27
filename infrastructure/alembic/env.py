from alembic import context
from sqlalchemy import Connection

from afet360_api.operational.models import SCHEMA as OPERATIONAL_SCHEMA
from afet360_api.operational.models import metadata as operational_metadata
from afet360_api.science.models import SCHEMA
from afet360_api.science.earthquake_models import metadata as science_metadata


def include_name(name, type_, parent_names):
    if type_ == "schema":
        return name in {SCHEMA, OPERATIONAL_SCHEMA}
    return True


connection = context.config.attributes.get("connection")
if not isinstance(connection, Connection):
    raise RuntimeError(
        "Use scripts/science_db.py or the isolated migration test fixture."
    )

context.configure(
    connection=connection,
    version_table="afet360_alembic_version",
    version_table_schema="public",
    target_metadata=[science_metadata, operational_metadata],
    include_schemas=True,
    include_name=include_name,
    compare_type=True,
    transactional_ddl=True,
)
with context.begin_transaction():
    context.run_migrations()

import app.models  # noqa: F401
from app.db.base import Base


def test_user_tables_registered() -> None:
    assert "users" in Base.metadata.tables
    assert "user_devices" in Base.metadata.tables

    users_table = Base.metadata.tables["users"]
    expected_user_columns = {
        "username",
        "gender",
        "age",
        "country",
        "preferred_gender",
        "preferred_age_min",
        "preferred_age_max",
        "preferred_countries",
        "avoided_countries",
    }
    assert expected_user_columns.issubset(users_table.columns.keys())

    user_devices_table = Base.metadata.tables["user_devices"]
    fk_targets = {fk.column.table.name for fk in user_devices_table.foreign_keys}
    assert "users" in fk_targets

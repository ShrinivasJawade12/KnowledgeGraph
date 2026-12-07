import pytest

from studygraph import config, schema


def test_paths_are_under_repo_root():
    assert config.ROOT_DIR == config.PROJECT_ROOT
    assert (config.ROOT_DIR / "src" / "studygraph").is_dir()
    assert config.OUTPUTS_DIR.name == "outputs"


def test_cors_origins_default_is_tuple_of_urls():
    assert isinstance(config.settings.cors_origins, tuple)
    assert all(o.startswith("http") for o in config.settings.cors_origins)


def test_no_neo4j_settings():
    assert not any("neo4j" in f for f in vars(config.settings))


def test_relation_types_unique_and_uppercase():
    assert len(schema.RELATION_TYPES) == len(set(schema.RELATION_TYPES))
    assert all(r.isupper() for r in schema.RELATION_TYPES)


def test_rel_ddl_valid_and_rejects_unknown():
    assert "CREATE REL TABLE IF NOT EXISTS USES" in schema.rel_ddl("USES")
    with pytest.raises(AssertionError):
        schema.rel_ddl("DROP_TABLE")

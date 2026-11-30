"""YAML loading: the libyaml-backed safe loader and the duplicate-key report."""

from internacia_builder.yaml_io import DuplicateKey, load_with_duplicate_keys, safe_load

TEXT = """id: AMGE
links:
- url: https://a.example/
  type: website
provenance:
- field: name
  source: Treaty
  source: Treaty text
links:
- url: https://b.example/
'NO': quoted
"""


def test_duplicate_keys_are_reported_with_their_lines():
    data, duplicates = load_with_duplicate_keys(TEXT)
    assert data == safe_load(TEXT)
    assert data["links"] == [{"url": "https://b.example/"}]
    assert sorted(duplicates, key=lambda d: d.line) == [
        DuplicateKey("source", 8, 7),
        DuplicateKey("links", 9, 2),
    ]


def test_no_duplicates():
    data, duplicates = load_with_duplicate_keys("a: 1\nb:\n  a: 2\n")
    assert data == {"a": 1, "b": {"a": 2}}
    assert duplicates == []


def test_same_key_in_sibling_mappings_is_not_a_duplicate():
    _, duplicates = load_with_duplicate_keys("- id: X\n  type: country\n- id: Y\n  type: country\n")
    assert duplicates == []

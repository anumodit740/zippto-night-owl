"""SQL guard: only a single, read-only SELECT over whitelisted tables may run.

Defence in depth - this is layer 1; layer 2 is the sandboxed DuckDB connection
(external access disabled, configuration locked) in ai_assistant.engine.
"""
from __future__ import annotations

import re

import sqlglot
from sqlglot import exp

from ai_assistant.engine import ALLOWED_TABLES, MAX_ROWS

FORBIDDEN_NODES = tuple(getattr(exp, n) for n in [
    "Insert", "Update", "Delete", "Drop", "Create", "Alter", "Command", "Merge", "Copy",
    "Pragma", "Set", "Use", "Attach", "Detach", "Transaction", "Commit", "Rollback", "LoadData",
    "Grant", "Describe", "Install", "Export",
] if hasattr(exp, n))

FORBIDDEN_FUNCS = {
    "read_csv", "read_csv_auto", "read_parquet", "read_json", "read_json_auto", "read_text", "read_blob",
    "parquet_scan", "csv_scan", "json_scan", "glob", "query", "query_table", "getenv", "current_setting",
    "sniff_csv", "parquet_metadata", "parquet_schema", "duckdb_settings", "duckdb_secrets", "load",
    "install", "read_ndjson", "iceberg_scan", "delta_scan", "sqlite_scan", "postgres_scan", "mysql_scan",
}
FORBIDDEN_TOKENS = re.compile(r"\b(ATTACH|DETACH|COPY|PRAGMA|INSTALL|LOAD|EXPORT|IMPORT|CALL|SET|RESET|"
                              r"CHECKPOINT|VACUUM|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|GRANT)\b", re.I)


class UnsafeSQL(ValueError):
    pass


def _strip_strings(sql: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validate(sql: str) -> str:
    """Return a safe, LIMIT-capped version of `sql` or raise UnsafeSQL."""
    if not sql or not sql.strip():
        raise UnsafeSQL("empty query")
    sql = sql.strip().rstrip(";").strip()
    if ";" in _strip_strings(sql):
        raise UnsafeSQL("multiple statements are not allowed")
    if FORBIDDEN_TOKENS.search(_strip_strings(sql)):
        raise UnsafeSQL("only read-only SELECT queries are allowed")
    if re.search(r"['\"][^'\"]*[/\\][^'\"]*\.(csv|parquet|json|db|duckdb|txt)['\"]", sql, re.I):
        raise UnsafeSQL("file paths are not allowed")
    try:
        trees = sqlglot.parse(sql, read="duckdb")
    except sqlglot.errors.ParseError as e:
        raise UnsafeSQL(f"could not parse SQL: {e}") from e
    if len(trees) != 1 or trees[0] is None:
        raise UnsafeSQL("exactly one statement is required")
    tree = trees[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except, exp.Subquery)) and \
            not (isinstance(tree, exp.With)):
        raise UnsafeSQL(f"only SELECT is allowed (got {type(tree).__name__})")
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise UnsafeSQL(f"forbidden operation: {type(node).__name__}")
        if isinstance(node, (exp.Anonymous, exp.Func)):
            name = (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).lower()
            if name in FORBIDDEN_FUNCS:
                raise UnsafeSQL(f"forbidden function: {name}")
    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    for t in tree.find_all(exp.Table):
        name = t.name.lower()
        if not name:
            raise UnsafeSQL("table functions / file scans are not allowed")
        if t.args.get("db") or t.args.get("catalog"):
            raise UnsafeSQL("schema-qualified tables are not allowed")
        if name not in ALLOWED_TABLES and name not in cte_names:
            raise UnsafeSQL(f"unknown or non-whitelisted table: {name}")
    if isinstance(tree, exp.Select) and tree.args.get("limit") is None:
        tree = tree.limit(MAX_ROWS)
        return tree.sql(dialect="duckdb")
    return sql

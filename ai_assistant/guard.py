"""SQL guard: only a single, read-only SELECT over whitelisted tables may run.

Defence in depth. This guard is layer 1. Layer 2 is the sandboxed DuckDB connection in
ai_assistant.engine: external access is disabled, memory and threads are limited, the configuration
is locked and a timeout applies.

Rules enforced here:
  * exactly one statement, parsed by sqlglot (DuckDB dialect); the top node must be a query
    (SELECT / WITH / UNION / INTERSECT / EXCEPT);
  * no DDL, DML, PRAGMA, SET, ATTACH, COPY, INSTALL/LOAD, EXPORT, CALL ...;
  * no table functions or file scans (read_csv, glob, range, duckdb_*, pragma_* ...), no
    schema-qualified names (information_schema, main.orders ...);
  * tables must be on the whitelist; every column referenced must exist in those tables or be an
    alias the query defines (invented columns are rejected before execution);
  * row-level identifiers (customer_id, order_id) may be used inside the query but may not be
    returned by the outermost SELECT, and SELECT * at the top level is not allowed;
  * a LIMIT of at most MAX_ROWS is always applied, including to set operations.
"""
from __future__ import annotations

import re

import sqlglot
from sqlglot import exp

from ai_assistant.engine import ALLOWED_TABLES, IDENTIFIER_COLUMNS, MAX_ROWS

FORBIDDEN_NODES = tuple(getattr(exp, n) for n in [
    "Insert", "Update", "Delete", "Drop", "Create", "Alter", "Command", "Merge", "Copy",
    "Pragma", "Set", "Use", "Attach", "Detach", "Transaction", "Commit", "Rollback", "LoadData",
    "Grant", "Describe", "Install", "Export", "Summarize", "TruncateTable",
] if hasattr(exp, n))

FORBIDDEN_FUNCS = {
    "read_csv", "read_csv_auto", "read_parquet", "read_json", "read_json_auto", "read_text", "read_blob",
    "parquet_scan", "csv_scan", "json_scan", "glob", "query", "query_table", "getenv", "current_setting",
    "sniff_csv", "parquet_metadata", "parquet_schema", "load", "install", "read_ndjson", "iceberg_scan",
    "delta_scan", "sqlite_scan", "postgres_scan", "mysql_scan", "range", "generate_series", "unnest_file",
    "repeat", "which_secret", "current_database", "current_schema", "version", "pg_sleep", "sleep",
}
# sqlglot classes for system/introspection functions (their SQL names vary by dialect)
FORBIDDEN_CLASSES = {"currentversion", "currentdatabase", "currentschema", "currentuser", "currentcatalog",
                     "sessionuser", "generateseries", "explodingGenerateSeries".lower()}
FORBIDDEN_PREFIXES = ("duckdb_", "pragma_", "sqlite_", "pg_", "information_schema", "read_", "icu_")
FORBIDDEN_TOKENS = re.compile(r"\b(ATTACH|DETACH|COPY|PRAGMA|INSTALL|LOAD|EXPORT|IMPORT|CALL|SET|RESET|"
                              r"CHECKPOINT|VACUUM|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|GRANT|"
                              r"REVOKE|SUMMARIZE|DESCRIBE|SHOW|USE|MERGE|UPSERT|REPLACE\s+INTO)\b", re.I)


class UnsafeSQL(ValueError):
    pass


def _strip_strings(sql: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def _func_name(node: exp.Expression) -> str:
    if isinstance(node, exp.Anonymous):
        return str(node.name).lower()
    try:
        return node.sql_name().lower()
    except Exception:
        return type(node).__name__.lower()


def _defined_aliases(tree: exp.Expression) -> set[str]:
    names = set()
    for a in tree.find_all(exp.Alias):
        names.add(a.alias.lower())
    for ta in tree.find_all(exp.TableAlias):
        if ta.name:
            names.add(ta.name.lower())
        for c in ta.columns or []:
            names.add(c.name.lower())
    for c in tree.find_all(exp.CTE):
        names.add(c.alias_or_name.lower())
    return names


def _check_columns(tree: exp.Expression, tables: set[str]) -> None:
    from ai_assistant.engine import table_columns
    cols = table_columns()
    known = set().union(*(cols.get(t, set()) for t in tables)) if tables else set()
    aliases = _defined_aliases(tree)
    for c in tree.find_all(exp.Column):
        name = c.name.lower()
        if not name or isinstance(c.this, exp.Star):
            continue
        if name not in known and name not in aliases:
            raise UnsafeSQL(f"unknown column: {name} (not in the tables used: {', '.join(sorted(tables))})")


def _outer_selects(tree: exp.Expression) -> list[exp.Select]:
    if isinstance(tree, exp.Select):
        return [tree]
    if isinstance(tree, (exp.Union, exp.Intersect, exp.Except)):
        return _outer_selects(tree.left) + _outer_selects(tree.right)
    if isinstance(tree, exp.Subquery):
        return _outer_selects(tree.this)
    return []


def _check_output(tree: exp.Expression) -> None:
    for sel in _outer_selects(tree):
        for proj in sel.expressions:
            inner = proj.this if isinstance(proj, exp.Alias) else proj
            if isinstance(inner, exp.Star) or (isinstance(inner, exp.Column) and isinstance(inner.this, exp.Star)):
                raise UnsafeSQL("SELECT * is not allowed in the final result; name the columns you need")
            if isinstance(inner, exp.Column) and inner.name.lower() in IDENTIFIER_COLUMNS:
                raise UnsafeSQL(f"row-level identifier {inner.name} cannot be returned; ask for an aggregate "
                                "(for example a count or a top-N summary) instead")


def _cap_limit(tree: exp.Expression) -> exp.Expression:
    lim = tree.args.get("limit")
    if lim is None:
        return tree.limit(MAX_ROWS)
    try:
        n = int(lim.expression.name) if isinstance(lim, exp.Limit) else MAX_ROWS + 1
    except (ValueError, AttributeError):
        n = MAX_ROWS + 1
    if n > MAX_ROWS:
        tree.set("limit", None)
        return tree.limit(MAX_ROWS)
    return tree


def validate(sql: str) -> str:
    """Return a safe, LIMIT-capped version of `sql` or raise UnsafeSQL."""
    if not sql or not sql.strip():
        raise UnsafeSQL("empty query")
    if len(sql) > 5000:
        raise UnsafeSQL("query too long")
    sql = sql.strip().rstrip(";").strip()
    bare = _strip_strings(sql)
    if ";" in bare:
        raise UnsafeSQL("multiple statements are not allowed")
    if "--" in bare or "/*" in bare:
        raise UnsafeSQL("comments are not allowed in generated SQL")
    if FORBIDDEN_TOKENS.search(bare):
        raise UnsafeSQL("only read-only SELECT queries are allowed")
    if re.search(r"['\"][^'\"]*([/\\]|\.(csv|parquet|json|db|duckdb|txt|xlsx)\b)[^'\"]*['\"]", sql, re.I) and \
            re.search(r"\.(csv|parquet|json|db|duckdb|txt|xlsx)\b|https?:|s3:|[a-z]:\\", sql, re.I):
        raise UnsafeSQL("file paths and URLs are not allowed")
    try:
        trees = sqlglot.parse(sql, read="duckdb")
    except sqlglot.errors.ParseError as e:
        raise UnsafeSQL(f"could not parse SQL: {e}") from e
    if len(trees) != 1 or trees[0] is None:
        raise UnsafeSQL("exactly one statement is required")
    tree = trees[0]
    if not isinstance(tree, exp.Query):
        raise UnsafeSQL(f"only SELECT is allowed (got {type(tree).__name__})")
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise UnsafeSQL(f"forbidden operation: {type(node).__name__}")
        if isinstance(node, (exp.Anonymous, exp.Func)):
            name = _func_name(node)
            cls = type(node).__name__.lower()
            if name in FORBIDDEN_FUNCS or name.startswith(FORBIDDEN_PREFIXES) or cls in FORBIDDEN_CLASSES:
                raise UnsafeSQL(f"forbidden function: {name}")
    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    used = set()
    for t in tree.find_all(exp.Table):
        name = t.name.lower()
        if not name or not isinstance(t.this, exp.Identifier):
            raise UnsafeSQL("table functions / file scans are not allowed")
        if t.args.get("db") or t.args.get("catalog"):
            raise UnsafeSQL("schema-qualified tables are not allowed")
        if name.startswith(FORBIDDEN_PREFIXES):
            raise UnsafeSQL(f"system table not allowed: {name}")
        if name not in ALLOWED_TABLES and name not in cte_names:
            raise UnsafeSQL(f"unknown or non-whitelisted table: {name}")
        if name in ALLOWED_TABLES:
            used.add(name)
    _check_columns(tree, used)
    _check_output(tree)
    return _cap_limit(tree).sql(dialect="duckdb")

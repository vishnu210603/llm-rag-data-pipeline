import sqlglot
from sqlglot import exp
ALLOWED_TABLES = {
    "api_fct_orders",
    "api_dim_customer",
    "dim_restaurants",
    "mart_daily_city_revenue",
    "mart_delivery_sla",
    "mart_restaurant_performace",
    "api_reviews",
    "api_review_enriched"
}
ALLOWED_FUNCTIONS = {
    "COUNT", "SUM", "AVG", "MIN", "MAX",
    "ROUND", "ABS", "LOWER", "UPPER",
    "COALESCE", "NULLIF", "CAST", "TRY_CAST",
    "DATE_TRUNC", "EXTRACT", "YEAR", "MONTH",
    "DAY", "MEDIAN", "QUANTILE_CONT",
    "STDDEV", "STDDEV_POP", "STDDEV_SAMP",
    "ROW_NUMBER", "RANK", "DENSE_RANK",
    "LAG", "LEAD", "TRIM", "LENGTH",
    "CONCAT", "SUBSTRING", "CASE",
    "IF", "TIMESTAMP_TRUNC", "TIME_TO_STR",
    "STRFTIME", "DATE_PART", "GREATEST",
    "LEAST", "PERCENTILE_CONT", "AND",
    "OR", "CURRENT_DATE"
}
class SQLValidationError(ValueError):
    pass
class SQLValidator:
    def __init__(self, max_rows=100):
        self.max_rows = max_rows
    def validate(self, sql):
        if not isinstance(sql, str):
            raise SQLValidationError("SQL must be text")
        if len(sql) > 12000:
            raise SQLValidationError("SQL is too long")
        try:
            statements = sqlglot.parse(
                sql,
                read="duckdb"
            )
        except Exception as error:
            raise SQLValidationError(
                "Invalid SQL syntax"
            ) from error
        if len(statements) != 1:
            raise SQLValidationError(
                "Only one SQL statement is allowed"
            )
        tree = statements[0]
        if not isinstance(tree, exp.Select):
            raise SQLValidationError(
                "Only SELECT queries are allowed"
            )
        if tree.find(exp.Into):
            raise SQLValidationError(
                "SELECT INTO is not allowed"
            )
        cte_names = {
            cte.alias_or_name.lower()
            for cte in tree.find_all(exp.CTE)
        }
        if cte_names & ALLOWED_TABLES:
            raise SQLValidationError(
                "CTE cannot shadow an approved table"
            )
        physical_tables = set()
        for table in tree.find_all(exp.Table):
            if not isinstance(table.this, exp.Identifier):
                raise SQLValidationError(
                    "Table functions are not allowed"
                )
            name = table.name.lower()
            if table.catalog:
                raise SQLValidationError(
                    "External catalogs are not allowed"
                )
            if table.db and table.db.lower() != "main":
                raise SQLValidationError(
                    "Only the main schema is allowed"
                )
            if name in cte_names and not table.db:
                continue
            if name not in ALLOWED_TABLES:
                raise SQLValidationError(
                    f"Table not approved: {name}"
                )
            physical_tables.add(name)
        if not physical_tables:
            raise SQLValidationError(
                "Query must reference approved data"
            )
        for function in tree.find_all(exp.Func):
            name = (
                function.name
                if isinstance(function, exp.Anonymous)
                else function.sql_name()
            ).upper()
            if name not in ALLOWED_FUNCTIONS:
                raise SQLValidationError(
                    f"Function not approved: {name}"
                )
        for star in tree.find_all(exp.Star):
            if not isinstance(star.parent, exp.Count):
                raise SQLValidationError(
                    "Wildcard projections are not allowed"
                )
        if tree.find(exp.CrossJoin) if hasattr(
            exp, "CrossJoin"
        ) else False:
            raise SQLValidationError(
                "Cross joins are not allowed"
            )
        for join in tree.find_all(exp.Join):
            if (
                join.args.get("kind") == "CROSS"
                or not (
                    join.args.get("on")
                    or join.args.get("using")
                )
            ):
                raise SQLValidationError(
                    "Explicit join conditions required"
                )
        limit = tree.args.get("limit")
        if limit is None:
            tree = tree.limit(self.max_rows)
        else:
            value = limit.expression
            if not isinstance(value, exp.Literal):
                raise SQLValidationError(
                    "LIMIT must be a literal integer"
                )
            try:
                count = int(value.this)
            except ValueError:
                raise SQLValidationError(
                    "Invalid LIMIT"
                )
            if count < 1:
                raise SQLValidationError(
                    "LIMIT must be positive"
                )
            if count > self.max_rows:
                tree = tree.limit(self.max_rows)
        return {
            "sql": tree.sql(dialect="duckdb"),
            "tables": sorted(physical_tables),
            "validated": True
        }
validator = SQLValidator()
if __name__ == "__main__":
    tests = [
        (
            "SELECT COUNT(*) FROM api_fct_orders",
            True
        ),
        (
            "SELECT city, SUM(sales_amount) "
            "FROM api_fct_orders GROUP BY city",
            True
        ),
        (
            "DROP TABLE api_fct_orders",
            False
        ),
        (
            "SELECT * FROM api_reviews",
            False
        ),
        (
            "SELECT COUNT(*) FROM read_csv_auto('secret.csv')",
            False
        ),
        (
            "SELECT COUNT(*) FROM information_schema.tables",
            False
        ),
        (
            "SELECT COUNT(*) FROM api_fct_orders; "
            "DROP TABLE api_reviews",
            False
        ),
        (
            "SELECT city FROM api_fct_orders LIMIT 5000",
            True
        )
    ]
    for sql, expected in tests:
        try:
            result = validator.validate(sql)
            accepted = True
        except SQLValidationError:
            accepted = False
        status = "PASS" if accepted == expected else "FAIL"
        print(f"{status}: {sql}")
        if accepted != expected:
            raise RuntimeError("Validation test failed")

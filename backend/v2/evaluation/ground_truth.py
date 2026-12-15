from backend.v2.connectors.registry import registry

def verify_snapshot():
    rows = registry.get('duckdb').execute('SELECT COUNT(*) AS n, MIN(order_date) AS start_date, MAX(order_date) AS end_date, SUM(CASE WHEN is_delivered THEN sales_amount ELSE 0 END) AS revenue FROM api_fct_orders')
    row = rows[0]
    if (int(row['n']),str(row['start_date']),str(row['end_date']),int(row['revenue'])) != (10000000,'2024-01-01','2026-06-30',4418169887):
        raise RuntimeError('Snapshot differs from benchmark baseline; regenerate reference values.')
    return row

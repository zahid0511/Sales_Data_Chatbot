import duckdb
import pandas as pd

CSV_PATH = "/app/data/sales_data.csv"

def get_preview(limit: int = 100) -> list[dict]:
    query = f"SELECT * FROM read_csv_auto('{CSV_PATH}') LIMIT {limit}"
    df = duckdb.query(query).to_df()
    return df.to_dict(orient="records")

def run_deterministic_kpi(kpi_name: str) -> dict:
    queries = {
        "Total Revenue": f"SELECT SUM(Quantity * UnitPrice) AS value FROM read_csv_auto('{CSV_PATH}')",
        "Average Order Value": f"SELECT AVG(Quantity * UnitPrice) AS value FROM read_csv_auto('{CSV_PATH}')",
        "Highest Revenue Product": f"""
            SELECT Product, SUM(Quantity * UnitPrice) AS revenue
            FROM read_csv_auto('{CSV_PATH}')
            GROUP BY Product ORDER BY revenue DESC LIMIT 1
        """,
        "City-wise Revenue": f"""
            SELECT City, SUM(Quantity * UnitPrice) AS revenue
            FROM read_csv_auto('{CSV_PATH}')
            GROUP BY City ORDER BY revenue DESC
        """,
        "Best Salesperson": f"""
            SELECT Salesperson, SUM(Quantity * UnitPrice) AS revenue
            FROM read_csv_auto('{CSV_PATH}')
            GROUP BY Salesperson ORDER BY revenue DESC LIMIT 1
        """
    }
    if kpi_name not in queries:
        raise ValueError("Unsupported KPI requested.")
    
    result_df = duckdb.query(queries[kpi_name]).to_df()
    return {
        "result": result_df.to_dict(orient="records"),
        "executed_sql": queries[kpi_name].strip()
    }


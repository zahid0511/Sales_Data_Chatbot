import json
import re
from pathlib import Path
import duckdb
import yaml

import logging
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CSV_PATH = "/app/data/sales_data.csv"
SEMANTIC_PATH = Path(__file__).parent / "semantic_layer.yaml"

# Block any destructive, file-access, or configuration SQL commands
FORBIDDEN_SQL = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|REPLACE|TRUNCATE|"
    r"COPY|ATTACH|DETACH|INSTALL|LOAD|EXPORT|IMPORT|PRAGMA)\b",
    re.IGNORECASE
)


def load_semantic_context() -> str:
    with open(SEMANTIC_PATH, "r", encoding="utf-8") as f:
        schema = yaml.safe_load(f)
    return yaml.dump(schema, sort_keys=False)


def clean_sql(raw_output: str) -> str:
    # Strip markdown code fences if the LLM includes them
    cleaned = re.sub(r"```(?:sql)?", "", raw_output, flags=re.IGNORECASE).strip()
    return cleaned.rstrip(";").strip()


def validate_sql(sql: str) -> None:
    if not sql:
        raise ValueError("LLM returned an empty SQL query.")
    if ";" in sql:
        raise ValueError("Security Block: Multi-statement SQL queries are not allowed.")
    if not re.match(r"^(SELECT|WITH)\b", sql, re.IGNORECASE):
        raise ValueError("Security Block: Only read-only SELECT or WITH queries are permitted.")
    if FORBIDDEN_SQL.search(sql):
        raise ValueError("Security Block: Forbidden SQL keyword detected.")


def run_self_correcting_agent(question: str, api_key: str, max_retries: int = 3) -> dict:
    semantic_context = load_semantic_context()
    client = genai.Client(api_key=api_key)
    model_name = "gemini-3.5-flash-lite"

    system_prompt = (
        "You are a senior DuckDB SQL engineer. Convert the user's question into a single, "
        "read-only DuckDB SQL query using ONLY the schema, metrics, and rules below.\n"
        "Return ONLY the raw SQL query—no explanations, no markdown.\n\n"
        f"SEMANTIC LAYER:\n{semantic_context}"
    )

    prompt_history = [question]
    execution_trace = []
    con = duckdb.connect(database=":memory:")

    try:
        con.execute(f"CREATE VIEW sales_data AS SELECT * FROM read_csv_auto('{CSV_PATH}')")

        final_sql = ""
        result_rows = []

        for attempt in range(1, max_retries + 1):
            logger.info(f"[Attempt {attempt}] Requesting SQL from Gemini...")
            llm_res = client.models.generate_content(
                model=model_name,
                contents="\n\n".join(prompt_history),
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.0,
                ),
            )
            candidate_sql = clean_sql(llm_res.text or "")
            logger.info(f"[Attempt {attempt}] Generated SQL: {candidate_sql}")

            try:
                validate_sql(candidate_sql)
                df = con.execute(candidate_sql).df()
                result_rows = json.loads(df.head(50).to_json(orient="records", date_format="iso"))
                final_sql = candidate_sql

                execution_trace.append({
                    "attempt": attempt,
                    "sql": candidate_sql,
                    "status": "success",
                    "error": None,
                })
                break

            except Exception as err:
                error_msg = str(err)
                logger.warning(f"[Attempt {attempt}] Failed: {error_msg}")
                execution_trace.append({
                    "attempt": attempt,
                    "sql": candidate_sql,
                    "status": "failed",
                    "error": error_msg,
                })

                if attempt == max_retries:
                    raise RuntimeError(
                        f"Agent failed after {max_retries} attempts. Last error: {error_msg}"
                    )

                prompt_history.append(
                    f"Previous SQL failed:\n{candidate_sql}\n\n"
                    f"DuckDB Error:\n{error_msg}\n\n"
                    "Fix the DuckDB SQL query using the semantic layer. Return ONLY the corrected SQL."
                )

        logger.info("Synthesizing final business answer...")
        synthesis_prompt = (
            f"User Question: {question}\n"
            f"Executed SQL: {final_sql}\n"
            f"Query Result (JSON): {json.dumps(result_rows)}\n\n"
            "Write a clear, concise business answer based strictly on the query result."
        )
        summary_res = client.models.generate_content(
            model=model_name,
            contents=synthesis_prompt,
            config=types.GenerateContentConfig(temperature=0.2),
        )

        return {
            "answer": (summary_res.text or "").strip(),
            "final_sql": final_sql,
            "data": result_rows,
            "attempts_used": len(execution_trace),
            "execution_trace": execution_trace,
        }

    finally:
        con.close()
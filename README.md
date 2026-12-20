# 📊 Sales_Data_Chatbot

A clean, Dockerized AI analytics app that lets you ask questions about sales data in plain English and get **verified DuckDB SQL results** instead of unverified AI guesses.

Built to go one step beyond a basic "chat with your CSV" app by adding **basic SQL safety checks**, **a shared YAML schema**, **automatic error retries**, and **full query transparency**.

## ✨ Key Highlights

* **Safer than raw code execution:** Uses read-only **DuckDB SQL** with regex checks (`SELECT` / `WITH` only, blocks `DROP`, `DELETE`, `COPY`, `PRAGMA`, and `;`) instead of running AI-generated Python with `exec()`.

* **Consistent metrics (`semantic_layer.yaml`):** Column descriptions, formulas (`Revenue`, `Average_Order_Value`), and formatting rules live in one YAML file so the AI doesn't invent definitions.

* **Fast, free core KPIs:** Common metrics run directly as predefined DuckDB SQL queries—no API cost and zero hallucination.

* **Self-correcting retry loop:** If Gemini writes SQL that fails in DuckDB, the backend sends the exact error back to `gemini-2.5-flash` (up to 3 tries) so it can fix its own query.

* **No black box:** Every answer displays the **final executed SQL**, the **result table**, and the **attempt-by-attempt execution trace**.

## 📸 Screenshots & Test Cases

All test cases were run individually against the live Docker setup and saved inside the `test/` folder.

### 1. App UI & Verified SQL Trace

> Shows the generated DuckDB SQL using `SUM(Quantity * UnitPrice)` and `ROUND(..., 2)`, verified on Attempt 1.

### 2. SQL Guardrail Test

> Blocks unsafe statements (`DROP`, `DELETE`, `COPY`, `PRAGMA`) and multi-statement `;` inputs before DuckDB runs them.

### 3. Self-Correction & Missing Column Handling

> Retries on DuckDB errors by feeding the traceback back to Gemini, or flags missing columns instead of making up numbers.

### 4. Semantic Layer Rules (`ILIKE`, `LIMIT 50`, `ROUND`)

> Applies `ILIKE '%laptop%'` (counting both `Laptop` and `Gaming Laptop` = **40 units in Kolkata**) and keeps the `LIMIT 50` and rounding rules.

## 🏗️ How It Works

```
[ Streamlit UI :8501 ]
          │
          ▼  HTTP / JSON
[ FastAPI Backend :8000 ]
   ├── GET  /health         ──► Health check
   ├── GET  /data/preview   ──► Reads sales_data.csv via DuckDB
   ├── POST /analyze/kpi    ──► Runs predefined SQL KPIs (no LLM call)
   └── POST /analyze/ai     ──► 1. Loads backend/semantic_layer.yaml
                                2. Generates SQL with gemini-2.5-flash
                                3. Cleans & checks SQL safety rules
                                4. Runs in an in-memory DuckDB view
                                5. Retries up to 3 times on error
                                6. Summarizes the verified result

```

## 🛠️ Tech Stack

* **Backend:** Python 3.11, FastAPI, Pydantic, Uvicorn

* **Data Engine:** DuckDB, Pandas

* **AI:** Google Gemini (`gemini-3.5-flash-lite` via `google-genai`), PyYAML

* **Frontend:** Streamlit, Requests

* **Setup:** Docker & Docker Compose (2 containers + read-only data volume)

## 🚀 Quick Start

Make sure you have **Docker Desktop** running and a **Gemini API key** from Google AI Studio.

```
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
docker compose up --build

```

* **App UI:** `http://localhost:8501`

* **API Docs (Swagger):** `http://localhost:8000/docs`

## 📁 Project Structure

```
ai-sales-analyzer/
├── data/
│   └── sales_data.csv           # 60-row sample dataset for testing
├── backend/
│   ├── main.py                  # FastAPI endpoints & input checks
│   ├── data_engine.py           # Preview & predefined DuckDB KPIs
│   ├── agent_engine.py          # SQL guardrails & self-correcting loop
│   ├── semantic_layer.yaml      # Table schema, formulas & rules
│   └── requirements.txt
├── frontend/
│   ├── app.py                   # Streamlit UI (talks to FastAPI only)
│   └── requirements.txt
├── test/                        # Screenshots of individual test runs
├── Dockerfile.backend
├── Dockerfile.frontend
└── docker-compose.yml

```

## 📊 Sample Dataset Reference (`data/sales_data.csv`)

| Question / KPI | Expected Result | 
| ----- | ----- | 
| Total Revenue | `181,034.64` | 
| Average Order Value | `3,017.24` | 
| Highest Revenue Product | `Laptop` (`79,199.12`) | 
| Top City by Revenue | `Kolkata` (`45,409.16`) | 
| Best Salesperson | `Priya` (`55,110.18`) | 
| Most Laptops Sold (`ILIKE '%laptop%'`) | `Kolkata` (`40` units) | 

## 🔜 Next Ideas

* Disable DuckDB external file access (`SET enable_external_access = false`) after loading into memory

* Add SQLite query logging and simple thumbs-up / thumbs-down feedback

* Add basic caching for repeated questions

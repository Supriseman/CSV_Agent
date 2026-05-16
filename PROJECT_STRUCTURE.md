# Project Structure

```text
CSV_Agent/
|
|-- app.py
|   Streamlit UI: upload CSV, nhap request, goi agent, hien thi va tai ket qua.
|
|-- requirements.txt
|   Danh sach thu vien can cai dat.
|
|-- .env
|   Cau hinh API key va model.
|   Vi du:
|   LLM_PROVIDER=gemini
|   GEMINI_API_KEY=...
|   GEMINI_MODEL=gemini-2.5-flash
|
|-- .gitignore
|   Bo qua virtualenv, cache, log, API key va file CSV runtime.
|
|-- README.md
|   Huong dan cai dat va chay nhanh.
|
|-- PROJECT_STRUCTURE.md
|   Tai lieu mo ta cau truc project.
|
|-- agent/
|   |
|   |-- __init__.py
|   |
|   |-- core_agent.py
|   |   Dieu phoi workflow ReAct:
|   |   observe data -> goi LLM -> sinh code Pandas -> execute -> retry neu loi -> save output.
|   |
|   |-- llm_clients.py
|   |   Lop ket noi LLM, hien ho tro Gemini va OpenAI.
|   |
|   |-- prompts.py
|       System prompt va repair prompt cho agent.
|
|-- tools/
|   |
|   |-- __init__.py
|   |
|   |-- info_tools.py
|   |   Tool doc thong tin DataFrame: info, head, describe, schema, missing values.
|   |
|   |-- cleaning_tools.py
|   |   Helper lam sach du lieu: drop duplicates, dropna, fill missing bang mean/median/mode/value.
|   |
|   |-- python_repl.py
|       Moi truong chay code Pandas do LLM sinh ra, co gioi han quyen.
|
|-- data/
|   |
|   |-- raw/
|   |   File CSV goc duoc upload.
|   |   Runtime files, khong nen commit.
|   |
|   |-- processed/
|       File CSV sau khi agent xu ly.
|       Runtime files, khong nen commit.
|
|-- .venv/
    Virtual environment local.
    Khong commit.
```

## Main Flow

```text
User uploads CSV in Streamlit
        |
        v
app.py saves file to data/raw/
        |
        v
CSVAgent.run()
        |
        v
Observe DataFrame with info_tools
        |
        v
Call Gemini/OpenAI through llm_clients
        |
        v
Run generated Pandas code in PythonRepl
        |
        +-- error --> send error back to LLM and retry
        |
        v
Save cleaned CSV to data/processed/cleaned_data.csv
        |
        v
Return plan, explanation, execution history to Streamlit
```


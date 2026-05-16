# CSV Agent

Agent AI lam sach file CSV theo workflow ReAct:

1. Doc file CSV va quan sat `df.info()`, `df.head()`, missing values, `df.describe()`.
2. Goi LLM de lap ke hoach va sinh code Pandas.
3. Chay code trong Pandas REPL co gioi han quyen.
4. Neu loi, gui traceback ve LLM de sua code va thu lai.
5. Luu ket qua vao `data/processed/cleaned_data.csv`.

## Cai dat

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
```

Tao file `.env` tu template:

```powershell
Copy-Item .env.example .env
```

Sau do sua file `.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash

# Optional OpenAI fallback
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4.1-mini
```

## Chay ung dung

```powershell
streamlit run app.py
```

Sau do upload file CSV, nhap yeu cau lam sach du lieu va bam `Chay Agent`.

## Cau truc

```text
data/raw/          File CSV goc
data/processed/    File CSV da xu ly
tools/             Info tools, cleaning helpers, Python REPL
agent/             Prompt va core agent
app.py             Streamlit UI
```

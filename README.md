# Invoice Ingestion TiDB Agent

A multimodal invoice extraction pipeline powered by Gemini 2.5 Flash structured output with automated ingestion into TiDB Cloud. Extracts key invoice fields reliably from documents and stores structured records for downstream querying.

> **Demo / Data Notice:** This repository uses synthetic/demo inputs and placeholder `.env.example` configuration only. No real invoices or credentials are included.

## Tech Stack
- **Extraction Model:** Gemini 2.5 Flash (structured output)
- **Database:** TiDB Cloud
- **Language:** Python

## Project Structure
```text
invoice-ingestion-tidb-agent/
├── .env.example
├── .gitignore
├── main.py
└── requirements.txt
```

## Quick Start
```bash
git clone https://github.com/dwivediishan457/invoice-ingestion-tidb-agent.git
cd invoice-ingestion-tidb-agent
pip install -r requirements.txt
cp .env.example .env
python main.py
```

## Status
Local portfolio prototype requiring valid Gemini API and TiDB Cloud credentials in `.env`.

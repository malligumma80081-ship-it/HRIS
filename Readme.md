
# Healthcare Report Intelligence System

## Overview

An AI-powered healthcare document intelligence
application using Generative AI.

## Technology Stack

- Python 3.11
- Ollama Llama 3.2
- FastAPI
- Streamlit
- PyMuPDF
- Pydantic
- Pytest

## Features

1. Medical PDF upload
2. PDF text extraction
3. Healthcare report summarization
4. Context-grounded question answering
5. Medical terminology explanation
6. Patient-friendly explanations
7. Structured JSON responses
8. Input validation
9. Automated testing

## Architecture

Streamlit -> FastAPI -> PDF Service
                    -> Ollama LLM Service

## Installation

Create a virtual environment:

python -m venv venv

Activate:
venv/scripts/activate
.\venv\Scripts\Activate.ps1

Install dependencies:

pip install -r requirements.txt

Start Ollama:

ollama run llama3.2

Start backend:

uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
uvicorn backend.main:app --reload

Start frontend:

streamlit run frontend/app.py

## Testing

pytest -v

## Medical Safety

This application is an experimental
decision-support and document-understanding
prototype.

It is not a diagnostic or treatment system.
Clinical review is required.

# Gen-AI-output
<!-- report .png  -->
![alt text](image.png)

<!-- AI-summary -->
![alt text](image-1.png)

<!-- ASK-Question -->
it getting  some error it will fix it soon 
![alt text](image-2.png)

<!-- Patient-Explanation -->
![alt text](image-3.png)
<!-- 
Document-Upload & process Report  -->
![alt text](image-4.png)


# – Agentic AI Extension

## Project

Autonomous Healthcare Assistant

## Overview

A supervised healthcare agent built using
LangGraph and Ollama Llama 3.2.

## Agent Capabilities

- Task understanding
- Dynamic tool selection
- Multi-step execution
- Report searching
- Local knowledge retrieval
- Medical report summarization
- Patient-friendly explanation drafting
- Execution tracing
- Human approval workflow

## Architecture

Streamlit
    |
FastAPI
    |
LangGraph Agent
    |
Llama 3.2 Planner
    |
Tool Registry
    |
Healthcare Report / Local Knowledge Base
    |
SQLite Approval Records

## Technologies

- Python 3.11
- LangGraph
- Ollama Llama 3.2
- FastAPI
- Streamlit
- SQLite
- Pydantic
- Pytest

## Run

pip install -r requirements-day2.txt

uvicorn backend.main:app --reload

streamlit run frontend/app.py

## Tests

pytest -m "not integration" -v

## Safety

The agent is a healthcare information assistant.
It does not independently diagnose, prescribe
or make clinical decisions.

Patient-facing explanations require
qualified clinician review.

Generated summaries and explanations pass through
automated safety checks before they are returned.
Agent tool requests and MCP tool arguments are
validated before execution, and response evaluations
are recorded for both accepted and blocked outputs.
Passing automated checks does not establish medical
accuracy or clinician approval.

# Agentic-AI output image
![alt text](image-5.png)
![alt text](image-6.png)

##  – Healthcare MCP Server

### Features
- Model Context Protocol server
- MCP tool discovery
- Healthcare report search
- Healthcare knowledge retrieval
- Medical report summarization
- Patient explanation drafting
- MCP resource and prompt
- FastAPI integration
- Streamlit MCP tool explorer
- Tool allowlisting and input validation

### Technology
- Python 3.11
- MCP Python SDK 2.x
- FastAPI
- Streamlit
- Ollama Llama 3.2
- Pytest

### Safety
Patient-facing explanations require clinician review.
This project does not provide autonomous diagnosis or treatment.
MCP tool names and arguments are validated by the server.
Automated response checks do not establish clinical accuracy.

# MCP-Output-image
![alt text](image-7.png)
![alt text](image-8.png)

## – Healthcare AI Evaluation Framework

Features:
- Golden evaluation dataset
- Keyword recall
- Answer relevance
- Evidence coverage
- Citation validation
- Grounding proxy
- Healthcare safety screening
- Ollama LLM-as-a-judge
- FastAPI evaluation endpoints
- Streamlit evaluation dashboard
- Automated pytest suite

Note:
Evaluation metrics are engineering quality signals.
They do not establish clinical accuracy or regulatory compliance.

# Evaluation-Output-Image
![alt text](image-9.png)
![alt text](image-10.png)

# Guardrails-Output-Images
![alt text](image-11.png)
![alt text](image-12.png)
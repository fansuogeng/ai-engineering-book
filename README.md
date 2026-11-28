# AI Engineering from Prototype to Production

Companion code for *AI Engineering from Prototype to Production* by **Michael Geng**. The examples develop a fictional workplace policy assistant through evaluation, retrieval, citations, tool calling, MCP, and deployment.

## Get started

Clone or download this repository and run the commands from its root. Most chapters use Python 3.10 or later and the standard library. Start with the offline evaluation.

```sh
python3 examples/chapter_01_evaluation.py
```

The chapter entry points use scripted responses and fictional data by default. You can run the core exercises without an API key or a model download.

Open a notebook from the repository root or the `examples` directory, select a Python kernel, and run the cells in order. The notebooks show saved output from the fictional exercises.

**In Google Colab**, choose a chapter's **Open in Colab** link and run the setup cell first. It fetches the companion files into that runtime. The Chapter 8 setup cell also installs the pinned MCP SDK. Chapter 13 requires SQLite with FTS5. For the optional live Ollama exercises, use a local environment with Ollama running.

| Chapter | Script | Notebook | Colab |
| --- | --- | --- | --- |
| 1. Evaluation | [chapter_01_evaluation.py](examples/chapter_01_evaluation.py) | [Open notebook](examples/chapter_01_evaluation.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_01_evaluation.ipynb) |
| 2. First LLM version | [chapter_02_first_llm.py](examples/chapter_02_first_llm.py) | [Open notebook](examples/chapter_02_first_llm.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_02_first_llm.ipynb) |
| 3. Document preparation | [chapter_03_documents.py](examples/chapter_03_documents.py) | [Open notebook](examples/chapter_03_documents.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_03_documents.ipynb) |
| 4. Retrieval | [chapter_04_retrieval.py](examples/chapter_04_retrieval.py) | [Open notebook](examples/chapter_04_retrieval.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_04_retrieval.ipynb) |
| 5. Citations | [chapter_05_citations.py](examples/chapter_05_citations.py) | [Open notebook](examples/chapter_05_citations.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_05_citations.ipynb) |
| 6. Uncertainty | [chapter_06_uncertainty.py](examples/chapter_06_uncertainty.py) | [Open notebook](examples/chapter_06_uncertainty.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_06_uncertainty.ipynb) |
| 7. Tool calling | [chapter_07_tool_calling.py](examples/chapter_07_tool_calling.py) | [Open notebook](examples/chapter_07_tool_calling.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_07_tool_calling.ipynb) |
| 8. MCP | [chapter_08_mcp.py](examples/chapter_08_mcp.py) | [Open notebook](examples/chapter_08_mcp.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_08_mcp.ipynb) |
| 9. Access control | [chapter_09_access.py](examples/chapter_09_access.py) | [Open notebook](examples/chapter_09_access.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_09_access.ipynb) |
| 10. Local HTTP service | [chapter_10_service.py](examples/chapter_10_service.py) | [Open notebook](examples/chapter_10_service.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_10_service.ipynb) |
| 11. Measurement | [chapter_11_measurement.py](examples/chapter_11_measurement.py) | [Open notebook](examples/chapter_11_measurement.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_11_measurement.ipynb) |
| 12. Release evaluation | [chapter_12_release_evaluation.py](examples/chapter_12_release_evaluation.py) | [Open notebook](examples/chapter_12_release_evaluation.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_12_release_evaluation.ipynb) |
| 13. Search index | [chapter_13_search_index.py](examples/chapter_13_search_index.py) | [Open notebook](examples/chapter_13_search_index.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_13_search_index.ipynb) |
| 14. Multi-step requests | [chapter_14_multi_step.py](examples/chapter_14_multi_step.py) | [Open notebook](examples/chapter_14_multi_step.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_14_multi_step.ipynb) |
| 15. Feedback review | [chapter_15_feedback_review.py](examples/chapter_15_feedback_review.py) | [Open notebook](examples/chapter_15_feedback_review.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_15_feedback_review.ipynb) |
| 16. Incident replay | [chapter_16_incident_replay.py](examples/chapter_16_incident_replay.py) | [Open notebook](examples/chapter_16_incident_replay.ipynb) | [Open in Colab](https://colab.research.google.com/github/fansuogeng/ai-engineering-book/blob/main/examples/chapter_16_incident_replay.ipynb) |

For commands requiring a question, pass it as one quoted argument.

```sh
python3 examples/chapter_02_first_llm.py 'When should I submit expense claims?'
python3 examples/chapter_07_tool_calling.py 'What is the status of EXP-1042?'
```

## MCP exercise

Chapter 8 uses Python 3.11 or later and the pinned SDK in [requirements-mcp.txt](requirements-mcp.txt). The commands below use the macOS and Linux virtual environment layout. On Windows use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-mcp.txt
.venv/bin/python examples/chapter_08_mcp.py 'What is the status of EXP-1042?'
```

The client launches the local expense server as a subprocess.

## Optional live model and HTTP exercises

For a live model, start Ollama and pass an installed model's name using `--model`. Use a tool-capable model for the tool calling exercises.

```sh
python3 examples/chapter_02_first_llm.py 'When should I submit expense claims?' --model llama3.2
```

Chapter 10 starts a local service on `127.0.0.1:8000`. Run it in one terminal and send the requests described in the book from another. Chapter 11 can summarize the JSONL events from that service. Chapter 10 uses a fixed fictional staff identity for local smoke tests.

```sh
python3 examples/chapter_10_service.py 2> service-events.jsonl
python3 examples/chapter_11_measurement.py service-events.jsonl
```

Run the second command after stopping the listener.

## Capstone

Compare the [baseline snapshot](examples/capstone_policies.json) with the [candidate snapshot](examples/capstone_policies_v2.json) using the document preparation script.

```sh
python3 examples/chapter_03_documents.py \
  --policies examples/capstone_policies.json \
  --compare examples/capstone_policies_v2.json
```

## Extended exercises

Chapter 13 requires Python's SQLite library with FTS5 full-text search enabled. Chapters 14–16 use the standard library, fictional policy snapshots, and scripted results. The incident replay uses no live server.

```sh
python3 examples/chapter_13_search_index.py compare --limit 1
python3 examples/chapter_14_multi_step.py \
  --step deadline --step claim-status --claim-id EXP-1042
python3 examples/chapter_15_feedback_review.py
python3 examples/chapter_16_incident_replay.py --case stale-policy
```

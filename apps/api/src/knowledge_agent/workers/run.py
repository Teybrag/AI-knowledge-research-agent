"""Run the background ingestion worker with ``python -m knowledge_agent.workers.run``."""

from knowledge_agent.workers.ingestion import run_worker

if __name__ == "__main__":
    run_worker()

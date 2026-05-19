# Elite SWE Agent (Devin Clone)

This project is a modular, production-ready autonomous software engineering agent architecture.

## Architecture

- **Reasoning Core**: ReAct loop (Thought/Action/Observation) with "System 2" debugging.
- **System 2 Debugging**: When an error is detected, the agent generates 3 sequential hypotheses, tests them in isolated Git branches, and only merges if tests pass.
- **Execution Planner**: Dynamic DAG-based planner with state management and resilience fallback to simulators.
- **Sandbox**: Docker-based isolated environment for safe code execution.
- **Streaming**: FastAPI + WebSockets for real-time thought and status streaming.

## Project Structure

```
src/
├── api/             # FastAPI & WebSockets
├── core/            # LLM, Planner, Agent Brain
├── sandbox/         # Docker Manager & Dockerfile
├── simulators/      # Fallback mocks
└── tools/           # File & Bash tools
tests/               # Unit tests
```

## Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Set your API Key: `export LIGHTNING_API_KEY=your_key`
3. Build the sandbox: `python -c "from src.sandbox.manager import SandboxManager; SandboxManager().build_image('src/sandbox/Dockerfile')"`
4. Run the API: `uvicorn src.api.server:app --reload`

## Running Tests
`python -m pytest tests/`

# 🤝 Contributing to Vulpine

Thank you for your interest in making **Vulpine** even better! This project is a modular intelligent agent system, and we welcome contributions that improve Lynn's reasoning, planning, and execution capabilities.

---

## 📂 Project Hierarchy

Understanding the folder structure is key to extending the system.

- **`src/agents/lynn.py`**: The central controller. Start here to understand the core thinking loop.
- **`src/core/`**: Modular brain components.
  - `planner.py`: Responsible for multi-step task decomposition.
  - `reasoning.py`: Handles classification and clarification.
  - `executor.py`: Manages file creation and shell command execution.
  - `memory.py`: Vector search via ChromaDB.
  - `validator.py`: Catch-all for output formatting and safety.
- **`src/utils/`**: Shared tools like the custom logger (`logger.py`) and file handlers (`file_tools.py`).
- **`config/`**: Configuration is split for readability.
  - `agent_config.yaml`: The "soul" of Lynn (identity, personality, capabilities).
  - `model_config.yaml`: Model definitions and routing logic.

---

## 🦊 General Guidelines

1. **Keep it Modular**: New features should generally be added as new classes in `src/core/` or as new handler methods in `Lynn.py`.
2. **Lynn's Identity**: Lynn is warm, sharp, and fox-themed. Avoid clinical or overly formal responses unless the user requests it.
3. **Safety First**: Any destructive actions (like clearing all memories) should require a manual override or explicit confirmation.
4. **No Code Without Tests**: If you add a new core module, please add a corresponding test in the `tests/` directory.

---

## 🧪 Development Workflow

1. **Fork the repo** and create a feature branch.
2. **Setup your environment**:
   ```bash
   python -m venv venv
   source venv/Scripts/activate # Windows
   pip install -r requirements.txt
   ```
3. **Pull the model**:
   Ensure `ollama` is running and you have pulled the primary model (default `qwen2.5-coder:7b`).
4. **Test your change** in the CLI first:
   ```bash
   python agent.py
   ```
5. **Verify the UIs**:
   Ensure both the Streamlit app and Desktop Clippy still function correctly after your changes.

---

## 🛠️ Performance & Models

We currently optimize for **4GB VRAM** stability using the `qwen2.5-coder:7b` model. If you introduce a feature that significantly increases the context size or requires a larger model, please document the requirements.

---

## 🗂️ Project Standards
- **Style Guide**: PEP 8 for Python.
- **Console Output**: Use the `rich` library for formatted terminal output.
- **Logging**: All major brain events should be logged via `src.utils.logger`.

---

[Insert Contact/Community info] - Let's build something beautiful.

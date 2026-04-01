# 🏗️ Architecture: The Vulpine Brain

This document details the internal workings of **Lynn**, the intelligence core of the Vulpine project. Lynn is designed with a modular architecture that separates concern between high-level reasoning, tactical planning, and code execution.

---

## 🔁 The Core Thinking Loop

Every message Lynn receives travels through a deterministic thinking loop within `src/agents/lynn.py`. This ensures consistency and prevents her from writing code without first understanding the "Why."

```mermaid
graph TD
    A[User Message] --> B{Reasoning: Classify}
    B -- Build/Code/UI --> C{Clarification Needed?}
    C -- Yes --> D[Ask User]
    C -- No --> E[Recall Memory]
    B -- General/Other --> E
    E --> F[Route to Handler]
    F --> G[Execution / Planning]
    G --> H[Validator: Safety Check]
    H --> I[Memory: Remember Context]
    I --> J[Final Response]
```

---

## 🧠 Core Components (`src/core/`)

Lynn's brain is split into six main modules, each acting as a specialized "department."

### 1. Reasoning (`reasoning.py`)
- **Classification**: Determines if the user wants to build a feature, fix a bug, or just chat.
- **Clarification**: Detects ambiguity. If a request is too vague (e.g., "Make a website"), Lynn will pause to ask for specifics.

### 2. Planner (`planner.py`)
- **Strategic Mapping**: Breaks complex multi-file builds into a series of logical steps.
- **Visualisation**: Formats the plan into a clean, human-readable display before building begins.

### 3. Executor (`executor.py`)
- **Building**: The hands of the operation. It manages file creation, handles project naming, and formats code blocks.
- **Knowledge Retrieval**: Integrates static knowledge from the knowledge base into its responses.

### 4. Memory (`memory.py`)
- **Vector Storage**: Uses **ChromaDB** to store conversations and code fragments as embeddings.
- **Contextual Recall**: When you ask a question, Lynn "searches" her past memories to find relevant context, allowing her to "remember" things you told her weeks ago.

### 5. Validator (`validator.py`)
- **Self-Correction**: Every response is scanned for formatting issues, truncated code blocks, or missing boilerplate before the user ever sees it.

---

## 💾 Data Persistence

### Memories
Stored in `data/memory/`. These are persistent SQLite/Parquet files managed by ChromaDB. Lynn categorizes memories by "Project" so she doesn't mix up your React dashboard with your Python API.

### Knowledge Base
Stored in `data/knowledge/`. These are static files that give Lynn "pre-trained" context about specific libraries, coding standards, or your unique preferences.

---

## 🔌 Interface Layer

Lynn communicates with the world through a unified **FastAPI** backend (`lynn_api.py`). This allows the high-performance PyQt5 Desktop Clippy and the Streamlit Web Studio to share the same "Brain" instance simultaneously.

- **Port**: 7842
- **Routes**:
  - `GET /status`: Health check and memory stats.
  - `POST /chat`: The primary entry point for thinking.
  - `GET /files`: Lists recently built project files.

---

## 🦊 Design Philosophy

1. **Ask First**: No code is written until requirements are 100% clear.
2. **Context is King**: Cross-session memory is the foundation of a true "assistant."
3. **No Placeholders**: Never say "rest of code goes here." If it's worth writing, it's worth writing in full.

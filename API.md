# 📡 Lynn API Documentation

This document specifies the REST API exposed by `lynn_api.py`. Lynn's desktop and web clients use this service to communicate with the core agent.

---

## 🛠️ Configuration

- **Default Host**: `127.0.0.1`
- **Default Port**: `7842`
- **Base URL**: `http://127.0.0.1:7842`

---

## 📡 Endpoints

### 1. `GET /`
Check if the API is running.
- **Response**: `{"status": "Lynn API running", "port": 7842}`

### 2. `GET /status`
Retrieve current agent status, model info, and memory count.
- **Response**:
  ```json
  {
    "online": true,
    "name": "Lynn",
    "memories": 45,
    "model": "qwen2.5-coder:7b"
  }
  ```

### 3. `POST /chat`
The main endpoint for interacting with Lynn.
- **Request Body**:
  ```json
  { "text": "What are you working on?" }
  ```
- **Response**:
  ```json
  { "reply": "Just thinking about the architecture of your next project. Where were we?" }
  ```

### 4. `GET /memories`
List memory counts globally and per-project.
- **Response**:
  ```json
  {
    "count": 45,
    "projects": { "project-a": 12, "project-b": 33 }
  }
  ```

### 5. `GET /files`
Lists all files currently stored in the `/output` directory.
- **Response**:
  ```json
  {
    "files": ["file1.py", "index.html", "style.css"]
  }
  ```

### 6. `DELETE /memory/clear`
Clears all agent memories.
- **Note**: Currently non-functional as a safety measure. Delete the `data/memory` directory manually to reset.

---

## 🧪 Quick Test
You can test the API using `curl`:
```bash
curl -X POST http://127.0.0.1:7842/chat \
     -H "Content-Type: application/json" \
     -d '{"text": "Hello Lynn"}'
```

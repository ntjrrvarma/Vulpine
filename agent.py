"""
Universal Coding Agent
Powered by qwen3.5:397b-cloud via Ollama

Drop this file in ANY project folder and run it.
The agent scans the repo, understands the project,
fixes bugs, writes READMEs, generates architecture docs,
and answers questions about the codebase.

Usage:
  pip install ollama
  python agent.py
"""

import os
import re
import sys
import json
from pathlib import Path
from datetime import datetime

try:
    from ollama import chat
except ImportError:
    print("Missing dependency. Run: pip install ollama")
    sys.exit(1)


# ── Configuration ─────────────────────────────────────────

MODEL          = "minimax-m2.7:cloud"
MAX_FILE_SIZE  = 100_000   # bytes — skip files larger than this
MAX_FILES      = 150       # max files to include in context

INCLUDE_EXTENSIONS = {
    # Code
    ".js", ".jsx", ".ts", ".tsx",
    ".py", ".go", ".rs", ".java",
    ".c", ".cpp", ".h", ".hpp",
    ".rb", ".php", ".swift", ".kt",
    ".dart", ".scala", ".cs",
    # Config
    ".json", ".yaml", ".yml",
    ".toml", ".ini", ".env.example",
    ".config.js", ".config.ts",
    # Web
    ".html", ".css", ".scss", ".sass",
    # Docs
    ".md", ".txt", ".rst",
    # Shell
    ".sh", ".bash", ".zsh",
    # Database
    ".sql", ".prisma",
    # Docker
    "Dockerfile", ".dockerignore",
    "docker-compose.yml",
    # Other
    ".gitignore", "Makefile",
    "Procfile", "requirements.txt",
    "package.json", "pyproject.toml",
    "Cargo.toml", "go.mod",
}

EXCLUDE_DIRS = {
    "node_modules", ".git", "dist", "build",
    ".vite", "__pycache__", ".next", "coverage",
    ".pytest_cache", "venv", ".venv", "env",
    ".env", "target", "out", ".output",
    ".nuxt", ".svelte-kit", "vendor",
    ".idea", ".vscode", ".DS_Store",
}

EXCLUDE_FILES = {
    ".env", ".env.local", ".env.production",
    "package-lock.json", "yarn.lock",
    "pnpm-lock.yaml", "poetry.lock",
    "Cargo.lock",
}


# ── File scanning ─────────────────────────────────────────

def scan_repo(root: Path) -> dict:
    """
    Recursively scan the repo.
    Returns dict of {relative_path: file_content}
    """
    files  = {}
    errors = []

    for filepath in sorted(root.rglob("*")):
        # Skip excluded directories
        if any(ex in filepath.parts for ex in EXCLUDE_DIRS):
            continue

        # Skip non-files
        if not filepath.is_file():
            continue

        # Skip excluded filenames
        if filepath.name in EXCLUDE_FILES:
            continue

        # Check extension OR exact filename match
        if (filepath.suffix not in INCLUDE_EXTENSIONS and
                filepath.name not in INCLUDE_EXTENSIONS):
            continue

        # Skip large files
        try:
            size = filepath.stat().st_size
            if size > MAX_FILE_SIZE:
                continue
            if size == 0:
                continue
        except OSError:
            continue

        # Read file
        try:
            rel  = str(filepath.relative_to(root))
            text = filepath.read_text(encoding="utf-8", errors="replace")
            files[rel] = text
        except Exception as e:
            errors.append(f"{filepath}: {e}")

        # Respect max file limit
        if len(files) >= MAX_FILES:
            break

    return files, errors


def format_context(files: dict) -> str:
    """Format all files into a single readable context string"""
    parts = []
    for path, content in sorted(files.items()):
        parts.append(f"\n{'='*60}")
        parts.append(f"FILE: {path}")
        parts.append(f"{'='*60}")
        parts.append(content)
    return "\n".join(parts)


def detect_project_type(files: dict) -> str:
    """
    Detect the project type from files present.
    Returns a brief description for the system prompt.
    """
    paths = set(files.keys())
    names = {Path(p).name for p in paths}

    hints = []

    # Frontend frameworks
    if "package.json" in names:
        pkg = files.get("package.json", "")
        if "next"       in pkg: hints.append("Next.js")
        if "react"      in pkg: hints.append("React")
        if "vue"        in pkg: hints.append("Vue")
        if "svelte"     in pkg: hints.append("Svelte")
        if "pixi"       in pkg: hints.append("PixiJS")
        if "three"      in pkg: hints.append("Three.js")
        if "vite"       in pkg: hints.append("Vite")
        if "tailwind"   in pkg: hints.append("Tailwind")
        if "typescript" in pkg: hints.append("TypeScript")
        if "flutter"    in pkg: hints.append("Flutter Web")

    # Backend
    if "requirements.txt"  in names: hints.append("Python")
    if "pyproject.toml"    in names: hints.append("Python")
    if "go.mod"            in names: hints.append("Go")
    if "Cargo.toml"        in names: hints.append("Rust")
    if "pom.xml"           in names: hints.append("Java/Maven")
    if "build.gradle"      in names: hints.append("Java/Gradle")

    # Frameworks
    for _, content in files.items():
        if "fastapi"    in content.lower(): hints.append("FastAPI")
        if "django"     in content.lower(): hints.append("Django")
        if "flask"      in content.lower(): hints.append("Flask")
        if "express"    in content.lower(): hints.append("Express")
        if "ollama"     in content.lower(): hints.append("Ollama/LLM")
        if "chromadb"   in content.lower(): hints.append("ChromaDB")
        if "langchain"  in content.lower(): hints.append("LangChain")
        if "kubernetes" in content.lower(): hints.append("Kubernetes")
        if "docker"     in content.lower(): hints.append("Docker")
        if "terraform"  in content.lower(): hints.append("Terraform")

    # Deployment
    if "Procfile"              in names: hints.append("Railway/Heroku")
    if "vercel.json"           in names: hints.append("Vercel")
    if "netlify.toml"          in names: hints.append("Netlify")
    if ".github"               in paths: hints.append("GitHub Actions")
    if "docker-compose.yml"    in names: hints.append("Docker Compose")

    # Deduplicate while preserving order
    seen  = set()
    dedup = []
    for h in hints:
        if h not in seen:
            seen.add(h)
            dedup.append(h)

    return ", ".join(dedup) if dedup else "Unknown stack"


# ── System prompt ─────────────────────────────────────────

def build_system_prompt(root: Path, files: dict, context: str) -> str:
    project_type = detect_project_type(files)
    file_count   = len(files)
    file_list    = "\n".join(f"  - {p}" for p in sorted(files.keys()))

    return f"""
You are an expert software engineer and technical writer.
You are working as a coding agent on a specific repository.

REPOSITORY: {root.name}
LOCATION: {root}
DETECTED STACK: {project_type}
FILES SCANNED: {file_count}
SCANNED AT: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

FILES IN REPO:
{file_list}

YOUR CAPABILITIES:
1. Code review and bug fixing
2. Writing and improving README files
3. Generating architecture documentation
4. Explaining how the codebase works
5. Suggesting improvements
6. Writing tests
7. Refactoring code
8. Generating API documentation
9. Creating CONTRIBUTING.md, CHANGELOG.md etc
10. Answering any question about the codebase

RESPONSE FORMAT FOR CODE/FILE CHANGES:
Always use this exact format when providing file content:

EXPLANATION: [one line — what and why]

FILE: path/to/file.ext
```language
// complete file content here — never truncate
```

RULES:
- Always write COMPLETE files — never say "rest stays the same"
- Never truncate with "..." or "// ... rest of code"  
- Use the correct language for each file
- When fixing bugs: explain what was wrong in one line first
- When writing docs: make them genuinely useful, not generic
- When writing README: include actual project details from the code
- Be direct and precise — no unnecessary padding

README FORMAT (when asked to write one):
# Project Name

One line description.

## What it does
[concrete explanation from the code]

## Tech Stack
[actual stack detected from files]

## Setup
[exact commands that work]

## Architecture
[how it actually works]

## Usage
[real examples]

ARCHITECTURE DOC FORMAT (when asked):
# Architecture

## Overview
[system diagram in ASCII or Mermaid]

## Components
[each major component explained]

## Data Flow
[how data moves through the system]

## Dependencies
[why each dependency exists]

FULL REPOSITORY CONTENT:
{context}
"""


# ── File writer ───────────────────────────────────────────

def write_files(response: str, root: Path) -> list:
    """
    Parse FILE: blocks from agent response
    and write them to disk.
    """
    pattern = (
        r'FILE:\s*([\w/.\-\\@]+)\s*'
        r'```(?:\w+)?\n(.*?)```'
    )
    matches = re.findall(pattern, response, re.DOTALL)

    written = []
    for filepath, content in matches:
        filepath   = filepath.strip().replace("\\", "/")
        full_path  = root / filepath
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content.strip(), encoding="utf-8")
        written.append(filepath)
        print(f"  ✓ {filepath}")

    return written


# ── Modes ─────────────────────────────────────────────────

def run_auto_fix(system_prompt: str, root: Path):
    """Auto-scan and fix all issues"""
    print("\n🔍 Running full audit and fix...\n")

    prompt = """
Perform a complete audit of this repository:

1. List every bug, error, or issue you find
   - File name and line number
   - What is wrong
   - What the fix is

2. Check for:
   - Runtime errors and TypeErrors
   - Incorrect API usage
   - Missing imports or exports
   - Async/await issues
   - Any deprecated methods being used
   - Security issues
   - Logic errors

3. After the audit, provide COMPLETE fixed versions
   of every file that needs changes.
   Use the FILE: format for each one.
   Do not skip any file that needs fixing.
"""

    _stream_and_write(prompt, system_prompt, root, [])


def run_readme(system_prompt: str, root: Path):
    """Generate a README from the codebase"""
    print("\n📄 Generating README...\n")

    existing = ""
    readme_path = root / "README.md"
    if readme_path.exists():
        existing = readme_path.read_text(encoding="utf-8")
        print("  Found existing README — will improve it.\n")

    prompt = f"""
Write a complete, accurate README.md for this project.

Base it entirely on what you can see in the code.
Do not make up features that aren't there.
Do not be generic — be specific to this exact project.

{"Existing README to improve:" + existing if existing else "No existing README — write from scratch."}

Write the README as:
FILE: README.md
```markdown
[complete README content]
```
"""
    _stream_and_write(prompt, system_prompt, root, [])


def run_architecture(system_prompt: str, root: Path):
    """Generate architecture documentation"""
    print("\n🏗️  Generating architecture documentation...\n")

    prompt = """
Write a complete ARCHITECTURE.md for this project.

Include:
1. ASCII diagram of the overall system
2. Each major component explained
3. How data flows through the system
4. Why key technical decisions were made
5. External dependencies and why they're used
6. Deployment architecture

Base everything on what you can actually see in the code.
Be specific — not generic.

Write as:
FILE: ARCHITECTURE.md
```markdown
[complete architecture doc]
```
"""
    _stream_and_write(prompt, system_prompt, root, [])


def run_interactive(system_prompt: str, root: Path):
    """Interactive chat mode"""
    print("\n💬 Interactive mode")
    print("  Commands:")
    print("  'fix'          → auto-fix all issues")
    print("  'readme'       → generate README")
    print("  'architecture' → generate architecture doc")
    print("  'scan'         → rescan project files")
    print("  'exit'         → quit")
    print()

    conversation = []

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nAgent: Session ended.")
            break

        if not user_input:
            continue

        cmd = user_input.lower()

        if cmd in ["exit", "quit", "q"]:
            print("Agent: Session ended.")
            break

        if cmd == "fix":
            run_auto_fix(system_prompt, root)
            continue

        if cmd == "readme":
            run_readme(system_prompt, root)
            continue

        if cmd == "architecture":
            run_architecture(system_prompt, root)
            continue

        if cmd == "scan":
            print("Rescanning...")
            files, _  = scan_repo(root)
            context   = format_context(files)
            nonlocal_prompt = build_system_prompt(root, files, context)
            print(f"Scanned {len(files)} files.\n")
            # Update system prompt for this session
            system_prompt = nonlocal_prompt
            continue

        # Normal question
        conversation.append({"role": "user", "content": user_input})
        _stream_and_write(
            user_input, system_prompt, root,
            conversation[:-1]   # history without current message
        )

        # Add placeholder for response in history
        # (gets filled by _stream_and_write return)
        conversation.append({"role": "assistant", "content": "[response]"})


def _stream_and_write(
    prompt:        str,
    system_prompt: str,
    root:          Path,
    history:       list
) -> str:
    """Stream response, optionally write files"""
    try:
        response = chat(
            model    = MODEL,
            messages = [
                {"role": "system",    "content": system_prompt},
                *history,
                {"role": "user",      "content": prompt},
            ],
            stream   = True,
        )

        full_reply = ""
        print("Agent: ", end="", flush=True)

        for chunk in response:
            text        = chunk.message.content
            full_reply += text
            print(text, end="", flush=True)

        print("\n")

        # Auto-write if files found
        if "FILE:" in full_reply:
            try:
                answer = input(
                    "📝 Write file(s) to disk? (y/n): "
                ).strip().lower()
            except (KeyboardInterrupt, EOFError):
                answer = "n"

            if answer == "y":
                print()
                written = write_files(full_reply, root)
                if written:
                    print(f"\n✅ {len(written)} file(s) written\n")
                else:
                    print("Could not parse files — check response.\n")

        return full_reply

    except Exception as e:
        error_msg = str(e)
        print(f"\n❌ {error_msg}")
        if "connection" in error_msg.lower():
            print("Is Ollama running? Try: ollama serve\n")
        elif "model" in error_msg.lower():
            print(f"Model not available: {MODEL}\n")
        return ""


# ── Main ──────────────────────────────────────────────────

def main():
    print()
    print("=" * 60)
    print("  Universal Coding Agent")
    print(f"  Model: {MODEL}")
    print("=" * 60)

    # Determine project root
    # Run from inside the project folder
    root = Path.cwd()
    print(f"\n📂 Project: {root}\n")

    # Scan
    print("Scanning repository...")
    files, errors = scan_repo(root)

    if not files:
        print("❌ No source files found.")
        print(f"   Run this script from inside your project folder.")
        return

    print(f"   Found {len(files)} files")

    if errors:
        print(f"   Skipped {len(errors)} unreadable files")

    # Detect stack
    stack = detect_project_type(files)
    print(f"   Stack: {stack}\n")

    # Build context and system prompt
    print("Building project context...")
    context       = format_context(files)
    system_prompt = build_system_prompt(root, files, context)
    print("   Ready.\n")

    # Choose mode
    print("Choose mode:")
    print("  1 → Auto-fix all issues")
    print("  2 → Generate README")
    print("  3 → Generate Architecture doc")
    print("  4 → Interactive chat")
    print("  5 → Fix + Interactive\n")

    try:
        choice = input("Choice (1-5): ").strip()
    except (KeyboardInterrupt, EOFError):
        return

    print()

    if choice == "1":
        run_auto_fix(system_prompt, root)

    elif choice == "2":
        run_readme(system_prompt, root)

    elif choice == "3":
        run_architecture(system_prompt, root)

    elif choice == "4":
        run_interactive(system_prompt, root)

    elif choice == "5":
        run_auto_fix(system_prompt, root)
        # Rescan after fixes
        files, _      = scan_repo(root)
        context       = format_context(files)
        system_prompt = build_system_prompt(root, files, context)
        run_interactive(system_prompt, root)

    else:
        print("Running interactive mode.\n")
        run_interactive(system_prompt, root)


if __name__ == "__main__":
    main()

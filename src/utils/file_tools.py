import os
import json
from datetime import datetime
from rich import print as rprint

OUTPUT_DIR = "output"


def write_file(filename: str, content: str, subfolder: str = "") -> str:
    """
    Write a file to the output directory.
    Creates subfolders automatically for project organisation.
    """
    if subfolder:
        target_dir = os.path.join(OUTPUT_DIR, subfolder)
    else:
        target_dir = OUTPUT_DIR

    os.makedirs(target_dir, exist_ok=True)
    filepath = os.path.join(target_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    rprint(f"[green]Created:[/green] {filepath}")
    return filepath


def read_file(filepath: str) -> str:
    """Read any file and return its contents"""
    if not os.path.exists(filepath):
        return f"File not found: {filepath}"

    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def list_output_files() -> list:
    """List all files Lynn has built"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    result = []

    for root, dirs, files in os.walk(OUTPUT_DIR):
        # skip hidden folders
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for file in files:
            full_path = os.path.join(root, file)
            rel_path  = os.path.relpath(full_path, OUTPUT_DIR)
            result.append(rel_path)

    return result if result else []


def create_project_structure(project_name: str,files: dict) -> list:
    """
    Create a full project folder with multiple files at once.
    files = {"filename.py": "content", "index.html": "content"}
    """
    clean_name    = project_name.lower().replace(" ", "_")
    project_dir   = os.path.join(OUTPUT_DIR, clean_name)
    created_files = []

    os.makedirs(project_dir, exist_ok=True)

    for filename, content in files.items():
        filepath = os.path.join(project_dir, filename)

        # create subdirectories if filename has path
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        created_files.append(filepath)
        rprint(f"[green]Created:[/green] {filepath}")

    return created_files


def get_file_summary() -> dict:
    """Summary of everything in the output folder"""
    files    = list_output_files()
    by_type  = {}

    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if ext not in by_type:
            by_type[ext] = []
        by_type[ext].append(f)

    return {
        "total_files": len(files),
        "by_type":     by_type,
        "files":       files
    }


def read_knowledge_base() -> str:
    """
    Read all markdown files from the knowledge base.
    Lynn reads this before every session.
    """
    kb_dir   = "data/knowledge_base"
    content  = []

    if not os.path.exists(kb_dir):
        return ""

    for filename in os.listdir(kb_dir):
        if filename.endswith(".md"):
            filepath = os.path.join(kb_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                content.append(f.read())

    return "\n\n---\n\n".join(content)
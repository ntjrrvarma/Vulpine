import ollama
import yaml
import re
import os
from src.utils.logger import setup_logger, log_model_call, log_build
from src.utils.file_tools import write_file, create_project_structure
import time

logger = setup_logger("lynn")


class Executor:
    """
    Lynn's execution engine.
    Takes a plan and makes it real.
    Writes code, creates files, builds projects.
    """

    def __init__(self,
                 model_config_path: str = "config/model_config.yaml"):
        with open(model_config_path) as f:
            config = yaml.safe_load(f)
        self.model = config["routing"]["code"]

    def build_file(self, filename: str, description: str,
                   full_request: str, plan_steps: list,
                   tech_stack: list) -> str:
        """
        Build a single file from a description.
        Returns the generated code as a string.
        """
        ext      = os.path.splitext(filename)[1].lower()
        language = self._detect_language(ext)

        prompt = f"""
You are Lynn, an expert {language} developer.
Write complete, production-ready code for this file.

FILE: {filename}
PURPOSE: {description}
PROJECT CONTEXT: {full_request}
TECH STACK: {', '.join(tech_stack) if tech_stack else 'not specified'}
BUILD PLAN:
{chr(10).join(f'- {step}' for step in plan_steps)}

RULES:
- Write complete working code — no placeholders
- Add a comment at the top explaining what the file does
- Add inline comments for complex logic
- Follow best practices for {language}
- Do not include any explanation outside the code
- Return ONLY the raw code

Write the complete {filename} now:"""

        try:
            start    = time.time()
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            duration = (time.time() - start) * 1000

            code = response["message"]["content"].strip()
            code = self._clean_code(code)

            log_model_call(logger, self.model,
                           f"build:{filename}", duration)
            return code

        except Exception as e:
            logger.error(f"Build failed for {filename}: {e}")
            return f"# Error building {filename}\n# {str(e)}"

    def build_project(self, plan: dict,
                      original_request: str) -> dict:
        """
        Build all files in a plan.
        Returns dict of filename → filepath for created files.
        """
        files_to_create = plan.get("files_to_create", [])
        created         = {}

        if not files_to_create:
            return created

        # single file — save directly to output
        if len(files_to_create) == 1:
            f        = files_to_create[0]
            code     = self.build_file(
                f["filename"],
                f["description"],
                original_request,
                plan.get("steps", []),
                plan.get("tech_stack", [])
            )
            filepath = write_file(f["filename"], code)
            created[f["filename"]] = filepath
            log_build(logger, f["filename"], f["description"])

        # multiple files — create project folder
        else:
            project_name = self._derive_project_name(
                original_request
            )
            file_contents = {}

            for f in files_to_create:
                code = self.build_file(
                    f["filename"],
                    f["description"],
                    original_request,
                    plan.get("steps", []),
                    plan.get("tech_stack", [])
                )
                file_contents[f["filename"]] = code
                log_build(logger, f["filename"], f["description"])

            paths = create_project_structure(
                project_name, file_contents
            )
            for path in paths:
                filename = os.path.basename(path)
                created[filename] = path

        return created

    def answer_question(self, question: str,
                        past_context: str,
                        knowledge: str) -> str:
        """
        Answer a question without building anything.
        Uses conversation model.
        """
        prompt = f"""
You are Lynn, an intelligent assistant and full stack developer.

KNOWLEDGE BASE:
{knowledge if knowledge else "No knowledge base loaded."}

PAST CONTEXT:
{past_context if past_context else "No past context."}

QUESTION: {question}

Answer clearly and directly.
If it involves code — show a clean example.
Do not offer menu options or numbered choices.
End with one clear thought or one direct question.
"""

        try:
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            return response["message"]["content"].strip()
        except Exception as e:
            logger.error(f"Answer failed: {e}")
            return "Hit a snag — give me a moment and try again."

    def _clean_code(self, code: str) -> str:
        """Strip markdown fences from code output"""
        code = re.sub(
            r"^```[\w]*\n?|```$", "", code, flags=re.MULTILINE
        )
        return code.strip()

    def _detect_language(self, ext: str) -> str:
        """Map file extension to language name"""
        mapping = {
            ".py":   "Python",
            ".js":   "JavaScript",
            ".jsx":  "React/JSX",
            ".ts":   "TypeScript",
            ".tsx":  "TypeScript React",
            ".html": "HTML",
            ".css":  "CSS",
            ".json": "JSON",
            ".yaml": "YAML",
            ".md":   "Markdown",
            ".sql":  "SQL",
        }
        return mapping.get(ext, "code")

    def _derive_project_name(self, request: str) -> str:
        """Clean project name from request text"""
        words    = request.lower().split()
        stopwords = {
            "build", "create", "make", "a", "an", "the",
            "me", "for", "with", "using", "that", "can",
            "you", "please", "i", "need", "want"
        }
        filtered = [
            w for w in words
            if w not in stopwords
            and w.isalpha()
        ]
        name = "_".join(filtered[:4])
        return name if name else "lynn_project"

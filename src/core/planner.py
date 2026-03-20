import ollama
import yaml
import json
import re
from src.utils.logger import setup_logger, log_model_call
import time

logger = setup_logger("lynn")


class Planner:
    """
    Lynn's planning engine.
    For complex builds — breaks the work into
    a structured plan before touching code.
    Confirms with the user before executing.
    """

    def __init__(self,
                 model_config_path: str = "config/model_config.yaml"):
        with open(model_config_path) as f:
            config = yaml.safe_load(f)
        self.model = config["primary_model"]

    def make_plan(self, request: str,
                  past_context: str = "") -> dict:
        """
        Create a structured build plan for a request.
        Returns a dict with steps and files to create.
        """
        prompt = f"""
You are Lynn, a full stack developer and intelligent assistant.
Create a structured plan for this request.

PAST CONTEXT:
{past_context if past_context else "No past context."}

REQUEST:
{request}

Return a JSON object in this exact structure:
{{
  "understood": "one sentence — what you understood",
  "approach": "brief description of your technical approach",
  "tech_stack": ["technology1", "technology2"],
  "steps": [
    "step 1 description",
    "step 2 description"
  ],
  "files_to_create": [
    {{
      "filename": "exact_filename.ext",
      "description": "what this file does",
      "type": "frontend or backend or config or other"
    }}
  ],
  "estimated_complexity": "simple or moderate or complex",
  "questions": []
}}

Return ONLY the JSON. No markdown. No explanation."""

        try:
            start    = time.time()
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            duration = (time.time() - start) * 1000

            content = response["message"]["content"].strip()
            # strip markdown fences if present
            content = re.sub(r"```json|```", "", content).strip()

            plan = json.loads(content)
            log_model_call(logger, self.model, "plan", duration)
            return plan

        except json.JSONDecodeError:
            logger.warning("Planner returned invalid JSON — using fallback")
            return {
                "understood":           request,
                "approach":             "direct execution",
                "tech_stack":           [],
                "steps":                ["Execute the request directly"],
                "files_to_create":      [],
                "estimated_complexity": "simple",
                "questions":            []
            }
        except Exception as e:
            logger.error(f"Planning failed: {e}")
            return {
                "understood":           request,
                "approach":             "direct execution",
                "tech_stack":           [],
                "steps":                ["Execute the request directly"],
                "files_to_create":      [],
                "estimated_complexity": "simple",
                "questions":            []
            }

    def format_plan_for_display(self, plan: dict) -> str:
        """Format a plan nicely for showing to the user"""
        lines = []

        lines.append(f"**Understood:** {plan.get('understood', '')}")

        if plan.get("approach"):
            lines.append(f"**Approach:** {plan['approach']}")

        if plan.get("tech_stack"):
            stack = ", ".join(plan["tech_stack"])
            lines.append(f"**Stack:** {stack}")

        if plan.get("steps"):
            lines.append("\n**Plan:**")
            for i, step in enumerate(plan["steps"], 1):
                lines.append(f"{i}. {step}")

        if plan.get("files_to_create"):
            lines.append("\n**Files to create:**")
            for f in plan["files_to_create"]:
                lines.append(
                    f"- `{f['filename']}` — {f['description']}"
                )

        complexity = plan.get("estimated_complexity", "")
        if complexity:
            lines.append(f"\n**Complexity:** {complexity}")

        return "\n".join(lines)
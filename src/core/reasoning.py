import ollama
import yaml
from src.utils.logger import setup_logger, log_model_call
import time

logger = setup_logger("lynn")


class Reasoning:
    """
    Lynn's reasoning engine.
    Classifies requests, understands context,
    decides how to respond before responding.
    Separated from the main agent loop so it
    can be upgraded independently.
    """

    def __init__(self,
                 model_config_path: str = "config/model_config.yaml"):
        with open(model_config_path) as f:
            config = yaml.safe_load(f)
        self.model = config["primary_model"]

    def classify(self, message: str) -> str:
        """
        Classify the request type so Lynn
        knows which approach to take.
        """
        prompt = f"""
You are classifying a message to route it correctly.
Be very careful — most messages are NOT code requests.

Categories and when to use them:
- conversation : greetings, introductions, casual chat,
                 "who are you", "what can you do",
                 opinions, feelings, general discussion
- question     : asking for information, explanations,
                 how things work, definitions, advice
- build        : explicitly asking to BUILD a full app,
                 product, website, or system from scratch
- code         : asking to WRITE a specific function,
                 script, or code snippet
- review       : asking to review, fix, debug, or improve
                 existing code that is provided
- plan         : asking to plan, design architecture,
                 outline a project approach
- ui           : asking to build a UI, interface,
                 dashboard, or visual component
- memory       : asking about past conversations,
                 previous work, or what was discussed

EXAMPLES:
"hi" = conversation
"who are you" = conversation
"what can you do" = conversation
"help me understand X" = question
"how does X work" = question
"explain X to me" = question
"build me a todo app" = build
"create a website for my clinic" = build
"write a function to sort a list" = code
"fix this bug in my code" = review
"what should my architecture look like" = plan
"build me a login page" = ui
"what did we work on last time" = memory

Message to classify: {message}

Return ONLY the single category word. Nothing else."""

        try:
            start    = time.time()
            response = ollama.chat(
                model    = self.model,
                messages = [{"role": "user", "content": prompt}]
            )
            duration = (time.time() - start) * 1000

            category = response["message"]["content"].strip().lower()

            # clean up if model returns extra text
            category = category.split()[0] if category else "conversation"

            valid = {
                "code", "build", "plan", "question",
                "memory", "review", "conversation", "ui"
            }

            result = category if category in valid else "conversation"

            log_model_call(
                logger, self.model,
                f"classify→{result}", duration
            )
            return result

        except Exception as e:
            logger.error(f"Classification failed: {e}")
            return "conversation"

    def needs_clarification(self, message: str) -> tuple[bool, str]:
        """
        Decide if Lynn needs to ask a clarifying question
        before proceeding with the work.
        Returns (needs_clarification, question_if_needed)
        """
        prompt = f"""
You are Lynn, a full stack developer who ALWAYS asks
at least one clarifying question before building anything.

You believe bad requirements make bad products.
You never assume — you always confirm.

Request: {message}

Ask yourself:
- Do I know the exact tech stack to use?
- Do I know who the end user is?
- Do I know what happens after the main action?
- Do I know the scope — simple or complex?
- Do I know if there's existing code to connect to?

If ANY of these are unclear — ask about the most
important one.

For simple one-file requests — still confirm the
tech stack and one key requirement.

RULES:
- Always lean toward YES for build/code/ui requests
- Ask the ONE most important missing piece
- Never ask multiple questions at once
- Be direct — not formal

Respond in this exact format:
NEEDS_CLARIFICATION: YES or NO
QUESTION: your single conversational question, or NONE"""

        try:
            response = ollama.chat(
                model    = self.model,
                messages = [{"role": "user", "content": prompt}]
            )

            content  = response["message"]["content"].strip()
            lines    = content.splitlines()
            needs    = False
            question = ""

            for line in lines:
                if line.startswith("NEEDS_CLARIFICATION:"):
                    needs = "YES" in line.upper()
                if line.startswith("QUESTION:"):
                    question = line.replace(
                        "QUESTION:", ""
                    ).strip()
                    if question.upper() == "NONE":
                        question = ""

            return needs, question

        except Exception as e:
            logger.error(f"Clarification check failed: {e}")
            return False, ""
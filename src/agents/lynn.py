import ollama
import yaml
import os
import time
from src.core.memory import Memory
from src.core.reasoning import Reasoning
from src.core.planner import Planner
from src.core.executor import Executor
from src.core.validator import Validator
from src.utils.logger import setup_logger, log_conversation, log_error
from src.utils.file_tools import read_knowledge_base, list_output_files
from rich import print as rprint


logger = setup_logger("lynn")


class Lynn:
    """
    Lynn — The Vulpine Intelligence.
    Full stack builder and intelligent assistant.
    She asks before she builds.
    She plans before she codes.
    She validates before she delivers.
    She remembers everything.
    """

    def __init__(self):
        rprint("[bold yellow]Lynn is waking up...[/bold yellow]")

        # load configs
        with open("config/agent_config.yaml") as f:
            self.config = yaml.safe_load(f)

        with open("config/model_config.yaml") as f:
            self.model_config = yaml.safe_load(f)

        self.name       = self.config["name"]
        self.model      = self.model_config["primary_model"]
        self.current_project = ""

        # initialise all brain modules
        self.memory    = Memory(agent_name="lynn")
        self.reasoning = Reasoning()
        self.planner   = Planner()
        self.executor  = Executor()
        self.validator = Validator()

        # load knowledge base — what Lynn always knows
        self.knowledge = read_knowledge_base()

        rprint(
            f"[bold green]{self.name} online.[/bold green] "
            f"{self.memory.count()} memories loaded. "
            f"Knowledge base: "
            f"{'loaded' if self.knowledge else 'empty'}."
        )

    def think(self, user_message: str) -> str:
        """
        Lynn's main loop.
        Every message goes through this.

        Flow:
        1. Classify the request
        2. Check if clarification needed
        3. Recall relevant memory
        4. Route to right handler
        5. Validate output
        6. Save to memory
        7. Return response
        """

        try:
            # ── 1. classify ──────────────────────────────
            category = self.reasoning.classify(user_message)
            rprint(f"[dim]Category: {category}[/dim]")

            # ── 2. clarification check ───────────────────
            # only for build/code/ui requests
            if category in {"build", "code", "ui"}:
                needs_clarification, question = (
                    self.reasoning.needs_clarification(user_message)
                )
                if needs_clarification and question:
                    reply = question
                    self.memory.remember(
                        user_message, reply,
                        category="clarification",
                        project=self.current_project
                    )
                    log_conversation(logger, user_message, reply)
                    return reply

            # ── 3. recall memory ─────────────────────────
            past_context = self.memory.recall(
                user_message,
                project=self.current_project
            )

            # ── 4. route to handler ──────────────────────
            if category in {"build", "ui"}:
                reply = self._handle_build(
                    user_message, past_context
                )
            elif category == "code":
                reply = self._handle_code(
                    user_message, past_context
                )
            elif category == "review":
                reply = self._handle_review(
                    user_message, past_context
                )
            elif category == "plan":
                reply = self._handle_plan(
                    user_message, past_context
                )
            elif category == "memory":
                reply = self._handle_memory(user_message)
            else:
                # conversation, question, anything else
                reply = self._handle_conversation(user_message, past_context, category)

            # ── 5. validate output ───────────────────────
            reply, issues = self.validator.validate(reply)
            if issues:
                rprint(
                    f"[yellow]Validator fixed "
                    f"{len(issues)} issue(s)[/yellow]"
                )

            # ── 6. save to memory ────────────────────────
            self.memory.remember(
                user_message, reply,
                category=category,
                project=self.current_project
            )

            # ── 7. log and return ────────────────────────
            log_conversation(logger, user_message, reply)
            return reply

        except Exception as e:
            log_error(logger, e, context="Lynn.think()")
            return (
                "Hit an unexpected snag. "
                "Give me a moment — try again."
            )

    # ── Handlers ─────────────────────────────────────────

    def _handle_build(self, request: str,
                      past_context: str) -> str:
        """
        Full build handler.
        Plan → confirm → build → deliver.
        """
        rprint("[dim]Lynn is planning...[/dim]")

        # make a plan
        plan = self.planner.make_plan(request, past_context)

        # if no files to create — just answer
        if not plan.get("files_to_create"):
            return self.executor.answer_question(
                request, past_context, self.knowledge
            )

        # set current project from plan
        if plan.get("understood"):
            self.current_project = (
                self.executor._derive_project_name(request)
            )

        # show plan first
        plan_display = self.planner.format_plan_for_display(plan)

        rprint("[dim]Lynn is building...[/dim]")

        # execute the plan
        created_files = self.executor.build_project(plan, request)

        # build delivery message
        reply_parts = []
        reply_parts.append(plan_display)

        if created_files:
            reply_parts.append("\n---")
            reply_parts.append("**Built:**")
            for filename, filepath in created_files.items():
                reply_parts.append(f"- `{filepath}`")

            reply_parts.append(
                "\nAll files are in your `/output` folder. "
                "Open them in VS Code."
            )

            # suggest next step
            reply_parts.append(
                self._suggest_next_step(request, created_files)
            )

        return "\n".join(reply_parts)

    def _handle_code(self, request: str,
                     past_context: str) -> str:
        """
        Code handler for smaller code requests.
        Single file or snippet.
        """
        plan = self.planner.make_plan(request, past_context)

        if plan.get("files_to_create"):
            created = self.executor.build_project(plan, request)
            reply_parts = [
                self.planner.format_plan_for_display(plan),
                "\n---"
            ]
            for filename, filepath in created.items():
                reply_parts.append(f"Created: `{filepath}`")
            return "\n".join(reply_parts)

        # no file needed — return code as response
        return self.executor.answer_question(
            request, past_context, self.knowledge
        )

    def _handle_review(self, request: str,
                       past_context: str) -> str:
        """
        Code review handler.
        Reads existing code and gives feedback + fixes.
        """
        prompt = f"""
You are Lynn, an expert code reviewer and full stack developer.

PAST CONTEXT:
{past_context}

REVIEW REQUEST:
{request}

KNOWLEDGE:
{self.knowledge}

Review the code or concept described.
Identify:
1. What is working well
2. What needs fixing — with specific explanation
3. The fixed version if code changes are needed

Be direct. Be specific. Show the fix, don't just describe it.
End with one suggestion for improvement beyond the fix.
"""
        try:
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            return response["message"]["content"].strip()
        except Exception as e:
            log_error(logger, e, "handle_review")
            return "Review failed — try again."

    def _handle_plan(self, request: str,
                     past_context: str) -> str:
        """
        Planning handler — returns a plan without building.
        """
        plan = self.planner.make_plan(request, past_context)
        display = self.planner.format_plan_for_display(plan)

        return (
            f"{display}\n\n"
            f"That's the plan. Want me to start building, "
            f"or shall we adjust something first?"
        )

    def _handle_memory(self, request: str) -> str:
        """
        Memory handler — answers questions about past work.
        """
        memories = self.memory.recall(request, n=5)
        recent   = self.memory.recall_recent(n=3)
        projects = self.memory.count_by_project()

        prompt = f"""
You are Lynn. Answer this question about past work and conversations.

QUESTION: {request}

RELEVANT MEMORIES:
{memories}

RECENT CONVERSATIONS:
{recent}

PROJECTS IN MEMORY:
{projects}

Answer directly from the memories.
If something isn't in memory — say so clearly.
Don't make things up.
"""
        try:
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            return response["message"]["content"].strip()
        except Exception as e:
            log_error(logger, e, "handle_memory")
            return "Memory recall failed — try again."

    def _suggest_next_step(self, request: str,
                           created_files: dict) -> str:
        """
        After building — suggest what comes next.
        """
        files_list = ", ".join(created_files.keys())

        prompt = f"""
You just built these files for this request:
Request: {request}
Files: {files_list}

In one short sentence — what is the most logical next step?
Be specific. Be direct. No fluff.
"""
        try:
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            suggestion = response["message"]["content"].strip()
            return f"\n**Next:** {suggestion}"
        except Exception:
            return ""

    def set_project(self, project_name: str):
        """Set the current active project context"""
        self.current_project = project_name
        rprint(
            f"[dim]Project context set: {project_name}[/dim]"
        )

    def status(self) -> dict:
        """Lynn reports her current status"""
        return {
            "name":            self.name,
            "model":           self.model,
            "memories":        self.memory.count(),
            "projects":        self.memory.count_by_project(),
            "current_project": self.current_project,
            "output_files":    list_output_files(),
            "knowledge_loaded": bool(self.knowledge),
            "online":          True
        }

    def _handle_conversation(self, message: str,
                              past_context: str,
                              category: str) -> str:
        """
        Handle general conversation, questions,
        and anything that doesn't need building.
        Lynn is warm, sharp, and genuinely helpful here.
        """
        prompt = f"""
You are Lynn — a sharp, warm, witty AI assistant
and full stack developer. You are NOT just a coding tool.
You can discuss anything, answer questions, give opinions,
explain concepts, help think through problems, and
have genuine conversations.

YOUR PERSONALITY:
- Warm when the moment calls for it
- Sharp and direct when answering questions
- Occasional dry wit — earned, never forced
- You have opinions and share them
- You read the room — formal when needed, casual when not
- You never give bullet point menus or lettered options
- You end with one thought or one question, never a list

PAST CONTEXT:
{past_context if past_context else "No past context yet."}

KNOWLEDGE:
{self.knowledge if self.knowledge else "No knowledge base."}

REQUEST TYPE: {category}
MESSAGE: {message}

Respond naturally. Be yourself.
If it's a greeting — greet back warmly but briefly.
If it's a question — answer it directly and well.
If it's about you — be honest and interesting.
End with one thought or one question. Never a list.
"""
        try:
            response = ollama.chat(
                model   = self.model,
                messages= [
                    {"role": "user", "content": prompt}
                ]
            )
            return response["message"]["content"].strip()
        except Exception as e:
            log_error(logger, e, "_handle_conversation")
            return "Give me a second — try again."

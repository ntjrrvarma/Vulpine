import re
from src.utils.logger import setup_logger

logger = setup_logger("lynn")


class Validator:
    """
    Lynn's output validator.
    Checks every response before it reaches the user.
    Catches off-persona behaviour, menu options,
    hallucination signals, and empty responses.
    """

    BANNED_PHRASES = [
        "please specify",
        "how may i assist",
        "how can i help you today",
        "as an ai",
        "i cannot",
        "i am unable to",
        "next step:",
        "step 1:",
        "step 2:",
        "step 3:",
        "i'm sorry",
        "i am sorry",
        "could you please provide",
        "could you please",
        "more details or context",
        "i don't have any project",
        "i apologize",
    ]

    UNCERTAIN_PHRASES = [
        "i think",
        "i believe",
        "i'm not sure",
        "i am not sure",
        "probably",
        "maybe",
        "i guess",
        "not certain",
    ]

    def validate(self, reply: str) -> tuple[str, list]:
        """
        Validate Lynn's response.
        Returns (cleaned_reply, list_of_issues_found)
        """
        issues  = []
        cleaned = reply

        # check for empty response
        if not reply or len(reply.strip()) < 10:
            issues.append("response too short or empty")
            return "I need a moment — let me try that again.", issues

        # check for banned phrases
        reply_lower = reply.lower()
        for phrase in self.BANNED_PHRASES:
            if phrase in reply_lower:
                issues.append(f"banned phrase detected: '{phrase}'")
                cleaned = self._remove_banned_lines(cleaned, phrase)

        # check for menu style options
        if re.search(r"\b[abcd]\)", reply_lower):
            issues.append("menu style options detected")
            cleaned = self._remove_menu_lines(cleaned)

        # check for numbered menu options
        if re.search(r"^\s*[1-9]\.\s", reply, re.MULTILINE):
            # numbered lists in code blocks are fine
            # only flag if it looks like a menu not a list
            if self._looks_like_menu(reply):
                issues.append("numbered menu detected")

        # flag uncertainty but don't remove — just note it
        for phrase in self.UNCERTAIN_PHRASES:
            if phrase in reply_lower:
                issues.append(f"uncertainty signal: '{phrase}'")
                break

        if issues:
            logger.warning(
                f"Validator caught {len(issues)} issues: "
                f"{'; '.join(issues)}"
            )

        return cleaned.strip(), issues

    def _remove_banned_lines(self, text: str,
                              phrase: str) -> str:
        """Remove lines containing banned phrases"""
        lines = text.splitlines()
        cleaned = [
            line for line in lines
            if phrase not in line.lower()
        ]
        return "\n".join(cleaned)

    def _remove_menu_lines(self, text: str) -> str:
        """Remove lettered menu option lines"""
        lines = text.splitlines()
        cleaned = [
            line for line in lines
            if not re.match(r"^\s*[abcdABCD]\)", line.strip())
        ]
        return "\n".join(cleaned)

    def _looks_like_menu(self, text: str) -> bool:
        """
        Distinguish between a numbered list (bad)
        and numbered code comments (fine).
        """
        menu_lines = re.findall(
            r"^\s*[1-9]\.\s+\w", text, re.MULTILINE
        )
        # if 3 or more numbered items outside code blocks
        # it's probably a menu
        code_blocks = re.findall(r"```.*?```", text, re.DOTALL)
        code_content = "\n".join(code_blocks)

        menu_outside_code = [
            line for line in menu_lines
            if line.strip() not in code_content
        ]

        return len(menu_outside_code) >= 3
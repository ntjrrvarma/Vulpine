import logging
import os
from datetime import datetime
from rich.logging import RichHandler
from rich import print as rprint


LOG_DIR = "data/logs"


def setup_logger(name: str = "lynn") -> logging.Logger:
    os.makedirs(LOG_DIR, exist_ok=True)

    today = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(LOG_DIR, f"{name}_{today}.txt")

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # avoid duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    # file handler — saves everything to daily log file
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_format = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(file_format)

    # console handler — only warnings and above in terminal
    console_handler = RichHandler(
        level=logging.WARNING,
        show_time=False,
        show_path=False
    )

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def log_conversation(logger: logging.Logger,user_msg: str,lynn_reply: str):
    logger.info(f"USER: {user_msg}")
    logger.info(f"LYNN: {lynn_reply[:200]}...")


def log_build(logger: logging.Logger, filename: str,description: str):
    logger.info(f"BUILD: {filename} — {description}")
    rprint(f"[green]Lynn built:[/green] {filename}")


def log_error(logger: logging.Logger, error: Exception, context: str = ""):
    logger.error(f"ERROR in {context}: {str(error)}", exc_info=True)
    rprint(f"[red]Error:[/red] {context} — {str(error)}")


def log_memory(logger: logging.Logger, action: str, detail: str):
    logger.info(f"MEMORY [{action.upper()}]: {detail}")


def log_model_call(logger: logging.Logger,model: str,category: str, duration_ms: float):
    logger.info(
        f"MODEL CALL: {model} | "
        f"category={category} | "
        f"duration={duration_ms:.0f}ms"
    )
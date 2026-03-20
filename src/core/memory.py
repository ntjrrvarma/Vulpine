import chromadb
from chromadb.utils import embedding_functions
import uuid
from datetime import datetime
from src.utils.logger import setup_logger, log_memory

logger = setup_logger("lynn")


class Memory:
    """
    Lynn's memory system.
    Stores every conversation, every decision,
    every project detail permanently.
    Built on ChromaDB — persists to disk.
    Grows without limit.
    """

    def __init__(self, agent_name: str = "lynn"):
        self.client = chromadb.PersistentClient(
            path="data/memory"
        )
        self.ef = embedding_functions.DefaultEmbeddingFunction()

        self.collection = self.client.get_or_create_collection(
            name=agent_name.lower().replace(" ", "_"),
            embedding_function=self.ef
        )

        log_memory(logger, "init",f"{self.count()} memories loaded")

    def remember(self, user_msg: str, lynn_reply: str,category: str = "general",project: str = ""):
        """Save a conversation turn permanently"""
        metadata = {
            "timestamp": datetime.now().isoformat(),
            "category":  category,
            "project":   project,
            "preview":   user_msg[:100]
        }

        self.collection.add(
            documents=[
                f"User: {user_msg}\nLynn: {lynn_reply}"
            ],
            metadatas=[metadata],
            ids=[str(uuid.uuid4())]
        )

        log_memory(logger, "save",f"category={category} project={project}")

    def recall(self, query: str, n: int = 4,project: str = "") -> str:
        """
        Find most relevant past conversations.
        Optionally filter by project name.
        """
        total = self.count()
        if total == 0:
            return "No memories yet. This is the beginning."

        # build query filter if project specified
        where = {"project": project} if project else None

        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=min(n, total),
                where=where
            )
        except Exception:
            # fallback without filter if filter fails
            results = self.collection.query(
                query_texts=[query],
                n_results=min(n, total)
            )

        if not results["documents"][0]:
            return "Nothing relevant found in memory."

        memories = []
        for doc, meta in zip(
            results["documents"][0],
            results["metadatas"][0]
        ):
            date = meta["timestamp"][:16].replace("T", " at ")
            proj = f" [{meta['project']}]" if meta.get("project") else ""
            memories.append(f"[{date}]{proj}\n{doc}")

        log_memory(logger, "recall",f"query='{query[:50]}' results={len(memories)}")

        return "\n\n---\n\n".join(memories)

    def recall_recent(self, n: int = 3) -> str:
        """Pull most recent memories regardless of topic"""
        total = self.count()
        if total == 0:
            return "No memories yet."

        results = self.collection.query(
            query_texts=["recent conversation"],
            n_results=min(n, total)
        )

        if not results["documents"][0]:
            return "Nothing recent found."

        memories = []
        for doc, meta in zip(
            results["documents"][0],
            results["metadatas"][0]
        ):
            date = meta["timestamp"][:16].replace("T", " at ")
            memories.append(f"[{date}]\n{doc}")

        return "\n\n---\n\n".join(memories)

    def count(self) -> int:
        return self.collection.count()

    def count_by_project(self) -> dict:
        """How many memories per project"""
        total = self.count()
        if total == 0:
            return {}

        results = self.collection.get()
        projects = {}

        for meta in results["metadatas"]:
            proj = meta.get("project", "general")
            projects[proj] = projects.get(proj, 0) + 1

        return projects
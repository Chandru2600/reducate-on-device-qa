"""Central configuration for the on-device document Q&A assistant.

All paths, model parameters, and retrieval defaults live here so both the
Streamlit UI and the evaluation scripts stay strictly reproducible.
"""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
MODELS_DIR = ROOT_DIR / "models"
INDEX_DIR = DATA_DIR / "index"
EVAL_DIR = ROOT_DIR / "evaluation"

# Primary document (official public PDF >= 40 pages)
PDF_FILENAME = "B.Tech-AI-Curriculum-AY-2024-28.pdf"
PDF_PATH = DATA_DIR / PDF_FILENAME
METADATA_PATH = DATA_DIR / "document_metadata.json"

# Local open-source LLM (< 4B parameters, Apache 2.0)
LLM_MODEL_FILENAME = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
LLM_MODEL_PATH = MODELS_DIR / LLM_MODEL_FILENAME
LLM_MODEL_NAME = "Qwen2.5-1.5B-Instruct (Q4_K_M GGUF)"
LLM_REPO_ID = "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
LLM_PARAMS = "1.54B (1.31B non-embedding)"
LLM_LICENSE = "Apache 2.0"

# Local embedding model (runs fully locally once downloaded)
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Runtime settings for CPU-friendly local execution
LLM_N_CTX = 4096
LLM_N_THREADS = 4
LLM_TEMPERATURE = 0.1
LLM_MAX_TOKENS = 320

# Default (baseline) retrieval settings
DEFAULT_CHUNK_SIZE = 700        # characters
DEFAULT_CHUNK_OVERLAP = 120     # characters
DEFAULT_TOP_K = 4
DEFAULT_RETRIEVAL_MODE = "dense"  # "dense" or "hybrid"
MIN_SIMILARITY_SCORE = 0.25     # weak-evidence threshold for abstention

# Standard abstention message required by assignment
ABSTENTION_MESSAGE = (
    "I could not find this in the document. The retrieved passages do not "
    "contain enough evidence to answer this question reliably."
)

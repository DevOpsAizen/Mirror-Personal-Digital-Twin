import os
from pathlib import Path
import logging
import sys
import json
import threading
from services.llmClass import NVIDIA_MODEL, NVIDIA_URL, PROVIDERS, DEFAULT_MODELS

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logging.getLogger("AsyncWebsocketHandler").setLevel(logging.ERROR)
logger = logging.getLogger("Main")

# BASE_DIR for immutable core information and DATA_DIR for mutable data
BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = Path(os.getenv('LOCALAPPDATA')) / "2nd Brain"
DATA_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_DATA = {  # setting name: (display name, description, default value, gui object type)
    "sync_directories":        ("Sync Directories",             "A list of folders to sync.", ["Z:\\My Drive", str(DATA_DIR / "Screenshots")]),
    "text_extensions":         ("Text Extensions",              "A list of desired text extensions to sync, chosen out of these valid ones: ['.txt', '.md', '.pdf', '.docx', '.gdoc', '.rtf', '.pptx', '.csv', '.xlsx', '.xls', '.json', '.yaml', '.yml', '.xml', '.ini', '.toml', '.env', '.py', '.js', '.jsx', '.ts', '.tsx', '.html', '.css', '.c', '.cpp', '.h', '.java', '.cs', '.php', '.rb', '.go', '.rs', '.sql', '.sh', '.bat', '.ps1']", [".txt", ".md", ".pdf", ".docx", ".gdoc"]),
    "image_extensions":        ("Image Extensions",             "A list of desired image extensions to sync, chosen out of these valid ones: ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.heic', '.heif', '.tif', '.tiff', '.bmp', '.ico']", [".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".heif", ".tif", ".tiff", ".bmp", ".ico"]),
    "ignored_folders":         ("Ignored Folder Names",         "Items in these folders will not be synced.", ["__pycache__", ".venv", ".vscode", ".tmp.driveupload", ".tmp.drivedownload", ".git"]),
    "skip_hidden_folders":     ("Skip Hidden Folders",          "Whether or not to skip hidden folders (folders that start with a period, e.g. '.git')", True),
    "use_drive":               ("Use Google Drive",             "Whether or not to sync .gdoc files. Requires that credentials.json, from Google Cloud, is in the local AppData Folder.", False),
    "num_results":             ("Maximum Results",              "'Document' and 'Image' results can each show a maximum of this many results.", 50),
    "batch_size":              ("Batch Size",                   "How many files to process at once for EMBED tasks, as well as how many database entries to delete at once.", 16),
    "chunk_size":              ("Chunk Size",                   "Embedding splits text documents into chunks that are each this many tokens.", 256),
    "chunk_overlap":           ("Chunk Overlap",                "How many tokens to share between adjacent chunks.", 16),
    "flush_timeout":           ("Flush Timeout",                "EMBED and DELETE tasks are processed in batches, however, if there are no new tasks after this many seconds, all the remaining tasks will be processed at once.", 5.0),
    "task_timeout":           ("Task Timeout",                 "Maximum time (in seconds) allowed for a task to complete before it is marked as FAILED.", 300),
    "max_workers":             ("Number of Workers",            "How many tasks to process simultaneously. Using more workers is faster but requires more compute. LLM tasks are limited to one worker since they can't be done concurrently.", 6),
    "ocr_backend":             ("OCR Backend",                  "Source for OCR. Only option (right now): 'Windows'.", "Windows"),
    "embed_backend":           ("Embed Backend",                "Source for embedding models. Only option: 'Sentence Transformers' (from Hugging Face).", "Sentence Transformers"),
    "embed_text_model_name":   ("Text Embedder Model Name",     "Good options include: 'BAAI/bge-small-en-v1.5', 'BAAI/bge-large-en-v1.5', and 'BAAI/bge-m3'.", "BAAI/bge-small-en-v1.5"),
    "embed_image_model_name":  ("Image Embedder Model Name.",    "Good options include: 'clip-ViT-B-32', 'clip-ViT-B-16', and 'clip-ViT-L-14'.", "clip-ViT-B-32"),
    "embed_use_cuda":          ("GPU Acceleration",             "Whether or not to use NVIDIA CUDA + GPU for embedding tasks (if available). Provides a considerable speedup.", True),
    "llm_backend": ("API Provider", "Hosted requests include your query, retrieved text, file paths and images.", "NVIDIA NIM"),
    "llm_base_url": ("Base URL", "Use the selected provider's official API endpoint.", NVIDIA_URL),
    "llm_model_name": ("Model ID", "Exact model identifier from the API provider.", NVIDIA_MODEL),
    "aicredits_indexing": ("AICredits Background Indexing", "Set True to send queued documents and images to AICredits for summaries. Uses credits.", False),
    "nvidia_indexing": ("NVIDIA Background Indexing", "Set True to send queued documents and images to NVIDIA for summaries. May incur charges.", False),
    "llm_context_length":      ("Context Length",               "The maximum number of tokens the LLM can process at once. Depends on the LLM backend and model.", 4096),
    "llm_temperature":         ("Temperature",                  "Degree of randomness in LLM responses.", 0.7),
    "llm_system_prompt":       ("System Prompt",                "Basic instructions given to LLM for AI Insights.", "Summarize all of the results and cite your sources."),
    "screenshot_interval":     ("Screenshot Interval",          "While Screen Capture is active, screenshots are taken this many seconds apart.", 15),
    "screenshot_folder":       ("Screenshot Folder",            "If left blank, screenshots are deposited to a 'Screenshots' folder within the local AppData folder.", ""),
    "screenshot_delete_after": ("Screenshot Lifespan",          "Screenshots are deleted from the folder after this many days (while Screen Capture is active).", 14),
}

def load_config(file_path):
    """Loads configuration from a JSON file, creating a default one if missing."""
    
    # 1. Define default settings
    DEFAULT_CONFIG = {}
    for key, value in CONFIG_DATA.items():
        DEFAULT_CONFIG[key] = value[2]

    # 2. Check if file exists
    if not os.path.exists(file_path):
        print(f"Config file not found. Creating default at: {file_path}")
        try:
            with open(file_path, 'w') as config_file:
                json.dump(DEFAULT_CONFIG, config_file, indent=4)
        except OSError as e:
            print(f"Error creating config file: {e}")
            return DEFAULT_CONFIG # Fallback to using defaults in memory

    # 3. Load the file (now guaranteed to exist)
    try:
        with open(file_path, 'r') as config_file:
            saved = json.load(config_file)
            if saved.get("llm_backend") != "NVIDIA NIM":
                saved.setdefault("llm_base_url", PROVIDERS.get(saved.get("llm_backend"), ("",))[0])
            return DEFAULT_CONFIG | saved
    except json.JSONDecodeError:
        print(f"Error: {file_path} is corrupted. Loading defaults.")
        return DEFAULT_CONFIG

def initialize_models(config):
    models = {}
    # OCR
    logger.info("Initializing OCR")
    from services.ocrClass import WindowsOCR
    if config['ocr_backend'] == "Windows":
        models['ocr'] = WindowsOCR(config)
    # EMBED
    logger.info("Initializing Embedding Models")
    from services.embedClass import SentenceTransformerEmbedder
    if config['embed_backend'] == "Sentence Transformers":
        models['image'] = SentenceTransformerEmbedder(config['embed_image_model_name'], config)
        models['text'] = SentenceTransformerEmbedder(config['embed_text_model_name'], config)
    # LLM
    logger.info("Initializing LLM")
    from services.llmClass import LMStudioLLM, OpenAILLM
    if config['llm_backend'] == "LM Studio":
        models['llm'] = LMStudioLLM(config['llm_model_name'])
    else:
        provider = config["llm_backend"]
        models["llm"] = OpenAILLM(config["llm_model_name"], provider=provider, base_url=config["llm_base_url"])
        if provider in DEFAULT_MODELS:
            models["llm"].load()
    # Screenshotter
    logger.info("Initializing Screenshotter")
    from services.screenshotterClass import Screenshotter
    models['screenshotter'] = Screenshotter(config)
    # Done.
    return models

def backend_setup():
    # Local Imports
    from database import Database
    from orchestrator import Orchestrator
    from watcher import FileWatcherService
    from search import SearchEngine

    config = load_config(DATA_DIR / "config.json")
    db_path = Path(DATA_DIR / "Database/2nd_brain.db")
    db_path.parent.mkdir(parents=True, exist_ok=True)

    models = initialize_models(config)
    db = Database(db_path)
    orchestrator = Orchestrator(db, models, config)
    watcher = FileWatcherService(orchestrator, config)
    search_engine = SearchEngine(db, models, config)

    orch_thread = threading.Thread(target=orchestrator.start, daemon=True)
    orch_thread.start()
    watcher_thread = threading.Thread(target=watcher.start, daemon=True)
    watcher_thread.start()

    return orchestrator, watcher, search_engine, models, config

APP_NAME = "Mirror Personal Digital Twin"

def main():
    logger.info("Starting %s", APP_NAME)
    from gui import MainWindow
    from PySide6.QtWidgets import QApplication
    
    # 1. Setup PySide6 Application
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    
    # Prevent the app from quitting when the window is closed (Key for Tray apps!)
    app.setQuitOnLastWindowClosed(False)

    # 3. Launch GUI
    # We pass 'models' directly so the GUI can toggle them
    window = MainWindow()
    window.start()

    # 5. Run Event Loop
    exit_code = app.exec()
    
    # 6. Clean Shutdown
    logger.info("Shutdown sequence initiated...")
    window.stats_thread.stop()
    window.watcher.stop()
    window.orchestrator.stop()
    for key, model in window.models.items():
        if model.loaded:
            model.unload()
    logger.info("Goodbye.")
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
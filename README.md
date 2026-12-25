![Mirror Twin - Personal Digital Twin by Ayush Sharma](docs/mirror-twin.svg)

# Mirror Twin

Maintained by **[Ayush Sharma](https://github.com/DevOpsAizen)**

Mirror Twin is a Windows desktop app for finding documents, images and screenshots by what you remember about them. Search for an exact phrase or describe the file in your own words, such as `the blue logo we rejected`.

![Choose folders, index locally, then search by keyword or meaning](docs/search-flow.svg)

## Features

### Hybrid Search
Combines **Lexical Search** (exact keyword matching via SQLite FTS5) with **Semantic Search** (meaning-based matching via SentenceTransformers). This allows you to find an "invoice from last week" even if you don't remember the file name.
* **How to use:** Type naturally into the search bar. You can use specific keywords (e.g., `invoice_2024.pdf`) or natural language descriptions (e.g., `"the blue logo design we rejected"`). Your files have to be processed using OCR and embedding models before they can be available for search. After indexing, lexical search is available anytime and semantic search is available so long as the models are loaded.

### "The Lens" (Passive Screen Capture)
An optional background service that periodically captures your screen activity, extracts text using Windows native OCR, and creates a searchable timeline of your digital day.
* **How to use:** Right-click the **System Tray icon** and select **Start Screen Capture** (or toggle it in the Settings tab). The app will silently record your screen at the interval set in your config (default: 15s), and save the photos into a "Screenshots" Data folder, accessible in Settings. To automatically index the screenshots, add the path to this folder to your "Sync Directories", also in Settings. To run a search on this folder specifically, click on the filter button in the search bar and navigate to the folder, then do a normal search.

### Universal Indexing
Parses and indexes numerous folders with a wide variety of formats including PDF, DOCX, PPTX, code files (`.py`, `.js`, etc.), images (`.png`, `.jpg`), and even Google Drive shortcuts (`.gdoc`) *(the full list is available below)*.
* **How to use:** Go to the **Settings** tab (or edit `config.json`) and add your desired folder paths to the `sync_directories` list, and add the extensions you want to `text_extensions` and `image_extensions`. Upon restart, the app will immediately begin scanning these locations for those extensions.

### Real-Time "Watchdog"
The system monitors your folders for changes. If you add, delete, or edit a file, the index updates instantly without requiring a full manual rescan.
* **How to use:** Fully automatic. As long as the application is running (even in the tray), your index remains up to date. If the OCR, Embedding, or LLM models are loaded, they will automatically process the files to enable search. You can add or remove folders and extensions as needed.

### AI insights

**Privacy.** The search index stays on your computer. Hosted AI requests can send your query, file paths, retrieved text and images to your chosen provider. Review background indexing options before enabling them. Screen capture is optional and may record sensitive information.

## Installation

### Prerequisites
- Windows 10/11 (Required for the native Windows OCR engine)

### Setup
   ```bash
   git clone https://github.com/DevOpsAizen/Mirror-Personal-Digital-Twin.git
   cd Mirror-Personal-Digital-Twin
   ```
2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the application:**
   ```bash
   python main.pyw
   ```

## Configuration

In **Settings**, select **Open Data Folder** to find `config.json`. You can adjust these options in Settings.

| Setting | Description | Valid Inputs |
| :--- | :--- | :--- |
| `sync_directories` | A list of local folder paths or drive letters to monitor and index. | List of strings (e.g., `["C:\\Users\\..."]`) |
| `batch_size` | The number of files to process simultaneously for embeddings. | Integer (e.g., `8`, `16`, `32`) |
| `chunk_size` | The maximum number of characters per text chunk when splitting documents (not tokens). | Integer (e.g., `512`, `1024`) |
| `chunk_overlap` | The number of characters to overlap between text chunks to preserve context (not tokens). | Integer (e.g., `64`, `128`) |
| `flush_timeout` | Time in seconds to wait before forcing a batch to process, even if incomplete. | Float (e.g., `5.0`) |
| `max_workers` | The maximum number of background threads used by the Orchestrator. Use the maximum your computer can handle. | Integer (e.g., `4`, `6`, `12`) |
| `ocr_backend` | The OCR engine to use. Currently, only the native Windows 10/11 engine is fully implemented. | `"Windows"` |
| `embed_backend` | The source used for generating vector embeddings. Right now, there is only one source implemented. | `"Sentence Transformers"` |
| `embed_text_model_name` | The HuggingFace model ID used for embedding text documents. | String (e.g., `"BAAI/bge-small-en-v1.5"`, `"BAAI/bge-large-en-v1.5"`, and `"BAAI/bge-m3"`—these have been extensively tested and work well; bge-m3 is multilingual.) |
| `embed_image_model_name` | The CLIP model used for embedding images. | String (e.g., `"clip-ViT-B-32"`, `"clip-ViT-B-16"`, and `"clip-ViT-L-14"`—these have been extensively tested and work well.) |
| `llm_backend` | Provider for hosted AI requests | `NVIDIA NIM`, `AICredits`, `OpenAI` |
| `llm_model_name` | Model identifier | A model available through the selected provider |
| `llm_base_url` | API endpoint | The official endpoint for the selected provider |
| `use_drive` | Enables or disables the Google Drive API integration. To download Google Drive files, you need to make a project in Google Cloud and get a credentials.json file. Place credentials.json in the local AppData folder (shortcut in Settings). | `true`, `false` |
| `quality_weight` | How much the "Quality" score (from the LLM critic) impacts the final ranking. | Float `0.0` - `1.0` |
| `mmr_lambda` | Controls diversity in results. Higher values prioritize relevance; lower values prioritize diversity. | Float `0.0` - `1.0` |
| `mmr_alpha` | Controls the balance between Semantic (1.0) and Lexical (0.0) search results. | Float `0.0` - `1.0` |
| `num_results` | The maximum number of search results to display. | Integer (e.g., `20`, `50`) |
| `text_extensions` | File extensions treated as text documents. Every extension here has a parser in Parsers.py, but more can be written. | List of strings (all valid: `[".txt", ".md", ".pdf", ".docx", ".doc", ".gdoc", ".rtf", ".pptx", ".csv", ".xlsx", ".xls", ".json", ".yaml", ".yml", ".xml", ".ini", ".toml", ".env", ".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".c", ".cpp", ".h", ".java", ".cs", ".php", ".rb", ".go", ".rs", ".sql", ".sh", ".bat", ".ps1"]`) |
| `image_extensions` | File extensions treated as images. Every extension written here has a parser in Parsers.py. | List of strings (all valid: `[".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".heif", ".tif", ".tiff", ".bmp", ".ico"]`) |
| `embed_use_cuda` | Enables GPU acceleration for embeddings/OCR if available. | `true`, `false` |
| `screenshot_interval`| The delay in seconds between automatic screen captures. | Integer (e.g., `15`, `60`) |
| `screenshot_folder` | Custom path to save screenshots. If empty, defaults to internal AppData folder. | String (Path) or `""` |
| `screenshot_delete_after` | The number of days to retain screenshots before auto-deletion. | Integer (e.g., `7`, `30`) |

## Architecture

- **main.pyw**: Application entry point. Handles initialization of the database, configuration loading, and model initialization.
- **gui.py**: The frontend interface built with PySide6. Manages user interaction and displays search results.
- **orchestrator.py**: Manages background tasks. Uses a priority queue and thread pool to handle OCR, embedding generation, and LLM analysis without blocking the UI.
- **database.py**: Handles all SQLite interactions. Manages the tasks table for file tracking, embeddings for vector storage, and a virtual table for lexical search.
- **watcher.py**: Implements watchdog observers to detect file system events and submit tasks to the orchestrator, enabling live sync.
- **search.py**: Contains logic for the hybrid lexical/semantic search algorithm, including MMR reranking.

## Credits and license

Ayush Sharma maintains Mirror Twin, adapted from [Henry Daum's original project](https://github.com/henrydaum/2nd-Brain). See the [MIT license](LICENSE) for the original copyright notice.

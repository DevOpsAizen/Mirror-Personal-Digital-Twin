![Mirror Twin by Ayush Sharma](docs/mirror-twin.svg)

# Mirror Twin

Maintained by **[Ayush Sharma](https://github.com/DevOpsAizen)**

Mirror Twin is a Windows desktop app that searches files in folders you choose. It builds a local index of file paths and readable text. Optional tools let you extract text from images, search by meaning and ask an AI model about your results.

![Choose folders, build a local index and search it](docs/search-flow.svg)

## Features

### Keyword and semantic search

Try a file name such as `invoice_2024.pdf` or words from a document. Keyword search uses SQLite FTS5 and works on indexed text without OCR, embedding models or an AI provider. It can return partial matches. A phrase such as `last week` is treated as search text and does not filter files by date.

For meaning-based search, load **Embedding Models** in Settings and let the app index your files. Mirror Twin combines keyword and similarity rankings when matching embeddings are available.

### Optional screen capture

Screen capture starts off. When enabled from Settings or the system tray, it checks the monitor under your mouse pointer every 15 seconds by default and saves changed views as timestamped WebP images. To search the words in those images, include the screenshot folder in **Sync Directories**, keep `.webp` enabled and load **Optical Character Recognition (OCR)**. Capture and OCR run separately.

### File indexing and folder monitoring

Mirror Twin scans configured folders and queues changes while the app runs. Search results update as jobs finish. The default document list includes TXT, Markdown, PDF and DOCX. PDFs need an extractable text layer. You can enable additional supported extensions such as `.pptx`, `.csv` and `.py` in Settings. Google Docs shortcuts require Google Drive access and authorization.

### AI insights

When a language model is loaded, Mirror Twin can generate an answer from your query and search results. It supports LM Studio locally and NVIDIA NIM, AICredits or OpenAI with an API key.

**Privacy.** The index stays on your computer. With a hosted model loaded, searches can send queries, file paths, retrieved passages and images to the provider. Background AI indexing can also send file contents. Screen capture may save sensitive information.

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
- **search.py**: Combines keyword and semantic results using reciprocal rank fusion.

## Credits and license

Ayush Sharma maintains Mirror Twin, adapted from [Henry Daum's original project](https://github.com/henrydaum/2nd-Brain). See the [MIT license](LICENSE) for the original copyright notice.

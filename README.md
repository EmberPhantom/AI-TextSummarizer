# AI Text Summarizer

An AI-powered desktop application built with Python, Tkinter (using modern `ttkbootstrap` styles), and Hugging Face Transformers. It allows users to quickly generate concise summaries from long articles, papers, or paragraphs.

## Features

- **Transformer-based Summarization**: Supports state-of-the-art models like `t5-small` (default, fast) and `facebook/bart-large-cnn` (highly accurate).
- **Sentence-Aware Chunking**: Automatically splits documents exceeding model token limits (e.g. 512 tokens for T5, 1024 for BART) into smaller chunks, summarizes them individually, and combines them smoothly.
- **Beautiful Modern Themes**: Built using `ttkbootstrap`, with runtime selection of various dark and light themes (e.g., Superhero, Flatly, Cyborg).
- **Responsive Layout**: Designed with a clean side-by-side split screen view showing input on the left and generated summary on the right.
- **Live Statistics**: Computes original word/character count, summary word/character count, and the exact word reduction percentage.
- **Background Execution**: Summarization runs on a background worker thread, ensuring the GUI remains fully responsive and updates its status in real-time.
- **Utility Actions**: Copy output directly to clipboard or save summaries to local files.

## Directory Structure

```text
AI-TextSummarizer/
├── .venv/               # Python Virtual Environment
├── app.py               # Main Tkinter Desktop Application
├── summarizer.py        # Hugging Face Model Loader and Summarization Engine
├── utils.py             # Words, character counts, and file I/O utilities
├── requirements.txt     # Python packages dependencies
└── README.md            # Project description and run guide
```

## Installation & Setup

1. **Clone or Navigate to Directory**:
   Ensure you are in the project folder.

2. **Create and Activate Virtual Environment**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install Requirements**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run Application**:
   ```bash
   python app.py
   ```

> [!NOTE]
> On first startup, the application will download the model files (~242MB for `t5-small`) and cache them locally in your Hugging Face home cache. Subsequent launches will load the cached model instantly.

# Health Assistant

An AI-powered personal health assistant designed to provide helpful health information while remembering your conversations across different sessions. Built with Google ADK, ChromaDB, and Ollama.

## Features

- **Persistent Personal Assistant**: Remembers your identity and past conversations indefinitely.
- **Long-term Memory**: Uses ChromaDB to store and retrieve conversation history using semantic search.
- **RAG (Retrieval-Augmented Generation)**: Automatically searches past memories to provide context-aware responses.
- **Local Privacy**: Runs with local embeddings (Ollama) and local vector storage.
- **Configurable**: Easily customizable settings via `.env` file.

## Prerequisites

- **Python 3.12+**
- **Ollama**: Running locally or on a remote server.
  - Required models: `gemma3:4b` (for chat), `nomic-embed-text` (for memory embeddings).

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository_url>
   cd heatl_assist
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment:**
   Create a `.env` file in the `health/` directory (or root) based on your setup.

   **Example `.env`:**
   ```env
   # Semantic Memory Configuration
   CHROMA_HOST=192.168.1.2  # IP of your ChromaDB server (or localhost)
   CHROMA_PORT=8000
   CHROMA_COLLECTION_NAME=health_assist_memory_ollama

   # Ollama Configuration (Embeddings)
   OLLAMA_EMBED_URL=http://192.168.1.2:11434/api/embeddings
   OLLAMA_EMBED_MODEL=nomic-embed-text
   
   # Agent Configuration
   # Point this to where your LLM (Gemma) is running
   OLLAMA_API_BASE=http://192.168.1.2:11434 
   AGENT_MODEL_NAME=ollama_chat/gemma3:4b

   # User Identity (Crucial for Memory Persistence)
   APP_USER_ID=personal_assistant_user
   ```

## Usage

### Running the Assistant
To start the interactive chat session:

```bash
python -m health.app
```

The agent will greet you using your configured `APP_USER_ID`. You can chat normally, and it will recall information from previous sessions.

### Clearing Memory
To wipe the memory database and start fresh:

```bash
python -m health.clear_memory
```
*Note: This action is irreversible.*

### Verifying Connection
To test if the agent can recall information across sessions without running the full app:

```bash
python -m health.verify_conversation
```

## Troubleshooting

- **"Model not found"**: Ensure `nomic-embed-text` is pulled on your Ollama server:
  ```bash
  ollama pull nomic-embed-text
  ```
- **Connection Refused**: Check if your ChromaDB and Ollama services are running and accessible at the IPs specified in `.env`.
- **Memory not working**: Verify `APP_USER_ID` is set in `.env`. If using a new user ID, the agent will have no prior memory of that user.

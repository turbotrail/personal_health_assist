import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings:
    # ChromaDB Configuration
    CHROMA_HOST = os.getenv("CHROMA_HOST", "192.168.1.2")
    CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))
    CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "health_assist_memory_ollama")

    # Ollama Configuration
    OLLAMA_EMBED_URL = os.getenv("OLLAMA_EMBED_URL", "http://192.168.1.2:11434/api/embeddings")
    OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    # Agent Configuration
    # Default model for the agent
    AGENT_MODEL_NAME = os.getenv("AGENT_MODEL_NAME", "ollama_chat/gemma3:4b")
    
    # API Base URL for Ollama/LiteLLM if needed directly
    OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://192.168.1.2:11434")

    # Application Configuration
    APP_USER_ID = os.getenv("APP_USER_ID", "user_default")


settings = Settings()

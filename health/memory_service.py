import chromadb
from chromadb.config import Settings
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from google.adk.memory.base_memory_service import BaseMemoryService
from google.adk.memory.base_memory_service import SearchMemoryResponse
from google.adk.memory.memory_entry import MemoryEntry
from google.adk.sessions.session import Session
from google.adk.events.event import Event
from google.adk.memory import _utils
from google.genai import types
import logging
import hashlib
import numpy as np
from health.config import settings

class HashEmbeddingFunction(EmbeddingFunction):
    """A simple embedding function that uses hashing to generate embeddings.
    This avoids downloading large models and ensures the app runs offline/restricted networks.
    Note: reliable for exact duplicate detection, but poor for semantic search.
    """
    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        for text in input:
            # Generate a consistent hash
            hash_obj = hashlib.sha256(text.encode())
            # Create a 384-dim vector from the hash (repeated)
            # This is a dummy deterministic vector.
            # Using 384 dimensions to be compatible with standard MiniLM if we switch later
            seed = int(hash_obj.hexdigest(), 16) % (2**32)
            np.random.seed(seed)
            # Generate random normalized vector
            vec = np.random.rand(384).tolist()
            embeddings.append(vec)
        return embeddings

class ChromaMemoryService(BaseMemoryService):
    def __init__(self, host=settings.CHROMA_HOST, port=settings.CHROMA_PORT, collection_name=settings.CHROMA_COLLECTION_NAME):
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.logger = logging.getLogger(__name__)
        
        # Initialize client lazily or safely
        try:
            self.client = chromadb.HttpClient(host=host, port=port)
            
            # Use Ollama for embeddings (Semantic Search)
            from chromadb.utils import embedding_functions
            self.embedding_fn = embedding_functions.OllamaEmbeddingFunction(
                url=settings.OLLAMA_EMBED_URL,
                model_name=settings.OLLAMA_EMBED_MODEL
            )
            
            self.collection = self.client.get_or_create_collection(
                name=collection_name,
                embedding_function=self.embedding_fn
            )
        except Exception as e:
            self.logger.error(f"Failed to initialize ChromaDB client: {e}")
            self.client = None
            self.collection = None

    async def check_connection(self) -> bool:
        """Verifies connection to ChromaDB."""
        if not self.client:
             try:
                self.client = chromadb.HttpClient(host=self.host, port=self.port)
                
                # Re-instantiate embedding function
                from chromadb.utils import embedding_functions
                self.embedding_fn = embedding_functions.OllamaEmbeddingFunction(
                    url=settings.OLLAMA_EMBED_URL,
                    model_name=settings.OLLAMA_EMBED_MODEL
                )
                self.collection = self.client.get_or_create_collection(
                    name=self.collection_name,
                    embedding_function=self.embedding_fn
                )
             except Exception as e:
                 self.logger.error(f"Failed to connect to ChromaDB: {e}")
                 return False
        
        try:
            self.client.heartbeat()
            return True
        except Exception as e:
            self.logger.error(f"ChromaDB heartbeat failed: {e}")
            return False

    async def add_session_to_memory(self, session: Session):
        """Adds events from a session to ChromaDB memory."""
        print(f"DEBUG: add_session_to_memory called for session {session.id}, events: {len(session.events)}")
        if not self.collection:
            self.logger.warning("ChromaDB collection not available. Skipping memory addition.")
            return

        try:
            for event in session.events:
                print(f"DEBUG: Processing event type: {type(event)}")
                if not event.content or not event.content.parts:
                    print("DEBUG: Event has no content/parts, skipping")
                    continue

                # Construct a unique ID for the vector store entry
                # Using event ID if available, else session_id + timestamp
                event_id = event.id or f"{session.id}_{event.timestamp}"
                print(f"DEBUG: Event ID: {event_id}")
                
                # Combine text parts
                text_content = "".join([p.text for p in event.content.parts if p.text])
                if not text_content.strip():
                    continue

                metadata = {
                    "session_id": session.id,
                    "user_id": session.user_id,
                    "app_name": session.app_name,
                    "author": event.author or "unknown",
                    "timestamp": str(event.timestamp)
                }
                
                # Upsert to Chroma
                self.collection.upsert(
                    documents=[text_content],
                    metadatas=[metadata],
                    ids=[event_id]
                )
                self.logger.info(f"Upserted event {event_id} to memory.")
        except Exception as e:
            self.logger.error(f"Error adding session to memory: {e}")

    async def search_memory(
        self,
        *,
        app_name: str,
        user_id: str,
        query: str,
    ) -> SearchMemoryResponse:
        """Searches ChromaDB for relevant context."""
        if not self.collection:
            self.logger.warning("ChromaDB collection not available. Returning empty memory.")
            return SearchMemoryResponse(memories=[])

        try:
            # Filter by user_id to ensure privacy/relevance to the specific user
            results = self.collection.query(
                query_texts=[query],
                n_results=5,
                where={"user_id": user_id} 
            )

            memories = []
            if results and results['documents']:
                self.logger.info(f"Found {len(results['documents'][0])} relevant documents for query: {query}")
                for i, doc in enumerate(results['documents'][0]):
                    meta = results['metadatas'][0][i]
                    
                    content = types.Content(
                        parts=[types.Part(text=doc)]
                    )
                    
                    entry = MemoryEntry(
                        content=content,
                        author=meta.get("author"),
                        timestamp=meta.get("timestamp"),
                        id=results['ids'][0][i],
                        custom_metadata=meta
                    )
                    memories.append(entry)

            return SearchMemoryResponse(memories=memories)
        except Exception as e:
            self.logger.error(f"Error searching memory: {e}")
            return SearchMemoryResponse(memories=[])

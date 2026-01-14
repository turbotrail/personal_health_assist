import chromadb
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from health.config import settings

def clear_memory():
    host = settings.CHROMA_HOST
    port = settings.CHROMA_PORT
    collection_name = settings.CHROMA_COLLECTION_NAME

    print(f"Connecting to ChromaDB at {host}:{port}...")
    try:
        client = chromadb.HttpClient(host=host, port=port)
        
        # Check if collection exists first by trying to get it
        try:
            client.get_collection(collection_name)
        except Exception:
            print(f"Collection '{collection_name}' does not exist. Nothing to clear.")
            return

        print(f"Deleting collection '{collection_name}'...")
        client.delete_collection(name=collection_name)
        print("✅ Successfully cleared memory (deleted collection).")

    except Exception as e:
        logger.error(f"Failed to clear memory: {e}")
        print("❌ Error occurred while clearing memory.")

if __name__ == "__main__":
    confirm = input("Are you sure you want to clear all health assistant memory? (y/N): ")
    if confirm.lower() == 'y':
        clear_memory()
    else:
        print("Operation cancelled.")

import chromadb
import os
import sys

# Define paths relative to this script
# We assume this script is in /utils, so we go up one level to find /data
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_DIR)
DB_DIR = os.path.join(BASE_DIR, "data", "vector_db")

def check_database_content():
    print(f"🔍 Inspecting Database at: {DB_DIR}")
    
    # 1. Check if directory exists
    if not os.path.exists(DB_DIR):
        print("❌ Error: Database folder not found.") 
        print("   Run 'python Source/engine.py' first to ingest your data.")
        return

    try:
        # 2. Connect to ChromaDB
        db = chromadb.PersistentClient(path=DB_DIR)
        
        # 3. Get the specific collection used by our Engine
        collection_name = "educational_rag"
        try:
            collection = db.get_collection(collection_name)
        except ValueError:
            print(f"❌ Collection '{collection_name}' not found inside the database.")
            return

        # 4. Fetch metadata only (fast)
        # We don't need the vectors or documents, just the file info
        data = collection.get(include=['metadatas'])
        
        total_chunks = len(data['ids'])
        
        if total_chunks == 0:
            print("⚠️  Database exists but is empty (0 chunks).")
            return

        # 5. Extract unique filenames from metadata
        # LlamaIndex automatically adds 'file_name' to metadata
        unique_files = set()
        for meta in data['metadatas']:
            if meta and 'file_name' in meta:
                unique_files.add(meta['file_name'])
        
        # 6. Print Report
        print("\n" + "="*30)
        print("      DATABASE REPORT      ")
        print("="*30)
        print(f"📊 Total Text Chunks: {total_chunks}")
        print(f"📂 Unique Documents:  {len(unique_files)}")
        print("-" * 30)
        print("Files Ingested:")
        for file in unique_files:
            print(f" ✅ {file}")
        print("="*30 + "\n")

    except Exception as e:
        print(f"❌ An error occurred: {e}")

if __name__ == "__main__":
    check_database_content()
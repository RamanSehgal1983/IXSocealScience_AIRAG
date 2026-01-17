import os
import sys

# Attempt to load .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from llama_index.core import (
    VectorStoreIndex,
    SimpleDirectoryReader,
    StorageContext,
    load_index_from_storage,
    Settings
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.groq import Groq

# 1. Global Settings
Settings.embed_model = HuggingFaceEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2")

# Robust API Key Retrieval
groq_key = os.environ.get("GROQ_API_KEY", "").strip()

# Primary LLM: Groq with GPT-OSS-120B
Settings.llm = Groq(
    model="openai/gpt-oss-120b", 
    temperature=0.1, 
    api_key=groq_key
)
# Note: Robust fallback chain (Groq -> Google Gemini -> Deepseek) is implemented in tools._query_with_fallback

def get_query_engine():
    """
    Initializes the RAG engine using your established directory structure.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(base_dir)
    
    data_dir = os.path.join(project_root, "data", "raw")
    storage_dir = os.path.join(project_root, "data", "storage")

    if not os.path.exists(storage_dir):
        os.makedirs(storage_dir)

    if os.path.exists(os.path.join(storage_dir, "docstore.json")):
        storage_context = StorageContext.from_defaults(persist_dir=storage_dir)
        index = load_index_from_storage(storage_context)
    else:
        if not os.path.exists(data_dir) or not os.listdir(data_dir):
            raise FileNotFoundError(f"No data found in {data_dir}. Please add PDF textbooks.")
        documents = SimpleDirectoryReader(data_dir).load_data()
        index = VectorStoreIndex.from_documents(documents)
        index.storage_context.persist(persist_dir=storage_dir)

    return index.as_query_engine(similarity_top_k=10), index

def format_response_with_citations(response):
    """
    Extracts metadata from nodes to provide page-level citations.
    Suppress citations if the answer indicates failure to find info.
    Comprehensive negative phrase detection.
    """
    base_text = str(response)
    
    # COMPREHENSIVE NEGATIVE PHRASES LIST
    # Combines phrases from both engine.py and app.py
    negative_phrases = [
        "i could not find", 
        "no information found", 
        "does not mention", 
        "unable to find",
        "provided text does not",
        "context does not contain",
        "not provided in the",
        "no mention of",
        "information is not available",
        "i am sorry",
        "not found",
        "not mentioned",
        "i'm sorry",
        "cannot find",
        "not available",
        "no information",
        "i don't know",
        "does not specify",
        "information not found in textbook"
    ]
    
    # Check if answer indicates failure to find information
    base_text_lower = base_text.lower()
    if any(phrase in base_text_lower for phrase in negative_phrases):
        # For negative answers, return text without citations
        return base_text

    sources = []
    if hasattr(response, 'source_nodes') and response.source_nodes:
        for node in response.source_nodes:
            page = node.metadata.get("page_label", "Unknown")
            file = node.metadata.get("file_name", "Textbook")
            sources.append(f"{file} (Pg. {page})")
    
    if sources:
        unique_sources = list(set(sources))
        base_text += "\n\n**Sources:** " + ", ".join(unique_sources)
    
    return base_text

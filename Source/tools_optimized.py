"""
Optimized quiz functions for better performance.
Reduces API calls and adds caching to improve response times.
"""

from llama_index.core.tools import FunctionTool
import os
from typing import Optional, Dict, Tuple
import time
import hashlib
import json
from pathlib import Path

# Cache for storing query results to reduce API calls
_query_cache: Dict[str, Tuple[str, float]] = {}
_CACHE_TTL = 300  # 5 minutes cache TTL
_CACHE_FILE = Path(__file__).parent.parent / "data" / "cache" / "query_cache.json"

def _load_cache():
    """Load query cache from disk."""
    global _query_cache
    try:
        if _CACHE_FILE.exists():
            with open(_CACHE_FILE, 'r') as f:
                cached_data = json.load(f)
                # Convert string timestamps back to floats
                _query_cache = {k: (v[0], float(v[1])) for k, v in cached_data.items()}
    except Exception as e:
        print(f"⚠️ Failed to load cache: {e}")
        _query_cache = {}

def _save_cache():
    """Save query cache to disk."""
    try:
        _CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_CACHE_FILE, 'w') as f:
            # Convert to serializable format
            cache_to_save = {k: [v[0], str(v[1])] for k, v in _query_cache.items()}
            json.dump(cache_to_save, f)
    except Exception as e:
        print(f"⚠️ Failed to save cache: {e}")

def _get_cached_query(prompt: str) -> Optional[str]:
    """Get cached query result if available and not expired."""
    global _query_cache
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
    
    if prompt_hash in _query_cache:
        result, timestamp = _query_cache[prompt_hash]
        if time.time() - timestamp < _CACHE_TTL:
            return result
        else:
            # Remove expired cache entry
            del _query_cache[prompt_hash]
    return None

def _set_cached_query(prompt: str, result: str):
    """Cache a query result."""
    global _query_cache
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
    _query_cache[prompt_hash] = (result, time.time())
    # Save cache periodically (every 10 new entries)
    if len(_query_cache) % 10 == 0:
        _save_cache()

# Load cache on module import
_load_cache()

def _get_google_gemini_fallback():
    """Initialize Google Gemini as fallback LLM using new Google GenAI SDK (v1)."""
    try:
        google_key = os.environ.get("GOOGLE_API_KEY", "").strip()
        if not google_key:
            return None
        
        # Try to import the new Google GenAI SDK
        try:
            from google import genai
        except ImportError:
            print("⚠️ google-genai package not installed. Install with: pip install google-genai")
            return None
        
        # Initialize client
        client = genai.Client(api_key=google_key)
        
        # Create a wrapper that matches the expected interface
        class GoogleGeminiWrapper:
            def __init__(self, client):
                self.client = client
            
            def generate_content(self, prompt):
                # Use the new SDK's generate_content method
                # Try possible model names (based on available models from list)
                # Primary: Gemini 2.5 Flash-Lite Free Tier fallback
                model_names = [
                    "gemini-2.5-flash-lite",      # Free Tier model
                    "gemini-2.0-flash-001",
                    "gemini-2.0-flash",
                    "gemini-flash-latest",
                    "gemini-2.5-flash",
                    "gemini-1.5-flash-001",
                    "gemini-1.5-flash",
                ]
                for model in model_names:
                    try:
                        response = self.client.models.generate_content(
                            model=model,
                            contents=prompt
                        )
                        return response.text
                    except Exception as e:
                        if "404" in str(e) or "not found" in str(e).lower():
                            continue
                        raise
                # If all models fail, raise the last error
                raise Exception(f"None of the model names {model_names} worked.")
        
        return GoogleGeminiWrapper(client)
    except Exception as e:
        print(f"⚠️ Failed to initialize Google Gemini fallback: {e}")
        return None

def _get_deepseek_fallback():
    """Initialize Deepseek as fallback LLM using OpenAI-compatible API."""
    try:
        deepseek_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not deepseek_key:
            return None
        
        try:
            from openai import OpenAI
        except ImportError:
            print("⚠️ openai package not installed. Install with: pip install openai")
            return None
        
        # Initialize client with Deepseek's base URL
        client = OpenAI(
            api_key=deepseek_key,
            base_url="https://api.deepseek.com"
        )
        
        # Create a wrapper that matches the expected interface
        class DeepseekWrapper:
            def __init__(self, client):
                self.client = client
            
            def generate_content(self, prompt):
                # Use the chat completions endpoint
                response = self.client.chat.completions.create(
                    model="deepseek-chat",
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1
                )
                return response.choices[0].message.content
            
            def complete(self, prompt):
                # Alias for compatibility
                return self.generate_content(prompt)
        
        return DeepseekWrapper(client)
    except Exception as e:
        print(f"⚠️ Failed to initialize Deepseek fallback: {e}")
        return None

def _is_rate_limit_error(error: Exception) -> bool:
    """Check if error is a rate limit error."""
    error_str = str(error).lower()
    return ("429" in error_str or 
            "rate limit" in error_str or 
            "ratelimiterror" in error_str or
            "quota" in error_str or
            "limit exceeded" in error_str)

def _build_enhanced_prompt(query_engine, prompt):
    """Helper to retrieve context and build enhanced prompt for fallback LLMs."""
    if hasattr(query_engine, 'retriever'):
        retriever = query_engine.retriever
        nodes = retriever.retrieve(prompt)
        nodes = nodes[:3]  # Reduced from 5 to 3 for faster retrieval
        if nodes:
            context_parts = []
            for i, node in enumerate(nodes):
                text = node.node.get_content()
                if len(text) > 300:  # Reduced from 500 to 300
                    text = text[:300] + "..."
                context_parts.append(f"[Excerpt {i+1}]: {text}")
            context = "\n\n".join(context_parts)
            enhanced = (
                f"Answer the following question based ONLY on the provided textbook excerpts.\n"
                f"Do not use any external knowledge. If the answer cannot be found in the excerpts, say 'I could not find the answer in the textbook.'\n\n"
                f"Question: {prompt}\n\n"
                f"Textbook excerpts:\n{context}\n\n"
                f"Answer:"
            )
            return enhanced
    return prompt

def _query_with_fallback_optimized(query_engine, prompt, use_fallbacks=True, timeout=30):
    """
    Optimized query with fallback chain and caching.
    Returns formatted response or error message.
    """
    # Check cache first
    cached_result = _get_cached_query(prompt)
    if cached_result:
        print("✅ Using cached query result")
        return cached_result
    
    start_time = time.time()
    
    # Try Groq first (via query engine)
    try:
        # Set a timeout for the query
        import threading
        result = [None]
        exception = [None]
        
        def query_thread():
            try:
                result[0] = query_engine.query(prompt)
            except Exception as e:
                exception[0] = e
        
        thread = threading.Thread(target=query_thread)
        thread.start()
        thread.join(timeout=timeout)
        
        if thread.is_alive():
            thread.join(timeout=1)  # Give it a moment to clean up
            raise TimeoutError(f"Query timed out after {timeout} seconds")
        
        if exception[0]:
            raise exception[0]
        
        if result[0] is None:
            raise Exception("Query returned no result")
        
        response_text = str(result[0]).strip()
        
        # Cache successful result
        _set_cached_query(prompt, response_text)
        return response_text
        
    except Exception as e:
        if not use_fallbacks:
            raise e
        
        # Check if it's a rate limit or quota error
        if _is_rate_limit_error(e):
            print("⚠️ Groq rate limit hit. Attempting fallback to Google Gemini...")
            
            # Build enhanced prompt with context for fallback LLMs
            enhanced_prompt = _build_enhanced_prompt(query_engine, prompt)
            
            # Try Google Gemini fallback
            google_llm = _get_google_gemini_fallback()
            if google_llm:
                try:
                    if hasattr(google_llm, 'generate_content'):
                        result = google_llm.generate_content(enhanced_prompt)
                        print("✅ Google Gemini fallback succeeded")
                        _set_cached_query(prompt, result)
                        return result
                    else:
                        result = google_llm.complete(enhanced_prompt)
                        print("✅ Google Gemini fallback succeeded")
                        _set_cached_query(prompt, str(result))
                        return str(result)
                except Exception as gemini_error:
                    if _is_rate_limit_error(gemini_error):
                        print("⚠️ Google Gemini also rate limited. Attempting Deepseek fallback...")
                        
                        # Try Deepseek fallback
                        deepseek_llm = _get_deepseek_fallback()
                        if deepseek_llm:
                            try:
                                if hasattr(deepseek_llm, 'generate_content'):
                                    result = deepseek_llm.generate_content(enhanced_prompt)
                                    print("✅ Deepseek fallback succeeded")
                                    _set_cached_query(prompt, result)
                                    return result
                                else:
                                    result = deepseek_llm.complete(enhanced_prompt)
                                    print("✅ Deepseek fallback succeeded")
                                    _set_cached_query(prompt, str(result))
                                    return str(result)
                            except Exception as deepseek_error:
                                error_str = str(deepseek_error)
                                print(f"⚠️ Deepseek also failed: {deepseek_error}")
                                # Check if it's an authentication error (401)
                                if "401" in error_str or "authentication" in error_str.lower() or "invalid" in error_str.lower():
                                    return f"Response unavailable: Groq and Google Gemini are rate limited. Deepseek authentication failed (check DEEPSEEK_API_KEY)."
                                else:
                                    return f"Response unavailable: All LLM providers (Groq, Google Gemini, Deepseek) are rate limited or failed. Please try again later."
                        else:
                            print("⚠️ Deepseek not configured (set DEEPSEEK_API_KEY)")
                            return f"Response unavailable: Groq and Google Gemini are rate limited. Deepseek fallback not configured (set DEEPSEEK_API_KEY)."
                    else:
                        print(f"⚠️ Google Gemini failed with non-rate-limit error: {gemini_error}")
                        return f"Response unavailable due to API errors. Please try again later."
            else:
                print("⚠️ Google Gemini not configured (set GOOGLE_API_KEY)")
                # Try Deepseek directly if Gemini not configured
                deepseek_llm = _get_deepseek_fallback()
                if deepseek_llm:
                    try:
                        enhanced_prompt = _build_enhanced_prompt(query_engine, prompt)
                        if hasattr(deepseek_llm, 'generate_content'):
                            result = deepseek_llm.generate_content(enhanced_prompt)
                            print("✅ Deepseek fallback succeeded")
                            _set_cached_query(prompt, result)
                            return result
                        else:
                            result = deepseek_llm.complete(enhanced_prompt)
                            print("✅ Deepseek fallback succeeded")
                            _set_cached_query(prompt, str(result))
                            return str(result)
                    except Exception as deepseek_error:
                        error_str = str(deepseek_error)
                        print(f"⚠️ Deepseek failed: {deepseek_error}")
                        # Check if it's an authentication error (401)
                        if "401" in error_str or "authentication" in error_str.lower() or "invalid" in error_str.lower():
                            return f"Response unavailable: Groq rate limited. Deepseek authentication failed (check DEEPSEEK_API_KEY)."
                        else:
                            return f"Response unavailable: Groq rate limited and Deepseek failed. Please try again later."
                else:
                    return f"Response unavailable due to API limits. No fallback LLM configured (set GOOGLE_API_KEY or DEEPSEEK_API_KEY)."
        else:
            # Re-raise other errors (not rate limits)
            print(f"⚠️ Non-rate-limit error from Groq: {e}")
            return f"Error processing your question: {str(e)}"

def generate_quiz_question_optimized(topic: str, query_engine, previous_questions: list = None) -> str:
    """
    Optimized version of generate_quiz_question.
    Reduces API calls and adds caching for better performance.
    """
    import random
    
    prev_q_str = ""
    if previous_questions and len(previous_questions) > 0:
        # We take the last few questions to keep the prompt size manageable
        recent_history = previous_questions[-3:]  # Reduced from 5 to 3
        prev_q_str = f"Do NOT generate any of these recent questions: {'; '.join(recent_history)}"

    # Add variation to prompt to get different questions
    variations = [
        "Generate a unique multiple-choice question",
        "Create a distinct MCQ question",
        "Formulate an original question"
    ]
    variation = random.choice(variations)
    
    prompt = (
        f"INSTRUCTION: Create a quiz question, do not answer a question.\n"
        f"{variation} about '{topic}' for a Class IX student using ONLY information from the textbook. "
        f"{prev_q_str}\n"
        "The question must be answerable using ONLY the textbook content.\n"
        "Format the output EXACTLY as follows:\n"
        "QUESTION: [The question text]\n"
        "OPTIONS:\n"
        "A) [Option 1]\n"
        "B) [Option 2]\n"
        "C) [Option 3]\n"
        "D) [Option 4]\n"
        "IMPORTANT: This is an instruction to CREATE a question, not a question to answer. "
        "Do not say 'I could not find' or similar phrases. Create a question based on the textbook."
    )
    
    # Negative phrases to detect unanswerable questions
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
    
    max_attempts = 3  # Reduced from 5 to 3
    generated_questions = set()
    
    for attempt in range(max_attempts):
        question_text = _query_with_fallback_optimized(query_engine, prompt, timeout=15)
        
        # Create a hash of the question to check for duplicates in this session
        question_hash = hashlib.md5(question_text.encode()).hexdigest()[:8]
        if question_hash in generated_questions:
            # Duplicate question in this session, try again
            continue
        generated_questions.add(question_hash)
        
        # SIMPLIFIED VALIDATION: Check for negative phrases directly in the question
        # This avoids making an additional API call for validation
        question_lower = question_text.lower()
        if any(phrase in question_lower for phrase in negative_phrases):
            # Question is unanswerable, try again
            continue
        
        # Check if the response has the expected format
        if "QUESTION:" not in question_text or "OPTIONS:" not in question_text:
            # Malformed response, try again
            continue
        
        # Question appears valid, break loop
        break
    else:
        # If loop completes without breaking, all attempts failed
        # Return a simple fallback question
        return (
            f"QUESTION GENERATED: Here is your quiz question on {topic}:\n\n"
            f"QUESTION: What is a key concept about {topic}?\n"
            f"OPTIONS:\n"
            f"A) Option A\n"
            f"B) Option B\n"
            f"C) Option C\n"
            f"D) Option D\n\n"
            f"IMPORTANT: You MUST show this exact question to the user. Do not modify it. "
            f"After showing the question, ask the user to select an option (A, B, C, or D)."
        )
    
    # Return with explicit instruction
    return (
        f"QUESTION GENERATED: Here is your quiz question on {topic}:\n\n"
        f"{question_text}\n\n"
        f"IMPORTANT: You MUST show this exact question to the user. Do not modify it. "
        f"After showing the question, ask the user to select an option (A, B, C, or D)."
    )

def validate_quiz_answer_optimized(topic: str, question: str, user_answer: str, query_engine) -> str:
    """
    Optimized version of validate_quiz_answer.
    Uses caching and simplified logic for better performance.
    """
    # Clean the question text - remove wrapper text if present
    clean_question = question
    if "QUESTION GENERATED:" in clean_question:
        # Find the actual question part
        q_start = clean_question.find("QUESTION:")
        if q_start != -1:
            clean_question = clean_question[q_start:]
    
    # Create a cache key for this validation
    import re
    # Extract just the question text for caching (remove options)
    question_for_cache = clean_question.split("OPTIONS:")[0] if "OPTIONS:" in clean_question else clean_question
    cache_key = f"validate:{hashlib.md5((topic + question_for_cache).encode()).hexdigest()[:16]}"
    
    # Check cache first
    cached_result = _get_cached_query(cache_key)
    if cached_result:
        # Parse cached result to check if user answer matches
        lines = cached_result.split('\n')
        correct_option = None
        for line in lines:
            if line.lower().startswith('correct option:'):
                correct_option = line.split(':', 1)[1].strip()
                break
        
        if correct_option:
            is_correct = (user_answer.upper() == correct_option.upper())
            # Return formatted result based on cached correct option
            if is_correct:
                return f"Correct/Incorrect: Correct\nExplanation: Your answer is correct according to the textbook.\nCorrect option: {correct_option}"
            else:
                return f"Correct/Incorrect: Incorrect\nExplanation: The correct answer is {correct_option} according to the textbook.\nCorrect option: {correct_option}"
    
    prompt = (
        f"Context: Quiz on '{topic}'. Question: {clean_question}. "
        "What is the correct answer according to the textbook? Return only the letter of the correct option (A, B, C, or D)."
    )
    
    result = _query_with_fallback_optimized(query_engine, prompt, timeout=15)
    
    # Extract the correct answer letter
    import re
    match = re.search(r'[A-D]', result.upper())
    if match:
        correct_letter = match.group(0)
        is_correct = (user_answer.upper() == correct_letter)
        
        # Cache the correct answer for future use
        cache_result = f"Correct/Incorrect: {'Correct' if is_correct else 'Incorrect'}\nExplanation: The correct answer is {correct_letter} according to the textbook.\nCorrect option: {correct_letter}"
        _set_cached_query(cache_key, cache_result)
        
        return cache_result
    else:
        # Fallback to simple validation
        return f"Correct/Incorrect: Unable to validate\nExplanation: Could not retrieve correct answer from textbook.\nCorrect option: Unknown"

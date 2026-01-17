from llama_index.core.tools import FunctionTool
import os
from typing import Optional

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
        nodes = nodes[:5]  # limit
        if nodes:
            context_parts = []
            for i, node in enumerate(nodes):
                text = node.node.get_content()
                if len(text) > 500:
                    text = text[:500] + "..."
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

def _query_with_fallback(query_engine, prompt, use_fallbacks=True):
    """
    Robust query with fallback chain: Groq -> Google Gemini -> Deepseek.
    Returns formatted response or error message.
    """
    # Try Groq first (via query engine)
    try:
        response = query_engine.query(prompt)
        return str(response).strip()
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
                        return result
                    else:
                        result = google_llm.complete(enhanced_prompt)
                        print("✅ Google Gemini fallback succeeded")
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
                                    return result
                                else:
                                    result = deepseek_llm.complete(enhanced_prompt)
                                    print("✅ Deepseek fallback succeeded")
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
                            return result
                        else:
                            result = deepseek_llm.complete(enhanced_prompt)
                            print("✅ Deepseek fallback succeeded")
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

def generate_quiz_question(topic: str, query_engine, previous_questions: list = None) -> str:
    """
    Generates ONE high-quality multiple-choice question from the textbook.
    Avoids repeating questions found in previous_questions list.
    Returns question with explicit instruction for agent to display it.
    """
    import hashlib
    
    prev_q_str = ""
    if previous_questions and len(previous_questions) > 0:
        # We take the last few questions to keep the prompt size manageable
        recent_history = previous_questions[-5:] 
        prev_q_str = f"Do NOT generate any of these recent questions: {'; '.join(recent_history)}"

    # Add variation to prompt to get different questions
    variations = [
        "Generate a unique multiple-choice question",
        "Create a distinct MCQ question",
        "Formulate an original question"
    ]
    import random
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
    
    # Negative phrases to detect unanswerable questions (copied from engine.py)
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
    
    max_attempts = 5  # Increased from 3 to 5 for better chance of success
    generated_questions = set()  # Track generated questions in this session
    
    for attempt in range(max_attempts):
        question_text = _query_with_fallback(query_engine, prompt)
        
        # Create a hash of the question to check for duplicates in this session
        question_hash = hashlib.md5(question_text.encode()).hexdigest()[:8]
        if question_hash in generated_questions:
            # Duplicate question in this session, try again
            continue
        generated_questions.add(question_hash)
        
        # Validate that the question is answerable by the textbook
        # Use a dummy answer to check if the validation returns negative phrases
        dummy_answer = "A"
        validation_result = validate_quiz_answer(topic, question_text, dummy_answer, query_engine)
        validation_lower = validation_result.lower()
        
        # Check if validation indicates the question cannot be answered
        if any(phrase in validation_lower for phrase in negative_phrases):
            # Question is unanswerable, try again
            continue
        
        # Also check if validation result looks like a question (contains QUESTION: and OPTIONS:)
        if "QUESTION:" in validation_result and "OPTIONS:" in validation_result:
            # Validation failed, likely due to rate limit or malformed response
            continue
        
        # Check if validation returns "Unable to validate" or similar
        if "unable to validate" in validation_lower or "could not retrieve" in validation_lower:
            # Validation failed, try again
            continue
        
        # Question appears answerable, break loop
        break
    else:
        # If loop completes without breaking, all attempts failed
        # We'll still return the last generated question, but note that validation may fail
        pass
    
    # Return with explicit instruction - the agent MUST include this in its final response
    return (
        f"QUESTION GENERATED: Here is your quiz question on {topic}:\n\n"
        f"{question_text}\n\n"
        f"IMPORTANT: You MUST show this exact question to the user. Do not modify it. "
        f"After showing the question, ask the user to select an option (A, B, C, or D)."
    )

def validate_quiz_answer(topic: str, question: str, user_answer: str, query_engine) -> str:
    """
    Specifically validates if a user's answer is correct based on the textbook.
    Returns structured validation with correct answer.
    """
    # Clean the question text - remove wrapper text if present
    clean_question = question
    if "QUESTION GENERATED:" in clean_question:
        # Find the actual question part
        q_start = clean_question.find("QUESTION:")
        if q_start != -1:
            clean_question = clean_question[q_start:]
    
    prompt = (
        f"Context: Quiz on '{topic}'. Question: {clean_question}. User Answer: {user_answer}. "
        "Is this answer correct according to the textbook? Answer with 'Correct' or 'Incorrect' "
        "and a one-sentence explanation from the book. Also, provide the correct option if the user was wrong.\n"
        "Answer format:\n"
        "Correct/Incorrect: [Correct or Incorrect]\n"
        "Explanation: [explanation]\n"
        "Correct option: [option letter]"
    )
    
    result = _query_with_fallback(query_engine, prompt)
    
    # Validate the result format
    if "QUESTION:" in result and "OPTIONS:" in result:
        # The API returned a question instead of validation - this is an error
        # Try a more direct approach: query for the correct answer directly
        correct_answer_prompt = (
            f"Based on the textbook, what is the correct answer to this question: {clean_question}? "
            f"Return only the letter of the correct option (A, B, C, or D)."
        )
        correct_answer = _query_with_fallback(query_engine, correct_answer_prompt)
        
        # Clean up the answer - extract just the letter
        import re
        match = re.search(r'[A-D]', correct_answer.upper())
        if match:
            correct_letter = match.group(0)
            is_correct = (user_answer.upper() == correct_letter)
            return f"Correct/Incorrect: {'Correct' if is_correct else 'Incorrect'}\nExplanation: The correct answer is {correct_letter} according to the textbook.\nCorrect option: {correct_letter}"
        else:
            # Fallback to simple validation
            return f"Correct/Incorrect: Unable to validate\nExplanation: Could not retrieve correct answer from textbook.\nCorrect option: Unknown"
    
    return result

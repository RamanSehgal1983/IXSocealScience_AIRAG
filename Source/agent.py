import sys
import os
import re
from typing import Dict, Any, Optional
from llama_index.llms.groq import Groq
from llama_index.core.tools import QueryEngineTool, ToolMetadata, FunctionTool

# Local Imports
try:
    from Source.engine import get_query_engine, format_response_with_citations
    from Source.tools import generate_quiz_question, validate_quiz_answer, _query_with_fallback
except ImportError:
    from engine import get_query_engine, format_response_with_citations
    from tools import generate_quiz_question, validate_quiz_answer, _query_with_fallback

class CustomQuizAgent:
    """
    Custom agent that deterministically handles quizzes with state management.
    Falls back to LLM + tools for non-quiz conversations.
    """
    
    def __init__(self, query_engine, api_key, previous_questions=None):
        self.query_engine = query_engine
        self.api_key = api_key
        self.previous_questions = previous_questions or []
        
        # Initialize LLM for non-quiz conversations
        self.llm = Groq(model="openai/gpt-oss-120b", temperature=0.1, api_key=api_key)
        
        # Quiz state
        self.quiz_active = False
        self.quiz_topic = ""
        self.question_number = 0
        self.total_questions = 5  # Default
        self.score = 0
        self.current_question = ""
        
        # Initialize tools
        self.rag_tool = QueryEngineTool(
            query_engine=query_engine,
            metadata=ToolMetadata(
                name="textbook_search",
                description="Use this for factual questions and general information from NCERT textbooks. ONLY use this tool for information."
            ),
        )
        
        self.quiz_gen_tool = FunctionTool.from_defaults(
            fn=lambda topic: generate_quiz_question(topic, query_engine, self.previous_questions),
            name="generate_question",
            description="Generates ONE MCQ on a specific topic."
        )
        
        self.quiz_val_tool = FunctionTool.from_defaults(
            fn=lambda topic, question, answer: validate_quiz_answer(topic, question, answer, query_engine),
            name="validate_answer",
            description="Checks if a student's answer is correct using the textbook."
        )
        
        # For non-quiz conversations, we'll use a simple approach
        # In a more complex implementation, we could use ReActAgent here
        
    def _extract_topic(self, message: str) -> Optional[str]:
        """Extract quiz topic from user message."""
        patterns = [
            r'quiz me on (.+)',
            r'quiz on (.+)',
            r'give me a quiz on (.+)',
            r'test me on (.+)'
        ]
        
        message_lower = message.lower()
        for pattern in patterns:
            match = re.search(pattern, message_lower)
            if match:
                topic = match.group(1).strip()
                # Remove any trailing punctuation or question marks
                topic = re.sub(r'[?.!]$', '', topic)
                return topic
        return None
    
    def _is_quiz_answer(self, message: str) -> bool:
        """Check if message is a quiz answer (A, B, C, or D)."""
        return message.strip().upper() in ['A', 'B', 'C', 'D']
    
    def _start_quiz(self, topic: str) -> str:
        """Start a new quiz on the given topic."""
        self.quiz_active = True
        self.quiz_topic = topic
        self.question_number = 1
        self.score = 0
        self.current_question = ""
        
        # Generate first question
        return self._generate_question()
    
    def _generate_question(self) -> str:
        """Generate the current question."""
        if not self.quiz_active:
            return "Error: No active quiz."
        
        try:
            # Call the generate_question tool - returns ToolOutput object
            tool_output = self.quiz_gen_tool(self.quiz_topic)
            # Extract the string content from ToolOutput
            question_text = str(tool_output)
            self.current_question = question_text
            
            # Extract the actual question content for tracking
            question_content = ""
            if "QUESTION:" in question_text:
                # Find the QUESTION: part
                q_start = question_text.find("QUESTION:")
                # Get everything from QUESTION: to IMPORTANT: or end
                q_end = question_text.find("IMPORTANT:")
                if q_end == -1:
                    q_end = len(question_text)
                question_content = question_text[q_start:q_end].strip()
            
            # Store question tracking information
            # We need to store enough text for generate_quiz_question to use as exclusion
            # But also track duplicates via hash
            import hashlib
            if question_content:
                # Store first 200 characters for exclusion in prompt
                short_q = question_content[:200]
                self.previous_questions.append(short_q)
                
                # Also track hash for duplicate detection in this session
                # (generate_quiz_question already does its own hash-based duplicate detection)
            
            # Extract just the QUESTION: and OPTIONS: part for display
            # The tool returns with wrapper text, we need to format it nicely
            if "QUESTION:" in question_text:
                # Find the QUESTION: part
                q_start = question_text.find("QUESTION:")
                # Get everything from QUESTION: onward
                display_text = question_text[q_start:]
                
                # Clean up any extra wrapper text
                if "IMPORTANT:" in display_text:
                    imp_start = display_text.find("IMPORTANT:")
                    display_text = display_text[:imp_start].strip()
                
                # Ensure OPTIONS: appears on a new line and each option on its own line
                # Replace "OPTIONS:" with "\nOPTIONS:\n"
                display_text = re.sub(r'OPTIONS:', '\nOPTIONS:\n', display_text)
                # Ensure each option starts on a new line: pattern like "A) ", "B) ", etc.
                # We'll insert newline before each option letter (A, B, C, D) followed by ') ' or '. '
                display_text = re.sub(r'([A-D])[).] ', r'\n\1) ', display_text)
                # Remove any extra leading/trailing whitespace
                display_text = display_text.strip()
                
                response = f"**Question {self.question_number}:**\n\n{display_text}\n\nPlease select an option (A, B, C, or D)."
            else:
                response = f"**Question {self.question_number}:**\n\n{question_text}\n\nPlease select an option (A, B, C, or D)."
            
            return response
        except Exception as e:
            return f"Error generating question: {str(e)}"
    
    def _process_answer(self, answer: str) -> str:
        """Process a quiz answer and continue to next question."""
        if not self.quiz_active:
            return "No active quiz. Start a quiz with 'Quiz me on [topic]'."
        
        if not self.current_question:
            return "Error: No current question. Something went wrong."
        
        # Validate answer using the tool
        try:
            # Extract clean question text for validation
            question_for_validation = self.current_question
            if "QUESTION GENERATED:" in question_for_validation:
                # Remove the wrapper text
                q_start = question_for_validation.find("QUESTION:")
                if q_start != -1:
                    question_for_validation = question_for_validation[q_start:]
            
            # Call validate_answer tool - returns ToolOutput object
            tool_output = self.quiz_val_tool(self.quiz_topic, question_for_validation, answer)
            validation_result = str(tool_output)
            
            # Parse the structured validation result
            lines = validation_result.split('\n')
            parsed_correct = None
            parsed_explanation = None
            parsed_correct_option = None
            
            for line in lines:
                line = line.strip()
                if line.lower().startswith('correct/incorrect:'):
                    parsed_correct = line.split(':', 1)[1].strip()
                elif line.lower().startswith('explanation:'):
                    parsed_explanation = line.split(':', 1)[1].strip()
                elif line.lower().startswith('correct option:'):
                    parsed_correct_option = line.split(':', 1)[1].strip()
            
            # Determine if answer is correct
            is_correct = False
            if parsed_correct:
                # Check if parsed_correct equals "Correct" (case-insensitive)
                # Not just contains "correct" as substring (which would match "Incorrect")
                is_correct = parsed_correct.strip().lower() == 'correct'
            else:
                # Fallback: check if validation result starts with "Correct" (whole word)
                # Use regex to match "Correct" at beginning or after punctuation
                is_correct = re.search(r'(^|[\.\s])[Cc]orrect(\s|$)', validation_result) is not None
            
            # Format validation result nicely
            formatted_validation = ""
            if parsed_correct:
                formatted_validation += f"**{parsed_correct}**\n\n"
            elif is_correct:
                formatted_validation += "**Correct**\n\n"
            else:
                formatted_validation += "**Incorrect**\n\n"
            
            if parsed_explanation:
                formatted_validation += f"**Explanation:** {parsed_explanation}\n\n"
            
            if parsed_correct_option and not is_correct:
                formatted_validation += f"**Correct option:** {parsed_correct_option}\n"
            elif not is_correct and not parsed_correct_option:
                # Try to extract correct option from validation result
                # Look for patterns like "correct answer is A" or "answer is B"
                correct_match = re.search(r'correct (?:answer|option).*?([A-D])', validation_result, re.IGNORECASE)
                if not correct_match:
                    correct_match = re.search(r'answer.*?([A-D])', validation_result, re.IGNORECASE)
                if correct_match:
                    formatted_validation += f"**Correct option:** {correct_match.group(1)}\n"
            
            formatted_validation = formatted_validation.strip()
            
            # Update score if correct
            if is_correct:
                self.score += 1
            
            # Prepare response - show score for current question (question_number hasn't been incremented yet for display)
            # Actually, question_number will be incremented below, so for display we should use question_number (not +1)
            current_q_num = self.question_number  # Save before incrementing
            
            # Prepare response
            response = f"**Answer:** {answer}\n\n"
            response += f"**Result:** {formatted_validation}\n\n"
            response += f"**Score:** {self.score} out of {current_q_num} correct\n\n"
            
            # Increment question number
            self.question_number += 1
            
            # Check if quiz is complete
            if self.question_number > self.total_questions:
                # Quiz complete
                response += f"**Quiz complete!** Final score: {self.score} out of {self.total_questions}.\n\n"
                self._reset_quiz()
                return response
            else:
                # Generate next question
                next_question = self._generate_question()
                return response + next_question
                
        except Exception as e:
            return f"Error validating answer: {str(e)}"
    
    def _reset_quiz(self):
        """Reset quiz state."""
        self.quiz_active = False
        self.quiz_topic = ""
        self.question_number = 0
        self.score = 0
        self.current_question = ""
    

    def _query_with_fallback_and_citations(self, prompt: str) -> str:
        """
        Query with robust fallback chain: Groq -> Google Gemini -> Deepseek.
        Returns formatted response with citations if available.
        """
        try:
            # Try Groq first via query engine
            response = self.query_engine.query(prompt)
            # Format with citations
            return format_response_with_citations(response)
        except Exception as e:
            # Check if it's a rate limit error using the same logic from tools.py
            error_str = str(e).lower()
            is_rate_limit = ("429" in error_str or 
                           "rate limit" in error_str or 
                           "ratelimiterror" in error_str or
                           "quota" in error_str or
                           "limit exceeded" in error_str)
            
            if is_rate_limit:
                print("⚠️ Groq rate limit hit. Using robust fallback chain...")
                # Use the new robust fallback from tools.py
                result = _query_with_fallback(self.query_engine, prompt, use_fallbacks=True)
                
                # Try to add citations even for fallback responses
                # Get relevant context from the query engine
                try:
                    if hasattr(self.query_engine, 'retriever'):
                        retriever = self.query_engine.retriever
                        nodes = retriever.retrieve(prompt)
                        nodes = nodes[:3]  # Limit to top 3 sources
                        if nodes:
                            sources = []
                            for node in nodes:
                                page = node.metadata.get("page_label", "Unknown")
                                file = node.metadata.get("file_name", "Textbook")
                                sources.append(f"{file} (Pg. {page})")
                            
                            if sources:
                                unique_sources = list(set(sources))
                                result += "\n\n**Sources:** " + ", ".join(unique_sources)
                except Exception as citation_error:
                    print(f"⚠️ Could not add citations to fallback response: {citation_error}")
                
                return result
            else:
                # Re-raise other errors
                return f"Error processing your question: {str(e)}"

    def _handle_non_quiz(self, message: str) -> str:
        """Handle non-quiz conversations using LLM and tools."""
        # Use query engine with fallback and citations
        return self._query_with_fallback_and_citations(message)
    
    def chat(self, message: str) -> Any:
        """
        Main chat interface. Returns an object with .response attribute
        to maintain compatibility with existing code.
        """
        # Check if user wants to start a quiz
        topic = self._extract_topic(message)
        if topic and not self.quiz_active:
            response_text = self._start_quiz(topic)
        
        # Check if user is answering a quiz question
        elif self.quiz_active and self._is_quiz_answer(message):
            response_text = self._process_answer(message.upper())
        
        # Check if user wants to explicitly continue quiz
        elif self.quiz_active and "next" in message.lower() and "question" in message.lower():
            if self.question_number == 0:
                response_text = self._generate_question()
            else:
                response_text = "Please answer the current question first."
        
        # Check if user wants to cancel quiz
        elif self.quiz_active and ("stop" in message.lower() or "cancel" in message.lower()):
            response_text = f"Quiz cancelled. Final score: {self.score} out of {self.question_number-1}."
            self._reset_quiz()
        
        # Handle non-quiz conversation
        else:
            response_text = self._handle_non_quiz(message)
        
        # Return object with .response attribute for compatibility
        class SimpleResponse:
            def __init__(self, text):
                self.response = text
                self.source_nodes = []  # For compatibility with format_response_with_citations
        
        return SimpleResponse(response_text)

def initialize_agent_for_ui(query_engine, api_key, previous_questions=[]):
    """
    Initializes the CustomQuizAgent.
    """
    return CustomQuizAgent(query_engine, api_key, previous_questions)

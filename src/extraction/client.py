import json
import re
import time
from typing import Type, TypeVar, Optional, List, Dict
from pydantic import BaseModel, ValidationError
import ollama  
from dotenv import load_dotenv

load_dotenv()

T = TypeVar("T", bound=BaseModel)

class ExtractionClient:
    def __init__(self, model_name: str = "qwen2.5:7b"):
        # No API Token needed for local Ollama
        self.model = model_name
        # Check if model exists (optional, but good for debugging)
        try:
            ollama.show(self.model)
        except ollama.ResponseError:
            print(f"⚠️ Model '{self.model}' not found. Please run 'ollama pull {self.model}'")

    def clean_json_string(self, text: str) -> str:
        """
        Removes markdown code blocks (```json ... ```) if the model adds them.
        Even with format='json', some models still wrap the output in markdown.
        """
        text = text.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(json)?", "", text)
        if text.endswith("```"):
            text = re.sub(r"```$", "", text)
        return text.strip()

    def extract(self, text: str, schema: Type[T], max_retries: int = 3) -> Optional[T]:
        """
        Extracts structured data using Ollama.
        Uses native format='json' and a retry/repair loop.
        """
        # 1. Generate the JSON schema from the Pydantic model
        json_schema = json.dumps(schema.model_json_schema(), indent=2)

        # 2. Construct the System Prompt (Kept your specific Rules)
        system_prompt = f"""
        You are a precise Knowledge Graph Extractor.
        Your goal is to extract structured information from the provided text.
        
        You MUST output a valid JSON object that strictly matches this schema:
        {json_schema}
        
        RULES:
        1. Extract Subject-Predicate-Object triples.
        2. Output ONLY the JSON. No preamble, no markdown formatting, no explanations.
        3. If a field is missing in the text, omit it or use null/empty list as per schema.
        4. Ensure the 'Object' is never empty.
        5. Extract verbatim excerpts for evidence.
        6. HANDLING INTRANSITIVE VERBS (No Object):
           - If a sentence says "The build failed", DO NOT extract (S: Build, P: failed, O: null).
           - INSTEAD, extract (S: Build, P: status, O: failed).
           - If a sentence says "Harrison approved", extract (S: Harrison, P: action, O: approved).
        """

        messages: List[Dict[str, str]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here is the text to analyze:\n\n{text}"}
        ]

        # 3. Retry Loop
        for attempt in range(max_retries + 1):
            try:
                # --- OLLAMA CALL ---
                response = ollama.chat(
                    model=self.model,
                    messages=messages,
                    format='json',  # <--- Forces JSON mode
                    options={
                        'temperature': 0.1, # Low temp for stability
                        'num_ctx': 4096     # Context window size
                    }
                )
                
                # Ollama response structure
                raw_content = response['message']['content']
                cleaned_json = self.clean_json_string(raw_content)
                
                # Try Parsing JSON
                try:
                    data_dict = json.loads(cleaned_json)
                except json.JSONDecodeError:
                    raise ValueError(f"Output was not valid JSON. Raw: {raw_content[:50]}...")

                # Try Validating Schema
                validated_obj = schema.model_validate(data_dict)
                
                # If successful:
                if attempt > 0:
                    print(f"✅ Recovery successful on attempt {attempt+1}")
                return validated_obj

            except (ValidationError, ValueError) as e:
                print(f"Attempt {attempt+1}/{max_retries+1} failed: {e}")
                
                if attempt == max_retries:
                    print("Max retries reached. Skipping.")
                    return None
                
                # Add context to history for repair
                messages.append({"role": "assistant", "content": raw_content})
                
                error_feedback = f"""
                Your previous output was invalid. 
                Error: {str(e)}
                
                Please fix the JSON based on this error. Output ONLY the corrected JSON.
                """
                messages.append({"role": "user", "content": error_feedback})
                
                # Short pause (optional for local, but good practice)
                time.sleep(0.5)
                
        return None
"""
llm.py — LLM-assisted query generation with rule-based combinatorial fallback.
Supports OpenAI, Gemini, and Local (Ollama) endpoints.
"""

import os
import json
import logging
import random
import requests

logger = logging.getLogger(__name__)

# List of combinatorial terms for the rule-based fallback
OBJECTS = ["vape", "e-cigarette", "disposable vape", "vape pen", "electronic cigarette", "elf bar", "lost mary"]
STATES = ["discarded", "broken", "lost", "litter", "trash", "waste", "rubbish", "garbage"]
SURFACES = ["ground", "pavement", "sidewalk", "grass", "mud", "curb", "park path", "roadside", "street gutter"]
CONTEXTS = ["outdoors", "public park", "street", "UK"]

HARD_NEGATIVES = [
    "pen on pavement",
    "cigarette butt on ground",
    "lighter on pavement",
    "stick on grass path",
    "plastic wrapper on ground",
    "small battery on pavement",
    "cable piece on floor",
    "straw on ground outdoors",
    "marker pen on ground",
    "inhaler on ground",
    "lip balm tube ground",
    "glue stick pavement"
]


def generate_rule_based_queries(category: str, prompt: str = "") -> dict[str, list[str]]:
    """
    Generate structured queries using combinations of terms.
    If a prompt is provided, it extracts key terms to bias the suggestions.
    """
    # Parse words from prompt to steer recommendations if possible
    prompt_words = [w.lower() for w in prompt.split() if len(w) > 3]
    
    selected_objects = [o for o in OBJECTS if any(w in o or o in w for w in prompt_words)] or OBJECTS
    selected_states = [s for s in STATES if any(w in s or s in w for w in prompt_words)] or STATES
    selected_surfaces = [sf for sf in SURFACES if any(w in sf or sf in w for w in prompt_words)] or SURFACES
    selected_contexts = [c for c in CONTEXTS if any(w in c or c in w for w in prompt_words)] or CONTEXTS

    def pick_random(lst, count=4):
        # Deterministic shuffle to make it feel rich but stable
        rng = random.Random(hash(prompt + category) if prompt else 42)
        shuffled = list(lst)
        rng.shuffle(shuffled)
        return shuffled[:count]

    # 1. Broad queries
    broad = []
    for obj in pick_random(selected_objects, 3):
        for state in pick_random(selected_states, 2):
            broad.append(f"{state} {obj}")
            
    # 2. Environment-specific
    env = []
    for obj in pick_random(selected_objects, 2):
        for state in pick_random(selected_states, 2):
            for surf in pick_random(selected_surfaces, 2):
                env.append(f"{state} {obj} on {surf}")
                
    # 3. Object-state-specific
    state_spec = []
    state_adjectives = ["broken", "crushed", "damaged", "smashed", "discarded"]
    for adj in pick_random(state_adjectives, 2):
        for obj in pick_random(selected_objects, 2):
            for surf in pick_random(selected_surfaces, 2):
                state_spec.append(f"{adj} {obj} on {surf}")

    # 4. UK / Public space
    uk_spec = []
    for obj in pick_random(selected_objects, 2):
        for state in pick_random(selected_states, 2):
            for ctx in pick_random(selected_contexts, 2):
                uk_spec.append(f"{state} {obj} {ctx}")

    # 5. Synonym queries
    synonyms = []
    vaporizer_terms = ["disposable vaporizer", "electronic cigarette", "e-cig waste", "crystal bar", "vaping device"]
    for term in pick_random(vaporizer_terms, 3):
        for state in pick_random(selected_states, 2):
            synonyms.append(f"{state} {term}")

    # 6. Hard-negatives
    hard_neg = pick_random(HARD_NEGATIVES, 6)

    # Filter down and deduplicate
    return {
        "broad_queries": sorted(list(set(broad)))[:5],
        "environment_specific_queries": sorted(list(set(env)))[:5],
        "object_state_specific_queries": sorted(list(set(state_spec)))[:5],
        "uk_public_space_queries": sorted(list(set(uk_spec)))[:5],
        "synonym_queries": sorted(list(set(synonyms)))[:5],
        "hard_negative_queries": sorted(list(set(hard_neg)))[:5],
    }


def call_openai_api(api_key: str, system_prompt: str, user_prompt: str) -> dict | None:
    """Helper to query OpenAI chat completions API."""
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7,
        "response_format": {"type": "json_object"}
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=20)
        response.raise_for_status()
        res_json = response.json()
        content = res_json["choices"][0]["message"]["content"]
        return json.loads(content)
    except Exception as e:
        logger.error(f"OpenAI API call failed: {e}")
        return None


def call_gemini_api(api_key: str, system_prompt: str, user_prompt: str) -> dict | None:
    """Helper to query Google Gemini generateContent API."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
    headers = {
        "Content-Type": "application/json"
    }
    full_prompt = f"{system_prompt}\n\nUser Input: {user_prompt}"
    payload = {
        "contents": [{
            "parts": [{"text": full_prompt}]
        }]
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=20)
        response.raise_for_status()
        res_json = response.json()
        text = res_json["candidates"][0]["content"]["parts"][0]["text"]
        
        # Clean markdown wrappers if any
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
            
        return json.loads(text.strip())
    except Exception as e:
        logger.error(f"Gemini API call failed: {e}")
        return None


def call_local_api(api_base: str, system_prompt: str, user_prompt: str) -> dict | None:
    """Helper to query a local OpenAI-compatible API."""
    url = f"{api_base.rstrip('/')}/chat/completions"
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama3",  # default local model
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=25)
        response.raise_for_status()
        res_json = response.json()
        content = res_json["choices"][0]["message"]["content"]
        
        # Clean markdown wrappers if any
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
            
        return json.loads(content.strip())
    except Exception as e:
        logger.error(f"Local API call failed: {e}")
        return None


def generate_queries(
    provider: str,
    category: str,
    user_prompt: str,
    existing_queries: dict[str, list[str]] = None,
) -> tuple[dict[str, list[str]], str]:
    """
    Generate search queries based on the chosen provider.
    Returns:
        (dictionary of grouped queries, mode_used_string)
    """
    # Build current state context for LLM
    current_queries_str = ""
    if existing_queries:
        current_queries_str = json.dumps(existing_queries, indent=2)

    system_prompt = f"""You are a search query optimization assistant helping to curate a machine learning dataset of vape/e-cigarette litter detection (especially for overhead, drone, or UAV imagery).
Your task is to generate highly effective Bing Image search queries that yield realistic, non-studio, non-product-photo images.

Category: {category}

Here is the user's description of what they want:
"{user_prompt}"

Here are the existing queries in the dataset config:
{current_queries_str}

Please generate 4 to 6 fresh, precise search queries for each of the following 6 query strategies:
1. broad_queries: Simple, general high-level terms (e.g. "discarded vape").
2. environment_specific_queries: Incorporating surface contexts (e.g. "vape litter on grass", "electronic cigarette street gutter").
3. object_state_specific_queries: Specifying physical conditions (e.g. "broken disposable vape on pavement", "crushed elf bar").
4. uk_public_space_queries: Focusing on UK public areas (e.g. "vape rubbish UK park", "disposable vape London sidewalk").
5. synonym_queries: Using alternative terminology (e.g. "e-cig waste outdoors", "vaporizer trash").
6. hard_negative_queries: Confusable non-vape items on the ground (e.g. "cigarette butt pavement", "lighter ground outdoor", "marker pen grass").

CRITICAL INSTRUCTIONS:
- Avoid overly broad product photos like "disposable vape" or "elf bar vape" alone. Always anchor them to discarded, trash, or outdoor environments.
- Respond ONLY with a valid JSON block containing exactly the 6 keys listed above. Do not add any conversational text or explanation outside the JSON.

Expected JSON output format:
{{
  "broad_queries": ["query1", "query2", ...],
  "environment_specific_queries": ["query1", "query2", ...],
  "object_state_specific_queries": ["query1", "query2", ...],
  "uk_public_space_queries": ["query1", "query2", ...],
  "synonym_queries": ["query1", "query2", ...],
  "hard_negative_queries": ["query1", "query2", ...]
}}
"""

    prompt = f"Suggest queries for category '{category}' based on user target: '{user_prompt}'"

    # Match provider and keys
    if provider == "OpenAI":
        api_key = os.environ.get("OPENAI_API_KEY")
        if api_key:
            res = call_openai_api(api_key, system_prompt, prompt)
            if res:
                return res, "OpenAI API"
            
    elif provider == "Gemini":
        api_key = os.environ.get("GEMINI_API_KEY")
        if api_key:
            res = call_gemini_api(api_key, system_prompt, prompt)
            if res:
                return res, "Gemini API"
            
    elif provider == "Local":
        api_base = os.environ.get("LOCAL_API_BASE", "http://localhost:11434/v1")
        res = call_local_api(api_base, system_prompt, prompt)
        if res:
            return res, f"Local API ({api_base})"

    # Graceful degradation / Fallback
    fallback_res = generate_rule_based_queries(category, user_prompt)
    mode = "Rule-based Fallback Generator"
    if provider != "None":
        mode = f"Rule-based Fallback (due to missing key/error for {provider})"
        
    return fallback_res, mode

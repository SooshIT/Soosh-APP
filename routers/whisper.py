from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from openai import OpenAI
import tempfile
import os
import json
from typing import Optional
from pydantic import BaseModel
import uuid
from datetime import datetime
import shutil

router = APIRouter()

def load_config():
    try:
        with open("config.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="config.json file not found")
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid JSON in config.json")

def load_categories_context():
    try:
        with open("categories_context.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="categories_context.json file not found")
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid JSON in categories_context.json")

config = load_config()
client = OpenAI(api_key=config.get("openai_api_key"))

class TextRequest(BaseModel):
    text: str

class CategorySuggestionRequest(BaseModel):
    text: str
    max_suggestions: int = 5

class UserProfileRequest(BaseModel):
    user_info: str  # Initial user information (from transcription or text)
    user_id: Optional[str] = None
    additional_details: Optional[dict] = {}

class UserProfileResponse(BaseModel):
    matched_categories: list
    follow_up_questions: list
    confidence_score: float
    user_profile_summary: str

class FollowUpRequest(BaseModel):
    user_id: str
    responses: dict  # User responses to follow-up questions
    original_profile: dict

def save_audio_file(file_content: bytes, original_filename: str) -> str:
    """Save audio file to uploads/audio directory and return the saved filename"""
    file_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    extension = original_filename.split('.')[-1] if '.' in original_filename else 'wav'
    saved_filename = f"{timestamp}_{file_id}.{extension}"
    saved_path = f"uploads/audio/{saved_filename}"

    os.makedirs("uploads/audio", exist_ok=True)
    with open(saved_path, "wb") as f:
        f.write(file_content)

    return saved_path

def save_text_file(text: str, source: str = "text_input") -> str:
    """Save text to uploads/text directory and return the saved filename"""
    file_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_filename = f"{timestamp}_{file_id}_{source}.txt"
    saved_path = f"uploads/text/{saved_filename}"

    os.makedirs("uploads/text", exist_ok=True)
    with open(saved_path, "w", encoding="utf-8") as f:
        f.write(text)

    return saved_path

@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    model: str = Form(default="whisper-1"),
    language: Optional[str] = Form(default=None),
    prompt: Optional[str] = Form(default=None),
    response_format: str = Form(default="json"),
    temperature: float = Form(default=0)
):
    if file.content_type and not file.content_type.startswith("audio/"):
        # Also accept common file extensions even if content_type is missing/wrong
        allowed_extensions = ['.wav', '.mp3', '.mp4', '.m4a', '.flac', '.ogg', '.webm']
        if not any(file.filename.lower().endswith(ext) for ext in allowed_extensions):
            raise HTTPException(status_code=400, detail="File must be an audio file")

    try:
        # Read and save the audio file
        content = await file.read()
        saved_audio_path = save_audio_file(content, file.filename)

        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file.filename.split('.')[-1]}") as tmp_file:
            tmp_file.write(content)
            tmp_file_path = tmp_file.name

        with open(tmp_file_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                language=language,
                prompt=prompt,
                response_format=response_format,
                temperature=temperature
            )

        os.unlink(tmp_file_path)

        # Save the transcribed text
        saved_text_path = save_text_file(transcript.text, "transcription")

        if response_format == "json":
            return {
                "text": transcript.text,
                "audio_saved_path": saved_audio_path,
                "text_saved_path": saved_text_path
            }
        else:
            return {
                "transcript": transcript,
                "audio_saved_path": saved_audio_path,
                "text_saved_path": saved_text_path
            }

    except Exception as e:
        if 'tmp_file_path' in locals():
            try:
                os.unlink(tmp_file_path)
            except:
                pass
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

@router.post("/translate")
async def translate_audio(
    file: UploadFile = File(...),
    model: str = Form(default="whisper-1"),
    prompt: Optional[str] = Form(default=None),
    response_format: str = Form(default="json"),
    temperature: float = Form(default=0)
):
    if file.content_type and not file.content_type.startswith("audio/"):
        # Also accept common file extensions even if content_type is missing/wrong
        allowed_extensions = ['.wav', '.mp3', '.mp4', '.m4a', '.flac', '.ogg', '.webm']
        if not any(file.filename.lower().endswith(ext) for ext in allowed_extensions):
            raise HTTPException(status_code=400, detail="File must be an audio file")

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file.filename.split('.')[-1]}") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name

        with open(tmp_file_path, "rb") as audio_file:
            translation = client.audio.translations.create(
                model=model,
                file=audio_file,
                prompt=prompt,
                response_format=response_format,
                temperature=temperature
            )

        os.unlink(tmp_file_path)

        if response_format == "json":
            return {"text": translation.text}
        else:
            return {"translation": translation}

    except Exception as e:
        if 'tmp_file_path' in locals():
            try:
                os.unlink(tmp_file_path)
            except:
                pass
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")

@router.post("/process-text")
async def process_text(request: TextRequest):
    """
    Simple text processing endpoint - saves and returns the text
    Can be extended to add text processing features like summarization, etc.
    """
    saved_text_path = save_text_file(request.text, "text_input")
    return {
        "text": request.text,
        "processed": True,
        "text_saved_path": saved_text_path
    }

@router.post("/process")
async def process_audio_or_text(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    model: str = Form(default="whisper-1"),
    language: Optional[str] = Form(default=None),
    prompt: Optional[str] = Form(default=None),
    response_format: str = Form(default="json"),
    temperature: float = Form(default=0)
):
    """
    Unified endpoint that accepts either audio file or text input
    """
    if not file and not text:
        raise HTTPException(status_code=400, detail="Either file or text must be provided")

    if file and text:
        raise HTTPException(status_code=400, detail="Provide either file or text, not both")

    # Handle text input
    if text:
        saved_text_path = save_text_file(text, "text_input")
        return {
            "text": text,
            "source": "text_input",
            "text_saved_path": saved_text_path
        }

    # Handle audio file input
    if file.content_type and not file.content_type.startswith("audio/"):
        # Also accept common file extensions even if content_type is missing/wrong
        allowed_extensions = ['.wav', '.mp3', '.mp4', '.m4a', '.flac', '.ogg', '.webm']
        if not any(file.filename.lower().endswith(ext) for ext in allowed_extensions):
            raise HTTPException(status_code=400, detail="File must be an audio file")

    try:
        # Read and save the audio file
        content = await file.read()
        saved_audio_path = save_audio_file(content, file.filename)

        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file.filename.split('.')[-1]}") as tmp_file:
            tmp_file.write(content)
            tmp_file_path = tmp_file.name

        with open(tmp_file_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                language=language,
                prompt=prompt,
                response_format=response_format,
                temperature=temperature
            )

        os.unlink(tmp_file_path)

        # Save the transcribed text
        saved_text_path = save_text_file(transcript.text, "transcription")

        if response_format == "json":
            return {
                "text": transcript.text,
                "source": "audio_transcription",
                "audio_saved_path": saved_audio_path,
                "text_saved_path": saved_text_path
            }
        else:
            return {
                "transcript": transcript,
                "source": "audio_transcription",
                "audio_saved_path": saved_audio_path,
                "text_saved_path": saved_text_path
            }

    except Exception as e:
        if 'tmp_file_path' in locals():
            try:
                os.unlink(tmp_file_path)
            except:
                pass
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

@router.post("/suggest-categories")
async def suggest_categories(request: CategorySuggestionRequest):
    """
    Use OpenAI to suggest relevant categories and subcategories based on transcribed text
    """
    try:
        categories_data = load_categories_context()

        # Create a formatted context of categories for the prompt
        categories_context = "Available categories and subcategories:\n\n"

        for category in categories_data["all_categories"]:
            main_cat = category.get("Main Category", "")
            sub_cat = category.get("Sub-Categories", "")
            examples = category.get("Examples / Specifics", "")

            if main_cat:
                categories_context += f"Main Category: {main_cat}\n"
            if sub_cat:
                categories_context += f"Sub-Category: {sub_cat}\n"
            if examples:
                categories_context += f"Examples: {examples}\n"
            categories_context += "\n"

        prompt = f"""Based on the following text, suggest the most relevant categories and subcategories from the available options.

Text to analyze: "{request.text}"

{categories_context}

Please analyze the text and suggest up to {request.max_suggestions} most relevant category combinations. For each suggestion, provide:
1. Main Category
2. Sub-Category (if applicable)
3. Confidence score (1-10)
4. Brief explanation of why this category matches

Format your response as JSON with this structure:
{{
  "suggestions": [
    {{
      "main_category": "Category Name",
      "sub_category": "Sub-Category Name",
      "confidence": 8,
      "explanation": "Brief explanation"
    }}
  ]
}}"""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that analyzes text and suggests relevant service categories."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1000
        )

        try:
            suggestions = json.loads(response.choices[0].message.content)
            return {
                "text": request.text,
                "suggestions": suggestions["suggestions"],
                "total_suggestions": len(suggestions["suggestions"])
            }
        except json.JSONDecodeError:
            # If JSON parsing fails, return raw response
            return {
                "text": request.text,
                "raw_response": response.choices[0].message.content,
                "error": "Failed to parse JSON response"
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Category suggestion failed: {str(e)}")

@router.post("/analyze-user-profile")
async def analyze_user_profile(request: UserProfileRequest):
    """
    Analyze user information to match them with relevant categories and generate follow-up questions
    """
    try:
        categories_data = load_categories_context()

        # Create categories context for AI analysis
        categories_list = []
        for category in categories_data["all_categories"]:
            main_cat = category.get("Main Category", "")
            sub_cat = category.get("Sub-Categories", "")
            examples = category.get("Examples / Specifics", "")

            if main_cat:
                categories_list.append({
                    "main": main_cat,
                    "sub": sub_cat,
                    "examples": examples
                })

        categories_context = json.dumps(categories_list, indent=2)

        prompt = f"""Analyze the following user information and match them to relevant service categories. Then generate personalized follow-up questions to better understand their profile.

User Information: "{request.user_info}"

Available Categories:
{categories_context}

Please analyze and provide:

1. MATCHED CATEGORIES: Find the top 3-5 most relevant categories for this user based on their information
2. FOLLOW-UP QUESTIONS: Generate 5-7 specific questions to learn more about their:
   - Hobbies and interests
   - Experience level and skills
   - Preferences and likes
   - Dislikes and limitations
   - Goals and aspirations
3. CONFIDENCE SCORE: Rate your confidence in the category matching (0-1)
4. PROFILE SUMMARY: Brief summary of the user's apparent interests/skills

Format response as JSON:
{{
  "matched_categories": [
    {{
      "main_category": "Category Name",
      "sub_category": "Sub Category",
      "confidence": 0.85,
      "reason": "Why this matches"
    }}
  ],
  "follow_up_questions": [
    {{
      "question": "What specific aspects of [topic] interest you most?",
      "category": "hobbies",
      "purpose": "To understand depth of interest"
    }}
  ],
  "confidence_score": 0.8,
  "user_profile_summary": "Brief summary of user interests and skills"
}}"""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an expert user profiling assistant that matches people to relevant service categories and generates insightful follow-up questions."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.4,
            max_tokens=1500
        )

        try:
            analysis = json.loads(response.choices[0].message.content)

            # Generate user ID if not provided
            user_id = request.user_id or str(uuid.uuid4())

            # Save user profile for follow-up
            profile_data = {
                "user_id": user_id,
                "original_info": request.user_info,
                "analysis": analysis,
                "timestamp": datetime.now().isoformat()
            }

            save_text_file(json.dumps(profile_data, indent=2), f"user_profile_{user_id}")

            return {
                "user_id": user_id,
                "matched_categories": analysis["matched_categories"],
                "follow_up_questions": analysis["follow_up_questions"],
                "confidence_score": analysis["confidence_score"],
                "user_profile_summary": analysis["user_profile_summary"],
                "next_step": "Answer the follow-up questions to get more personalized category matching"
            }

        except json.JSONDecodeError:
            return {
                "user_id": request.user_id or str(uuid.uuid4()),
                "raw_response": response.choices[0].message.content,
                "error": "Failed to parse JSON response"
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"User profile analysis failed: {str(e)}")

@router.post("/refine-user-profile")
async def refine_user_profile(request: FollowUpRequest):
    """
    Refine user profile based on their responses to follow-up questions
    """
    try:
        categories_data = load_categories_context()

        # Load original profile
        try:
            profile_file = f"uploads/text/user_profile_{request.user_id}.txt"
            with open(profile_file, "r", encoding="utf-8") as f:
                original_profile = json.loads(f.read())
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="Original user profile not found")

        categories_context = json.dumps([{
            "main": cat.get("Main Category", ""),
            "sub": cat.get("Sub-Categories", ""),
            "examples": cat.get("Examples / Specifics", "")
        } for cat in categories_data["all_categories"]], indent=2)

        prompt = f"""Based on the original user information and their detailed responses, provide a refined category matching and user profile.

Original User Info: "{original_profile['original_info']}"

User's Detailed Responses:
{json.dumps(request.responses, indent=2)}

Available Categories:
{categories_context}

Previous Analysis:
{json.dumps(original_profile['analysis'], indent=2)}

Now provide a REFINED analysis with:
1. Updated category matches (more accurate based on detailed responses)
2. Detailed user profile with skills, interests, experience levels
3. Recommendations for services they might offer or seek
4. Personality insights that affect service preferences

Format as JSON:
{{
  "refined_categories": [
    {{
      "main_category": "Category",
      "sub_category": "Sub Category",
      "confidence": 0.95,
      "user_role": "provider/seeker/both",
      "experience_level": "beginner/intermediate/advanced",
      "specific_skills": ["skill1", "skill2"]
    }}
  ],
  "detailed_profile": {{
    "interests": ["interest1", "interest2"],
    "skills": ["skill1", "skill2"],
    "experience_level": "Overall assessment",
    "preferences": ["pref1", "pref2"],
    "dislikes": ["dislike1", "dislike2"],
    "goals": ["goal1", "goal2"]
  }},
  "service_recommendations": {{
    "can_provide": ["service1", "service2"],
    "might_seek": ["service1", "service2"]
  }},
  "personality_insights": "Brief personality assessment affecting service style"
}}"""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an expert user profiling system that creates detailed user profiles for service matching."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000
        )

        try:
            refined_analysis = json.loads(response.choices[0].message.content)

            # Save refined profile
            refined_profile = {
                "user_id": request.user_id,
                "original_info": original_profile['original_info'],
                "user_responses": request.responses,
                "refined_analysis": refined_analysis,
                "timestamp": datetime.now().isoformat()
            }

            save_text_file(json.dumps(refined_profile, indent=2), f"refined_profile_{request.user_id}")

            return {
                "user_id": request.user_id,
                "refined_categories": refined_analysis["refined_categories"],
                "detailed_profile": refined_analysis["detailed_profile"],
                "service_recommendations": refined_analysis["service_recommendations"],
                "personality_insights": refined_analysis["personality_insights"],
                "status": "Profile analysis complete"
            }

        except json.JSONDecodeError:
            return {
                "user_id": request.user_id,
                "raw_response": response.choices[0].message.content,
                "error": "Failed to parse JSON response"
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Profile refinement failed: {str(e)}")
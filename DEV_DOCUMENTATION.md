# Soosh Developer Documentation

## User Profiling & Category Matching System

This document covers the complete user profiling workflow that analyzes user information, matches them to service categories, and generates personalized follow-up questions.

## Table of Contents
- [Overview](#overview)
- [Architecture](#architecture)
- [API Endpoints](#api-endpoints)
- [Workflows](#workflows)
- [Data Models](#data-models)
- [Examples](#examples)
- [Error Handling](#error-handling)
- [File Storage](#file-storage)

## Overview

The system provides intelligent user profiling using:
- **Whisper API**: Audio transcription
- **OpenAI GPT-3.5**: Category matching and profile analysis
- **Category Tree**: 101+ predefined service categories from Excel
- **Dynamic Questioning**: Personalized follow-up questions

## Architecture

```
Audio/Text Input → Transcription → Profile Analysis → Follow-up Questions → Refined Profile
     ↓               ↓              ↓                    ↓                   ↓
  Whisper API    Text Processing   OpenAI Analysis    User Responses    Final Categorization
```

## API Endpoints

### 1. Audio/Text Processing

#### `/process` (POST)
Process audio file or text input
- **Input**: Audio file OR text string
- **Output**: Transcribed text + file paths
- **Use Case**: Initial input processing

#### `/transcribe` (POST)
Audio-only transcription
- **Input**: Audio file
- **Output**: Transcribed text only

### 2. User Profiling System

#### `/analyze-user-profile` (POST)
Initial user analysis and category matching
- **Input**: User information text
- **Output**: Matched categories + follow-up questions
- **Purpose**: First-pass analysis with personalized questions

#### `/refine-user-profile` (POST)
Refined analysis based on user responses
- **Input**: User ID + responses to follow-up questions
- **Output**: Detailed profile with service recommendations
- **Purpose**: Final categorization and profile completion

#### `/suggest-categories` (POST)
Simple category suggestion (legacy)
- **Input**: Text to analyze
- **Output**: Category suggestions with confidence scores

## Workflows

### Complete User Profiling Workflow

```mermaid
flowchart TD
    A[User Input: Audio/Text] --> B[/process endpoint]
    B --> C[Transcribed Text]
    C --> D[/analyze-user-profile]
    D --> E[Initial Categories + Follow-up Questions]
    E --> F[User Answers Questions]
    F --> G[/refine-user-profile]
    G --> H[Final User Profile + Service Recommendations]
```

### Workflow Steps:

1. **Input Processing**
   - Audio → Whisper transcription
   - Text → Direct processing

2. **Initial Analysis**
   - Match user to 3-5 relevant categories
   - Generate 5-7 personalized questions
   - Save initial profile

3. **Profile Refinement**
   - Analyze user responses
   - Create detailed profile
   - Recommend services (provider/seeker)

## Data Models

### UserProfileRequest
```python
{
    "user_info": "string",          # User description/transcription
    "user_id": "string",            # Optional, generated if not provided
    "additional_details": {}        # Optional extra data
}
```

### UserProfileResponse
```python
{
    "user_id": "string",
    "matched_categories": [
        {
            "main_category": "string",
            "sub_category": "string",
            "confidence": 0.85,
            "reason": "string"
        }
    ],
    "follow_up_questions": [
        {
            "question": "string",
            "category": "hobbies|experience|preferences|goals",
            "purpose": "string"
        }
    ],
    "confidence_score": 0.8,
    "user_profile_summary": "string"
}
```

### FollowUpRequest
```python
{
    "user_id": "string",
    "responses": {
        "hobbies": "string",
        "experience": "string",
        "preferences": "string",
        "dislikes": "string",
        "goals": "string"
    },
    "original_profile": {}
}
```

### Refined Profile Response
```python
{
    "user_id": "string",
    "refined_categories": [
        {
            "main_category": "string",
            "sub_category": "string",
            "confidence": 0.95,
            "user_role": "provider|seeker|both",
            "experience_level": "beginner|intermediate|advanced",
            "specific_skills": ["skill1", "skill2"]
        }
    ],
    "detailed_profile": {
        "interests": ["interest1", "interest2"],
        "skills": ["skill1", "skill2"],
        "experience_level": "string",
        "preferences": ["pref1", "pref2"],
        "dislikes": ["dislike1", "dislike2"],
        "goals": ["goal1", "goal2"]
    },
    "service_recommendations": {
        "can_provide": ["service1", "service2"],
        "might_seek": ["service1", "service2"]
    },
    "personality_insights": "string"
}
```

## Examples

### Example 1: Complete Workflow

```bash
# Step 1: Initial Analysis
curl -X POST "http://localhost:8000/analyze-user-profile" \
  -H "Content-Type: application/json" \
  -d '{
    "user_info": "I am a professional photographer with 8 years experience. I specialize in wedding photography but also teach photography workshops on weekends."
  }'

# Response:
{
    "user_id": "abc123",
    "matched_categories": [
        {
            "main_category": "Creativity & Arts",
            "sub_category": "Photography & Media",
            "confidence": 0.95,
            "reason": "Professional photographer with teaching experience"
        },
        {
            "main_category": "Education & Tutoring",
            "sub_category": "Creative Skills",
            "confidence": 0.8,
            "reason": "Teaches photography workshops"
        }
    ],
    "follow_up_questions": [
        {
            "question": "What specific photography styles do you enjoy most besides weddings?",
            "category": "hobbies",
            "purpose": "Understand breadth of photography interests"
        },
        {
            "question": "What level of students do you prefer teaching - beginners, intermediate, or advanced?",
            "category": "preferences",
            "purpose": "Determine teaching preference"
        }
    ],
    "confidence_score": 0.87
}
```

```bash
# Step 2: Refined Analysis
curl -X POST "http://localhost:8000/refine-user-profile" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "abc123",
    "responses": {
        "photography_styles": "I love portrait, landscape, and event photography. Recently getting into drone photography",
        "teaching_preference": "I prefer teaching beginners and intermediate students. I enjoy seeing their progress",
        "equipment": "I use Canon 5D Mark IV, various lenses, professional lighting equipment",
        "availability": "Weekends for workshops, weekday evenings for editing sessions",
        "goals": "Want to expand online course offerings and maybe start a photography mentorship program"
    }
  }'

# Response:
{
    "refined_categories": [
        {
            "main_category": "Creativity & Arts",
            "sub_category": "Photography & Media",
            "confidence": 0.98,
            "user_role": "provider",
            "experience_level": "advanced",
            "specific_skills": ["wedding photography", "portrait photography", "drone photography", "photo editing"]
        }
    ],
    "service_recommendations": {
        "can_provide": [
            "Wedding Photography Services",
            "Portrait Photography Sessions",
            "Photography Workshops",
            "Online Photography Courses",
            "Photo Editing Services",
            "Drone Photography"
        ],
        "might_seek": [
            "Business Development Coaching",
            "Online Course Platform Setup",
            "Marketing Strategy Consultation"
        ]
    }
}
```

### Example 2: Audio-First Workflow

```bash
# Step 1: Process Audio
curl -X POST "http://localhost:8000/process" \
  -F "file=@user_intro.mp3"

# Step 2: Use transcribed text
curl -X POST "http://localhost:8000/analyze-user-profile" \
  -H "Content-Type: application/json" \
  -d '{
    "user_info": "Hi, my name is Sarah. I have been coding for about 3 years now, mainly in Python and JavaScript. I really enjoy teaching programming concepts to beginners and I have been volunteering at local coding bootcamps. I also love baking and often make custom cakes for friends and family events."
  }'
```

## Error Handling

### Common Error Responses

```python
# 404 - Profile not found
{
    "detail": "Original user profile not found"
}

# 500 - OpenAI API Error
{
    "detail": "User profile analysis failed: OpenAI API error"
}

# 500 - File System Error
{
    "detail": "categories_context.json file not found"
}

# JSON Parse Error
{
    "user_id": "abc123",
    "raw_response": "OpenAI response text",
    "error": "Failed to parse JSON response"
}
```

## File Storage

### Automatic File Storage

The system automatically saves:

1. **Audio Files**: `uploads/audio/TIMESTAMP_UUID.extension`
2. **Transcribed Text**: `uploads/text/TIMESTAMP_UUID_transcription.txt`
3. **User Profiles**: `uploads/text/TIMESTAMP_UUID_user_profile_USERID.txt`
4. **Refined Profiles**: `uploads/text/TIMESTAMP_UUID_refined_profile_USERID.txt`

### Categories Context File

- **File**: `categories_context.json`
- **Source**: Converted from `CategoryTree.xlsx`
- **Structure**: 101+ categories organized by main/sub categories
- **Usage**: OpenAI context for category matching

### File Management Commands

```bash
# Convert Excel to JSON (run when categories change)
python convert_categories.py

# Extract categories from database (if using DB)
python extract_categories.py
```

## Configuration

### Required Files
- `config.json` - OpenAI API key
- `categories_context.json` - Service categories
- Database connection (optional)

### Environment Variables
```json
{
    "openai_api_key": "your-openai-api-key-here"
}
```

## Performance Notes

- **OpenAI Calls**: 2 calls per complete workflow (initial + refined)
- **File I/O**: Automatic saving of all interactions
- **Memory**: Categories loaded once per request
- **Response Time**: ~3-5 seconds per OpenAI call

## Future Enhancements

1. **Caching**: Cache category context in memory
2. **Database Integration**: Store profiles in database
3. **Batch Processing**: Handle multiple users simultaneously
4. **Advanced Analytics**: Profile similarity matching
5. **Real-time Updates**: WebSocket support for live profiling

## Troubleshooting

### Common Issues
1. **Categories file missing**: Run `python convert_categories.py`
2. **OpenAI timeout**: Check API key and network
3. **File permission errors**: Check uploads/ directory permissions
4. **JSON parse errors**: Usually temporary OpenAI response format issues

### Debug Commands
```bash
# Test category conversion
python convert_categories.py

# Check file structure
ls -la uploads/text/

# Test OpenAI connection
curl -X POST "http://localhost:8000/suggest-categories" -H "Content-Type: application/json" -d '{"text": "test"}'
```
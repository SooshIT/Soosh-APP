# Soosh Marketplace API - Complete Documentation

## Base URL
```
http://your-server:8000/api/v1
```

## Overview

The Soosh Marketplace API provides endpoints for managing a service marketplace that connects providers and seekers. The API supports user management, provider profiles, service listings, bookings, and audio transcription capabilities.

---

## Users API - `/users`

### 1. Create User - `POST /users/`

**Description:** Create a new user account

**Request Body:**
```json
{
  "email": "user@example.com",
  "phone": "+1234567890",
  "full_name": "John Doe",
  "has_provider_profile": false,
  "has_seeker_profile": true,
  "primary_mode": "seeker"
}
```

**Response:**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "phone": "+1234567890",
  "full_name": "John Doe",
  "avatar_url": null,
  "has_provider_profile": false,
  "has_seeker_profile": true,
  "primary_mode": "seeker",
  "email_verified": false,
  "phone_verified": false,
  "identity_verified": false,
  "account_status": "active",
  "subscription_tier": "free",
  "created_at": "2024-01-01T00:00:00",
  "updated_at": "2024-01-01T00:00:00"
}
```

### 2. Get User - `GET /users/{user_id}`

**Description:** Get user details by ID

**Response:** Same as Create User response

### 3. Update User - `PUT /users/{user_id}`

**Description:** Update user information

**Request Body:** (All fields optional)
```json
{
  "email": "newemail@example.com",
  "phone": "+0987654321",
  "full_name": "Jane Doe",
  "avatar_url": "https://example.com/avatar.jpg"
}
```

### 4. List Users - `GET /users/`

**Description:** List all active users

**Query Parameters:**
- `skip` (int, default: 0): Number of records to skip
- `limit` (int, default: 100): Maximum records to return

**Response:** Array of user objects

---

## Providers API - `/providers`

### 1. Create Provider Profile - `POST /providers/{user_id}/profile`

**Description:** Create a provider profile for a user

**Request Body:**
```json
{
  "business_name": "John's Services",
  "tagline": "Professional services provider",
  "bio": "Experienced provider with 5+ years",
  "years_experience": 5,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "service_radius_km": 25,
  "offers_remote": true,
  "offers_in_person": true,
  "business_type": "individual"
}
```

**Response:**
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "business_name": "John's Services",
  "tagline": "Professional services provider",
  "bio": "Experienced provider with 5+ years",
  "years_experience": 5,
  "profile_status": "active",
  "profile_completeness": 80,
  "accepting_new_clients": true,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "service_radius_km": 25,
  "offers_remote": true,
  "offers_in_person": true,
  "average_rating": null,
  "total_reviews": 0,
  "total_completed_bookings": 0,
  "created_at": "2024-01-01T00:00:00"
}
```

### 2. Get Provider Profile - `GET /providers/{user_id}/profile`

**Description:** Get provider profile by user ID

### 3. Update Provider Profile - `PUT /providers/{user_id}/profile`

**Description:** Update provider profile

### 4. Search Providers - `GET /providers/`

**Description:** Search for providers with location filtering

**Query Parameters:**
- `latitude` (float, optional): Latitude for location search
- `longitude` (float, optional): Longitude for location search
- `radius_km` (int, default: 25): Search radius in kilometers
- `category_id` (string, optional): Filter by category
- `limit` (int, default: 20): Maximum results
- `skip` (int, default: 0): Records to skip

---

## Categories API - `/categories`

### 1. Create Category - `POST /categories/`

**Description:** Create a new service category

**Request Body:**
```json
{
  "parent_id": "uuid or null",
  "category_name": "Home Services",
  "category_slug": "home-services",
  "level": 1,
  "icon_name": "home",
  "typical_price_range": "$50-150",
  "required_certifications": ["license"],
  "typical_duration_minutes": 120,
  "keywords": ["home", "repair", "maintenance"]
}
```

### 2. List Categories - `GET /categories/`

**Description:** List categories with optional filtering

**Query Parameters:**
- `parent_id` (string, optional): Filter by parent category
- `level` (int, optional): Filter by category level

### 3. Get Category - `GET /categories/{category_id}`

**Description:** Get category details by ID

---

## Services API - `/services`

### 1. Create Service - `POST /services/?provider_user_id={user_id}`

**Description:** Create a new service offering

**Request Body:**
```json
{
  "category_id": "uuid",
  "service_name": "Home Cleaning",
  "service_description": "Professional home cleaning service",
  "pricing_type": "fixed",
  "price_amount": 100.00,
  "price_currency": "USD",
  "delivery_method": "in_person",
  "duration_minutes": 120,
  "max_distance_km": 25,
  "instant_book": true,
  "cancellation_policy": "24_hours"
}
```

### 2. Get Service - `GET /services/{service_id}`

**Description:** Get service details by ID

### 3. Get Provider Services - `GET /services/provider/{provider_user_id}`

**Description:** Get all services for a provider

**Query Parameters:**
- `active_only` (bool, default: true): Show only active services

### 4. Update Service - `PUT /services/{service_id}`

**Description:** Update service details

---

## Bookings API - `/bookings`

### 1. Create Booking - `POST /bookings/?seeker_user_id={user_id}`

**Description:** Create a new booking

**Request Body:**
```json
{
  "provider_user_id": "uuid",
  "service_id": "uuid",
  "scheduled_start": "2024-01-15T10:00:00",
  "scheduled_end": "2024-01-15T12:00:00",
  "location_type": "customer_location",
  "location_details": "123 Main St, City, State",
  "agreed_price": 100.00,
  "currency": "USD",
  "seeker_notes": "Please call when you arrive"
}
```

**Response:**
```json
{
  "id": "uuid",
  "booking_reference": "ABC12345",
  "seeker_user_id": "uuid",
  "provider_user_id": "uuid",
  "service_id": "uuid",
  "status": "pending",
  "scheduled_start": "2024-01-15T10:00:00",
  "scheduled_end": "2024-01-15T12:00:00",
  "location_type": "customer_location",
  "location_details": "123 Main St, City, State",
  "agreed_price": 100.00,
  "currency": "USD",
  "payment_status": "pending",
  "seeker_notes": "Please call when you arrive",
  "created_at": "2024-01-01T00:00:00"
}
```

### 2. Get Booking - `GET /bookings/{booking_id}`

**Description:** Get booking details by ID

### 3. Get User Bookings - `GET /bookings/user/{user_id}?role={seeker|provider}`

**Description:** Get all bookings for a user

**Query Parameters:**
- `role` (string, required): Either "seeker" or "provider"

---

## Seekers API - `/seekers`

### 1. Get Saved Providers - `GET /seekers/{user_id}/saved-providers`

**Description:** Get user's saved providers list

**Query Parameters:**
- `list_name` (string, optional): Filter by list name

### 2. Save Provider - `POST /seekers/{user_id}/saved-providers/{provider_id}?list_name={name}`

**Description:** Save a provider to favorites

**Query Parameters:**
- `list_name` (string, default: "favorites"): Name of the list

### 3. Remove Saved Provider - `DELETE /seekers/{user_id}/saved-providers/{provider_id}?list_name={name}`

**Description:** Remove provider from saved list

---

## User Profiling & AI Analysis Endpoints

### 1. Analyze User Profile - `/whisper/analyze-user-profile`

**Method:** `POST`

**Description:** Analyzes user information to match them with relevant service categories and generates personalized follow-up questions to understand their profile better.

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "user_info": "I am a professional photographer with 8 years experience. I specialize in wedding photography but also teach photography workshops on weekends.",
  "user_id": "user123",
  "additional_details": {}
}
```

**Parameters:**
- `user_info` (required): User description or transcribed text about their skills/interests
- `user_id` (optional): User identifier, generated if not provided
- `additional_details` (optional): Any additional context data

**Example Request:**
```javascript
fetch('http://your-server:8000/api/v1/whisper/analyze-user-profile', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    user_info: 'I am a software developer with 3 years experience in Python and JavaScript. I enjoy teaching programming to beginners.',
    user_id: 'user123'
  }),
});
```

**Response:**
```json
{
  "user_id": "user123",
  "matched_categories": [
    {
      "main_category": "Technology & Programming",
      "sub_category": "Software Development",
      "confidence": 0.95,
      "reason": "Experienced software developer with teaching interests"
    },
    {
      "main_category": "Education & Tutoring",
      "sub_category": "Technology Skills",
      "confidence": 0.85,
      "reason": "Enjoys teaching programming to beginners"
    }
  ],
  "follow_up_questions": [
    {
      "question": "What specific programming languages do you enjoy working with most?",
      "category": "skills",
      "purpose": "Understanding technical expertise depth"
    },
    {
      "question": "What age group or experience level do you prefer when teaching?",
      "category": "preferences",
      "purpose": "Determining teaching preferences"
    },
    {
      "question": "Do you prefer one-on-one tutoring or group sessions?",
      "category": "preferences",
      "purpose": "Understanding service delivery preferences"
    }
  ],
  "confidence_score": 0.87,
  "user_profile_summary": "Experienced software developer with strong interest in education and mentoring beginners in programming",
  "next_step": "Answer the follow-up questions to get more personalized category matching"
}
```

---

### 2. Refine User Profile - `/whisper/refine-user-profile`

**Method:** `POST`

**Description:** Refines the user profile based on their responses to follow-up questions, providing detailed categorization and service recommendations.

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "user_id": "user123",
  "responses": {
    "programming_languages": "Python, JavaScript, React. I'm also learning Go",
    "teaching_preference": "I prefer one-on-one sessions with complete beginners",
    "availability": "Weekends and weekday evenings",
    "experience_level": "Intermediate to advanced in web development, beginner in mobile",
    "goals": "I want to start freelance tutoring and maybe create online courses",
    "dislikes": "I don't enjoy working on legacy systems or very large teams"
  },
  "original_profile": {}
}
```

**Parameters:**
- `user_id` (required): User identifier from initial analysis
- `responses` (required): User's answers to follow-up questions
- `original_profile` (optional): Original profile data reference

**Example Request:**
```javascript
fetch('http://your-server:8000/api/v1/whisper/refine-user-profile', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    user_id: 'user123',
    responses: {
      hobbies: 'Playing guitar, photography, hiking',
      experience: '5 years professional development, 2 years teaching',
      preferences: 'Small class sizes, interactive learning',
      goals: 'Start own tutoring business'
    }
  }),
});
```

**Response:**
```json
{
  "user_id": "user123",
  "refined_categories": [
    {
      "main_category": "Technology & Programming",
      "sub_category": "Web Development",
      "confidence": 0.98,
      "user_role": "provider",
      "experience_level": "advanced",
      "specific_skills": ["Python", "JavaScript", "React", "Web Development", "API Development"]
    },
    {
      "main_category": "Education & Tutoring",
      "sub_category": "Technology Skills",
      "confidence": 0.92,
      "user_role": "provider",
      "experience_level": "intermediate",
      "specific_skills": ["Programming Tutoring", "Beginner Education", "One-on-One Teaching"]
    }
  ],
  "detailed_profile": {
    "interests": ["programming", "teaching", "web development", "mentoring beginners"],
    "skills": ["Python", "JavaScript", "React", "tutorial creation", "educational content"],
    "experience_level": "Advanced in web development, intermediate in teaching",
    "preferences": ["one-on-one sessions", "beginner students", "interactive learning", "flexible schedule"],
    "dislikes": ["legacy systems", "large teams", "rigid scheduling"],
    "goals": ["freelance tutoring", "online course creation", "independent business"]
  },
  "service_recommendations": {
    "can_provide": [
      "Python Programming Tutoring",
      "JavaScript/React Development Training",
      "Web Development Mentoring",
      "Code Review Services",
      "Technical Interview Preparation",
      "Online Programming Courses"
    ],
    "might_seek": [
      "Business Development Coaching",
      "Online Course Platform Setup",
      "Marketing Strategy for Tutors",
      "Advanced Go Programming Training"
    ]
  },
  "personality_insights": "Prefers personalized, hands-on approach to teaching. Values flexibility and autonomy. Good fit for independent service provision rather than large organization work.",
  "status": "Profile analysis complete"
}
```

---

### 3. Category Suggestion - `/whisper/suggest-categories`

**Method:** `POST`

**Description:** Simple category suggestion based on text analysis (legacy endpoint, consider using analyze-user-profile for full profiling)

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "text": "I need help with guitar lessons and music theory",
  "max_suggestions": 5
}
```

**Response:**
```json
{
  "text": "I need help with guitar lessons and music theory",
  "suggestions": [
    {
      "main_category": "Creativity & Arts",
      "sub_category": "Music",
      "confidence": 9,
      "explanation": "Text mentions guitar lessons and music theory"
    }
  ],
  "total_suggestions": 1
}
```

---

## Whisper Endpoints

### 1. Audio Transcription - `/whisper/transcribe`

**Method:** `POST`

**Description:** Transcribes audio files to text using OpenAI Whisper

**Content-Type:** `multipart/form-data`

**Parameters:**
- `file` (required): Audio file (wav, mp3, mp4, m4a, flac, ogg, webm)
- `model` (optional): Whisper model to use (default: "whisper-1")
- `language` (optional): Language hint for transcription
- `prompt` (optional): Context prompt for better accuracy
- `response_format` (optional): Response format (default: "json")
- `temperature` (optional): Temperature setting (default: 0)

**Example Request (JavaScript):**
```javascript
const formData = new FormData();
formData.append('file', audioFile);
formData.append('language', 'en');

fetch('http://your-server:8000/api/v1/whisper/transcribe', {
  method: 'POST',
  body: formData,
});
```

**Response:**
```json
{
  "text": "Transcribed text content",
  "audio_saved_path": "uploads/audio/20240924_123456_uuid.wav",
  "text_saved_path": "uploads/text/20240924_123456_uuid_transcription.txt"
}
```

---

### 2. Audio Translation - `/whisper/translate`

**Method:** `POST`

**Description:** Translates audio to English using OpenAI Whisper

**Content-Type:** `multipart/form-data`

**Parameters:**
- `file` (required): Audio file
- `model` (optional): Whisper model (default: "whisper-1")
- `prompt` (optional): Context prompt
- `response_format` (optional): Response format (default: "json")
- `temperature` (optional): Temperature setting (default: 0)

**Response:**
```json
{
  "text": "Translated text in English"
}
```

---

### 3. Text Processing - `/whisper/process-text`

**Method:** `POST`

**Description:** Processes and saves text input

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "text": "Your text content here"
}
```

**Example Request (JavaScript):**
```javascript
fetch('http://your-server:8000/api/v1/whisper/process-text', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    text: 'Hello, this is my text input'
  }),
});
```

**Response:**
```json
{
  "text": "Your text content here",
  "processed": true,
  "text_saved_path": "uploads/text/20240924_123456_uuid_text_input.txt"
}
```

---

### 4. Unified Processing - `/whisper/process`

**Method:** `POST`

**Description:** Accepts either audio files or text input in a single endpoint

**Content-Type:** `multipart/form-data`

**Parameters:**
- `file` (optional): Audio file for transcription
- `text` (optional): Text string for processing
- `model` (optional): Whisper model (default: "whisper-1")
- `language` (optional): Language hint
- `prompt` (optional): Context prompt
- `response_format` (optional): Response format (default: "json")
- `temperature` (optional): Temperature setting (default: 0)

**Note:** Provide either `file` OR `text`, not both.

**Example Request (Audio):**
```javascript
const formData = new FormData();
formData.append('file', audioFile);

fetch('http://your-server:8000/api/v1/whisper/process', {
  method: 'POST',
  body: formData,
});
```

**Example Request (Text):**
```javascript
const formData = new FormData();
formData.append('text', 'Your text here');

fetch('http://your-server:8000/api/v1/whisper/process', {
  method: 'POST',
  body: formData,
});
```

**Response (Audio):**
```json
{
  "text": "Transcribed audio content",
  "source": "audio_transcription",
  "audio_saved_path": "uploads/audio/20240924_123456_uuid.wav",
  "text_saved_path": "uploads/text/20240924_123456_uuid_transcription.txt"
}
```

**Response (Text):**
```json
{
  "text": "Your text here",
  "source": "text_input",
  "text_saved_path": "uploads/text/20240924_123456_uuid_text_input.txt"
}
```

---

## Error Responses

### Common Error Codes

**400 Bad Request**
```json
{
  "detail": "File must be an audio file"
}
```

**422 Unprocessable Entity**
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "file"],
      "msg": "Field required",
      "input": null
    }
  ]
}
```

**500 Internal Server Error**
```json
{
  "detail": "config.json file not found"
}
```

```json
{
  "detail": "Transcription failed: [error message]"
}
```

---

## File Storage

All uploaded audio files and processed text are automatically saved:

- **Audio files:** `uploads/audio/YYYYMMDD_HHMMSS_UUID.extension`
- **Text files:** `uploads/text/YYYYMMDD_HHMMSS_UUID_source.txt`

Where:
- `YYYYMMDD_HHMMSS`: Timestamp
- `UUID`: Unique identifier
- `source`: Either "transcription" or "text_input"

---

---

## Common Error Responses

### 400 Bad Request
```json
{
  "detail": "Email already registered"
}
```

### 404 Not Found
```json
{
  "detail": "User not found"
}
```

### 422 Unprocessable Entity
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "email"],
      "msg": "Field required",
      "input": null
    }
  ]
}
```

### 500 Internal Server Error
```json
{
  "detail": "Database connection failed"
}
```

---

## Data Models

### User Model
```json
{
  "id": "uuid",
  "email": "string",
  "phone": "string",
  "full_name": "string",
  "avatar_url": "string|null",
  "has_provider_profile": "boolean",
  "has_seeker_profile": "boolean",
  "primary_mode": "string",
  "email_verified": "boolean",
  "phone_verified": "boolean",
  "identity_verified": "boolean",
  "account_status": "string",
  "subscription_tier": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### Provider Profile Model
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "business_name": "string",
  "tagline": "string",
  "bio": "string",
  "years_experience": "integer",
  "profile_status": "string",
  "profile_completeness": "integer",
  "accepting_new_clients": "boolean",
  "latitude": "float",
  "longitude": "float",
  "service_radius_km": "integer",
  "offers_remote": "boolean",
  "offers_in_person": "boolean",
  "average_rating": "float|null",
  "total_reviews": "integer",
  "total_completed_bookings": "integer",
  "business_type": "string",
  "created_at": "datetime"
}
```

### Service Model
```json
{
  "id": "uuid",
  "provider_user_id": "uuid",
  "category_id": "uuid",
  "service_name": "string",
  "service_description": "string",
  "pricing_type": "string",
  "price_amount": "decimal",
  "price_currency": "string",
  "delivery_method": "string",
  "duration_minutes": "integer|null",
  "max_distance_km": "integer|null",
  "is_active": "boolean",
  "instant_book": "boolean",
  "cancellation_policy": "string",
  "created_at": "datetime"
}
```

### Booking Model
```json
{
  "id": "uuid",
  "booking_reference": "string",
  "seeker_user_id": "uuid",
  "provider_user_id": "uuid",
  "service_id": "uuid",
  "status": "string",
  "scheduled_start": "datetime",
  "scheduled_end": "datetime",
  "location_type": "string",
  "location_details": "string",
  "agreed_price": "decimal",
  "currency": "string",
  "payment_status": "string",
  "seeker_notes": "string|null",
  "created_at": "datetime"
}
```

### Category Model
```json
{
  "id": "uuid",
  "parent_id": "uuid|null",
  "category_name": "string",
  "category_slug": "string",
  "level": "integer",
  "icon_name": "string",
  "typical_price_range": "string|null",
  "required_certifications": "array",
  "typical_duration_minutes": "integer|null",
  "keywords": "array",
  "is_active": "boolean",
  "display_order": "integer",
  "created_at": "datetime"
}
```

---

## Configuration

Create a `config.json` file in the root directory:

```json
{
  "openai_api_key": "your-openai-api-key-here"
}
```

**Note:** The `config.json` file and `uploads/` directory are automatically ignored by git.

---

## Health Check & Status

### GET `/health`

**Description:** Check API and database health

**Response:**
```json
{
  "status": "healthy",
  "database": "connected"
}
```

### GET `/`

**Description:** Basic API info

**Response:**
```json
{
  "message": "Shoosh dev 0.0.1 API is running",
  "version": "0.0.1"
}
```

---

## cURL Examples

### Create a User
```bash
curl -X POST http://localhost:8000/api/v1/users/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "phone": "+1234567890",
    "full_name": "John Doe",
    "has_provider_profile": false,
    "has_seeker_profile": true,
    "primary_mode": "seeker"
  }'
```

### Get User
```bash
curl http://localhost:8000/api/v1/users/{user_id}
```

### Upload Audio for Transcription
```bash
curl -X POST http://localhost:8000/api/v1/whisper/transcribe \
  -F "file=@audio.wav" \
  -F "language=en"
```

### Check Health
```bash
curl http://localhost:8000/health
```

### User Profiling Workflow
```bash
# Step 1: Initial user analysis
curl -X POST http://localhost:8000/api/v1/whisper/analyze-user-profile \
  -H "Content-Type: application/json" \
  -d '{
    "user_info": "I am a professional photographer with 5 years experience",
    "user_id": "user123"
  }'

# Step 2: Refine profile with detailed responses
curl -X POST http://localhost:8000/api/v1/whisper/refine-user-profile \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "responses": {
      "photography_style": "Wedding and portrait photography",
      "experience": "5 years professional, taught 20+ workshops",
      "goals": "Start online photography courses"
    }
  }'
```

### Audio-First User Profiling
```bash
# Step 1: Process audio
curl -X POST http://localhost:8000/api/v1/whisper/process \
  -F "file=@user_intro.mp3"

# Step 2: Use transcribed text for profiling
curl -X POST http://localhost:8000/api/v1/whisper/analyze-user-profile \
  -H "Content-Type: application/json" \
  -d '{
    "user_info": "TRANSCRIBED_TEXT_FROM_STEP_1"
  }'
```
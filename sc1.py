-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- UNIFIED USER ACCOUNTS
-- =====================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    full_name VARCHAR(255),
    avatar_url TEXT,
    
    -- Role capabilities
    has_provider_profile BOOLEAN DEFAULT false,
    has_seeker_profile BOOLEAN DEFAULT false,
    primary_mode VARCHAR(20) DEFAULT 'seeker', -- seeker, provider, both
    
    -- Verification levels
    email_verified BOOLEAN DEFAULT false,
    phone_verified BOOLEAN DEFAULT false,
    identity_verified BOOLEAN DEFAULT false,
    identity_verification_date TIMESTAMP WITH TIME ZONE,
    
    -- Account status
    account_status VARCHAR(50) DEFAULT 'active', -- active, suspended, banned
    subscription_tier VARCHAR(50) DEFAULT 'free', -- free, basic, pro, business
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP WITH TIME ZONE,
    
    -- Flexible data
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone);
CREATE INDEX idx_users_roles ON users(has_provider_profile, has_seeker_profile);
CREATE INDEX idx_users_verification ON users(identity_verified);

-- =====================================================
-- SEEKER PROFILES & PREFERENCES  
-- =====================================================

CREATE TABLE seeker_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    
    -- Basic preferences
    preferred_categories TEXT[], -- array of category IDs
    preferred_budget_range JSONB, -- {min: 20, max: 100, currency: 'GBP'}
    preferred_distance_km INTEGER DEFAULT 25,
    preferred_service_mode VARCHAR(50), -- in_person, remote, both
    
    -- Location
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    city VARCHAR(100),
    region VARCHAR(100),
    country_code VARCHAR(2),
    
    -- Behavioral preferences
    preferred_booking_notice VARCHAR(50), -- immediate, same_day, advance
    preferred_communication VARCHAR(50), -- chat, phone, email, video
    language_preferences TEXT[],
    accessibility_needs TEXT,
    
    -- AI-learned preferences (from behavior)
    learned_preferences JSONB DEFAULT '{}'::jsonb,
    quality_vs_price_weight FLOAT DEFAULT 0.5, -- 0=price sensitive, 1=quality focused
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_seeker_user ON seeker_profiles(user_id);
CREATE INDEX idx_seeker_location ON seeker_profiles(latitude, longitude);
CREATE INDEX idx_seeker_categories ON seeker_profiles USING gin(preferred_categories);

CREATE TABLE seeker_saved_providers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    seeker_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    list_name VARCHAR(100) DEFAULT 'favorites', -- favorites, maybe_later, blacklist
    notes TEXT,
    saved_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(seeker_user_id, provider_user_id, list_name)
);

CREATE INDEX idx_saved_seeker ON seeker_saved_providers(seeker_user_id);
CREATE INDEX idx_saved_provider ON seeker_saved_providers(provider_user_id);

-- =====================================================
-- PROVIDER PROFILES (Enhanced from before)
-- =====================================================

CREATE TABLE provider_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    
    -- Basic info
    business_name VARCHAR(255),
    tagline TEXT,
    bio TEXT,
    years_experience INTEGER,
    
    -- Status
    profile_status VARCHAR(50) DEFAULT 'draft', -- draft, active, paused, hidden
    profile_completeness FLOAT DEFAULT 0.0,
    accepting_new_clients BOOLEAN DEFAULT true,
    
    -- Location & service area
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    service_radius_km INTEGER DEFAULT 10,
    offers_remote BOOLEAN DEFAULT false,
    offers_in_person BOOLEAN DEFAULT true,
    
    -- Business details
    business_type VARCHAR(50), -- individual, company, freelancer
    registration_number VARCHAR(100),
    insurance_verified BOOLEAN DEFAULT false,
    
    -- Response behavior
    typical_response_time_hours INTEGER,
    auto_accept_bookings BOOLEAN DEFAULT false,
    minimum_booking_notice_hours INTEGER DEFAULT 24,
    
    -- Stats (denormalized for performance)
    total_reviews INTEGER DEFAULT 0,
    average_rating DECIMAL(3, 2),
    total_completed_bookings INTEGER DEFAULT 0,
    repeat_client_percentage FLOAT,
    
    -- Flexible data
    profile_data JSONB DEFAULT '{}'::jsonb,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    published_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_provider_user ON provider_profiles(user_id);
CREATE INDEX idx_provider_status ON provider_profiles(profile_status);
CREATE INDEX idx_provider_location ON provider_profiles(latitude, longitude);
CREATE INDEX idx_provider_rating ON provider_profiles(average_rating DESC);

-- =====================================================
-- CATEGORIES (Hierarchical)
-- =====================================================

CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parent_id UUID REFERENCES categories(id) ON DELETE CASCADE,
    category_name VARCHAR(255) NOT NULL,
    category_slug VARCHAR(255) UNIQUE,
    level INTEGER DEFAULT 0, -- 0=main, 1=sub, 2=specific
    icon_name VARCHAR(100),
    
    -- Market data
    typical_price_range JSONB,
    required_certifications TEXT[],
    typical_duration_minutes INTEGER,
    
    -- For AI/search
    keywords TEXT[],
    embedding vector(384),
    
    is_active BOOLEAN DEFAULT true,
    display_order INTEGER,
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_category_parent ON categories(parent_id);
CREATE INDEX idx_category_slug ON categories(category_slug);
CREATE INDEX idx_category_active ON categories(is_active);
CREATE INDEX idx_category_embedding ON categories USING hnsw (embedding vector_cosine_ops);

-- =====================================================
-- SERVICES (What providers offer)
-- =====================================================

CREATE TABLE services (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    provider_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id),
    
    -- Service details
    service_name VARCHAR(255) NOT NULL,
    service_description TEXT,
    
    -- Pricing
    pricing_type VARCHAR(50), -- hourly, fixed, package, quote
    price_amount DECIMAL(10, 2),
    price_currency VARCHAR(3) DEFAULT 'GBP',
    price_unit VARCHAR(50), -- per_hour, per_session, per_project
    
    -- Delivery
    duration_minutes INTEGER,
    delivery_method VARCHAR(50), -- in_person, remote, hybrid
    max_distance_km INTEGER,
    
    -- Availability
    is_active BOOLEAN DEFAULT true,
    instant_book BOOLEAN DEFAULT false,
    cancellation_policy VARCHAR(50), -- flexible, moderate, strict
    
    -- For matching
    embedding vector(384),
    extracted_from UUID[], -- conversation IDs that informed this
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_service_provider ON services(provider_user_id);
CREATE INDEX idx_service_category ON services(category_id);
CREATE INDEX idx_service_active ON services(is_active);
CREATE INDEX idx_service_embedding ON services USING hnsw (embedding vector_cosine_ops);

-- =====================================================
-- SERVICE REQUESTS (What seekers need)
-- =====================================================

CREATE TABLE service_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    seeker_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id),
    
    -- Request details
    title VARCHAR(255) NOT NULL,
    description TEXT,
    urgency VARCHAR(50), -- asap, today, this_week, flexible
    
    -- Requirements
    preferred_schedule JSONB, -- flexible scheduling data
    location_latitude DECIMAL(10, 8),
    location_longitude DECIMAL(11, 8),
    location_flexible BOOLEAN DEFAULT false,
    remote_acceptable BOOLEAN DEFAULT false,
    
    -- Budget
    budget_amount DECIMAL(10, 2),
    budget_type VARCHAR(50), -- hourly, total, negotiable
    
    -- Status
    status VARCHAR(50) DEFAULT 'open', -- open, matched, booked, completed, cancelled
    expires_at TIMESTAMP WITH TIME ZONE,
    
    -- For AI matching
    embedding vector(384),
    ai_extracted_requirements JSONB,
    
    -- Matching results
    matched_provider_ids UUID[],
    selected_provider_id UUID REFERENCES users(id),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_request_seeker ON service_requests(seeker_user_id);
CREATE INDEX idx_request_status ON service_requests(status);
CREATE INDEX idx_request_category ON service_requests(category_id);
CREATE INDEX idx_request_location ON service_requests(location_latitude, location_longitude);
CREATE INDEX idx_request_embedding ON service_requests USING hnsw (embedding vector_cosine_ops);

-- =====================================================
-- BOOKINGS & TRANSACTIONS
-- =====================================================

CREATE TABLE bookings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    booking_reference VARCHAR(20) UNIQUE,
    
    -- Parties
    seeker_user_id UUID NOT NULL REFERENCES users(id),
    provider_user_id UUID NOT NULL REFERENCES users(id),
    service_id UUID REFERENCES services(id),
    service_request_id UUID REFERENCES service_requests(id),
    
    -- Booking details
    status VARCHAR(50) DEFAULT 'pending', -- pending, confirmed, in_progress, completed, cancelled, disputed
    
    -- Schedule
    scheduled_start TIMESTAMP WITH TIME ZONE,
    scheduled_end TIMESTAMP WITH TIME ZONE,
    actual_start TIMESTAMP WITH TIME ZONE,
    actual_end TIMESTAMP WITH TIME ZONE,
    
    -- Location
    location_type VARCHAR(50), -- provider_location, seeker_location, remote, other
    location_details JSONB,
    
    -- Pricing
    agreed_price DECIMAL(10, 2),
    currency VARCHAR(3) DEFAULT 'GBP',
    platform_fee DECIMAL(10, 2),
    provider_earnings DECIMAL(10, 2),
    
    -- Payment
    payment_status VARCHAR(50), -- pending, paid, refunded, disputed
    payment_method VARCHAR(50),
    paid_at TIMESTAMP WITH TIME ZONE,
    
    -- Cancellation
    cancelled_by UUID REFERENCES users(id),
    cancelled_at TIMESTAMP WITH TIME ZONE,
    cancellation_reason TEXT,
    
    -- Notes
    seeker_notes TEXT,
    provider_notes TEXT,
    internal_notes TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_booking_seeker ON bookings(seeker_user_id);
CREATE INDEX idx_booking_provider ON bookings(provider_user_id);
CREATE INDEX idx_booking_status ON bookings(status);
CREATE INDEX idx_booking_scheduled ON bookings(scheduled_start);
CREATE INDEX idx_booking_reference ON bookings(booking_reference);

-- =====================================================
-- REVIEWS & RATINGS
-- =====================================================

CREATE TABLE reviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    booking_id UUID NOT NULL UNIQUE REFERENCES bookings(id),
    
    -- Who's reviewing whom
    reviewer_user_id UUID NOT NULL REFERENCES users(id),
    reviewed_user_id UUID NOT NULL REFERENCES users(id),
    review_type VARCHAR(20), -- seeker_to_provider, provider_to_seeker
    
    -- Ratings
    overall_rating INTEGER NOT NULL CHECK (overall_rating BETWEEN 1 AND 5),
    
    -- Specific ratings for providers
    quality_rating INTEGER CHECK (quality_rating BETWEEN 1 AND 5),
    communication_rating INTEGER CHECK (communication_rating BETWEEN 1 AND 5),
    punctuality_rating INTEGER CHECK (punctuality_rating BETWEEN 1 AND 5),
    value_rating INTEGER CHECK (value_rating BETWEEN 1 AND 5),
    
    -- Review content
    review_text TEXT,
    
    -- Provider response
    response_text TEXT,
    response_at TIMESTAMP WITH TIME ZONE,
    
    -- Moderation
    is_visible BOOLEAN DEFAULT true,
    moderation_status VARCHAR(50) DEFAULT 'approved',
    
    -- For ML/insights
    sentiment_score FLOAT, -- -1 to 1
    extracted_keywords TEXT[],
    embedding vector(384),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_review_booking ON reviews(booking_id);
CREATE INDEX idx_review_reviewer ON reviews(reviewer_user_id);
CREATE INDEX idx_review_reviewed ON reviews(reviewed_user_id);
CREATE INDEX idx_review_visible ON reviews(is_visible, overall_rating);
CREATE INDEX idx_review_embedding ON reviews USING hnsw (embedding vector_cosine_ops);

-- =====================================================
-- MESSAGING
-- =====================================================

CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Participants (always 2 for now, could extend later)
    participant_1_id UUID NOT NULL REFERENCES users(id),
    participant_2_id UUID NOT NULL REFERENCES users(id),
    
    -- Context
    booking_id UUID REFERENCES bookings(id),
    service_request_id UUID REFERENCES service_requests(id),
    
    -- Status
    status VARCHAR(50) DEFAULT 'active', -- active, archived, blocked
    
    -- Last activity
    last_message_at TIMESTAMP WITH TIME ZONE,
    last_message_preview TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(participant_1_id, participant_2_id)
);

CREATE INDEX idx_conversation_participant1 ON conversations(participant_1_id);
CREATE INDEX idx_conversation_participant2 ON conversations(participant_2_id);
CREATE INDEX idx_conversation_booking ON conversations(booking_id);

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender_user_id UUID NOT NULL REFERENCES users(id),
    
    -- Message content
    message_type VARCHAR(50) DEFAULT 'text', -- text, booking_request, quote, file
    message_text TEXT,
    message_data JSONB, -- for structured messages like quotes
    
    -- Status
    is_read BOOLEAN DEFAULT false,
    read_at TIMESTAMP WITH TIME ZONE,
    
    -- Moderation
    is_flagged BOOLEAN DEFAULT false,
    moderation_status VARCHAR(50),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_message_conversation ON messages(conversation_id);
CREATE INDEX idx_message_sender ON messages(sender_user_id);
CREATE INDEX idx_message_created ON messages(created_at DESC);

-- =====================================================
-- PROFILE INTERVIEW DATA (Your original concept)
-- =====================================================

CREATE TABLE profile_interviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id VARCHAR(255),
    interview_type VARCHAR(50), -- initial, enhancement, skill_discovery
    
    -- Conversation data
    raw_transcript TEXT,
    ai_summary TEXT,
    
    -- Extracted information
    extracted_skills JSONB,
    extracted_services JSONB,
    extracted_experience JSONB,
    extracted_preferences JSONB,
    
    -- What was created from this
    created_skill_ids UUID[],
    created_service_ids UUID[],
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_interview_user ON profile_interviews(user_id);
CREATE INDEX idx_interview_session ON profile_interviews(session_id);

CREATE TABLE interview_embeddings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id UUID NOT NULL REFERENCES profile_interviews(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    chunk_type VARCHAR(50), -- question, answer, story, example
    embedding vector(384),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(interview_id, chunk_index)
);

CREATE INDEX idx_interview_embedding_interview ON interview_embeddings(interview_id);
CREATE INDEX idx_interview_embedding_vector ON interview_embeddings 
USING hnsw (embedding vector_cosine_ops);

-- =====================================================
-- NOTIFICATIONS & EVENTS
-- =====================================================

CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Type and content
    notification_type VARCHAR(100), -- new_booking, message, review, etc
    title VARCHAR(255),
    message TEXT,
    
    -- Related entities
    related_booking_id UUID REFERENCES bookings(id),
    related_user_id UUID REFERENCES users(id),
    action_url TEXT,
    
    -- Status
    is_read BOOLEAN DEFAULT false,
    read_at TIMESTAMP WITH TIME ZONE,
    
    -- Delivery
    delivered_email BOOLEAN DEFAULT false,
    delivered_push BOOLEAN DEFAULT false,
    delivered_sms BOOLEAN DEFAULT false,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notification_user ON notifications(user_id, is_read);
CREATE INDEX idx_notification_created ON notifications(created_at DESC);

-- =====================================================
-- SEARCH & DISCOVERY
-- =====================================================

CREATE TABLE search_queries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    
    -- Query data
    query_text TEXT,
    query_type VARCHAR(50), -- text_search, category_browse, ai_match
    
    -- Filters applied
    filters_applied JSONB,
    location_used JSONB,
    
    -- Results
    results_count INTEGER,
    results_clicked UUID[], -- provider IDs clicked
    resulted_in_booking BOOLEAN DEFAULT false,
    
    -- For improving search
    embedding vector(384),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_search_user ON search_queries(user_id);
CREATE INDEX idx_search_embedding ON search_queries USING hnsw (embedding vector_cosine_ops);

-- =====================================================
-- ANALYTICS & METRICS
-- =====================================================

CREATE TABLE provider_analytics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    provider_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    
    -- Views & engagement
    profile_views INTEGER DEFAULT 0,
    profile_view_duration_seconds INTEGER,
    service_views INTEGER DEFAULT 0,
    contact_clicks INTEGER DEFAULT 0,
    
    -- Bookings
    booking_requests INTEGER DEFAULT 0,
    bookings_accepted INTEGER DEFAULT 0,
    bookings_completed INTEGER DEFAULT 0,
    
    -- Revenue
    revenue DECIMAL(10, 2),
    platform_fees DECIMAL(10, 2),
    
    -- Performance
    response_time_minutes INTEGER,
    acceptance_rate FLOAT,
    completion_rate FLOAT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(provider_user_id, date)
);

CREATE INDEX idx_provider_analytics_user_date ON provider_analytics(provider_user_id, date DESC);

-- =====================================================
-- SKILLS & PORTFOLIO (Enhanced)
-- =====================================================

CREATE TABLE skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id),
    
    -- Skill details
    skill_name VARCHAR(255) NOT NULL,
    proficiency_level VARCHAR(50), -- beginner, intermediate, expert
    years_experience FLOAT,
    
    -- Evidence
    verified BOOLEAN DEFAULT false,
    verification_method VARCHAR(100),
    evidence_count INTEGER DEFAULT 1,
    
    -- For matching
    embedding vector(384),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_skills_user ON skills(user_id);
CREATE INDEX idx_skills_category ON skills(category_id);
CREATE INDEX idx_skills_embedding ON skills USING hnsw (embedding vector_cosine_ops);

CREATE TABLE portfolio_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Portfolio content
    title VARCHAR(255) NOT NULL,
    description TEXT,
    project_date DATE,
    
    -- Media
    media_urls TEXT[],
    media_type VARCHAR(50), -- image, video, document
    
    -- Related
    related_skill_ids UUID[],
    related_booking_id UUID REFERENCES bookings(id),
    
    -- Performance
    view_count INTEGER DEFAULT 0,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_portfolio_user ON portfolio_items(user_id);

-- =====================================================
-- INDEXES FOR COMMON QUERIES
-- =====================================================

-- Find providers near seeker
CREATE INDEX idx_provider_location_active 
ON provider_profiles(latitude, longitude) 
WHERE profile_status = 'active';

-- Recent bookings for dashboard
CREATE INDEX idx_bookings_recent 
ON bookings(created_at DESC) 
WHERE status != 'cancelled';

-- High-rated providers
CREATE INDEX idx_provider_top_rated 
ON provider_profiles(average_rating DESC NULLS LAST) 
WHERE profile_status = 'active' AND total_reviews >= 5;

-- Active service requests
CREATE INDEX idx_requests_active 
ON service_requests(created_at DESC) 
WHERE status = 'open' AND expires_at > CURRENT_TIMESTAMP;
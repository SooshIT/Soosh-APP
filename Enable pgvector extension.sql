-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- UNIFIED USER ACCOUNTS
-- =====================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL, -- Changed from VARCHAR(255) to TEXT for longer emails
    phone VARCHAR(50), -- Increased from VARCHAR(20) for international numbers
    full_name VARCHAR(255), -- Increased from VARCHAR(255) for longer names
    avatar_url TEXT,
    
    -- Home location
    home_latitude DECIMAL(10, 8),
    home_longitude DECIMAL(11, 8),
    home_city VARCHAR(255),
    home_region VARCHAR(255),
    home_country VARCHAR(100),
    
    -- Current location
    current_latitude DECIMAL(10, 8),
    current_longitude DECIMAL(11, 8),
    current_city VARCHAR(255),
    current_region VARCHAR(255),
    current_country VARCHAR(100),
    
    -- User preferences
    timezone VARCHAR(100) DEFAULT 'UTC',
    preferred_currency VARCHAR(10) DEFAULT 'USD',
    
    -- Social and personal
    social_links JSONB DEFAULT '{}'::jsonb,
    personal_website TEXT,
    
    -- Notification preferences
    notification_preferences JSONB DEFAULT '{
        "email_notifications": true,
        "sms_notifications": false,
        "push_notifications": true
    }'::jsonb,
    
    -- Account recovery
    recovery_email TEXT,
    recovery_phone VARCHAR(50),
    
    -- GDPR and terms
    gdpr_consent BOOLEAN DEFAULT false,
    gdpr_consent_date TIMESTAMP WITH TIME ZONE,
    terms_accepted BOOLEAN DEFAULT false,
    terms_accepted_date TIMESTAMP WITH TIME ZONE,
    terms_version VARCHAR(20),
    
    -- Role capabilities
    has_provider_profile BOOLEAN DEFAULT false,
    has_seeker_profile BOOLEAN DEFAULT false,
    primary_mode VARCHAR(20) DEFAULT 'seeker' 
        CHECK (primary_mode IN ('seeker', 'provider', 'both')), -- Added constraint
    
    -- Verification levels
    email_verified BOOLEAN DEFAULT false,
    phone_verified BOOLEAN DEFAULT false,
    identity_verified BOOLEAN DEFAULT false,
    identity_verification_date TIMESTAMP WITH TIME ZONE,
    
    -- Account status
    account_status VARCHAR(50) DEFAULT 'active' 
        CHECK (account_status IN ('active', 'suspended', 'banned')), -- Added constraint
    subscription_tier VARCHAR(50) DEFAULT 'free' 
        CHECK (subscription_tier IN ('free', 'basic', 'pro', 'business')), -- Added constraint
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, -- Added NOT NULL
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, -- Added NOT NULL
    last_active TIMESTAMP WITH TIME ZONE,
    
    -- Flexible data
    metadata JSONB DEFAULT '{}'::jsonb,
    
    -- Add constraint to ensure at least one role is selected
    CONSTRAINT valid_roles CHECK (has_provider_profile OR has_seeker_profile),
    -- Coordinate validation constraints
    CONSTRAINT valid_home_latitude CHECK (home_latitude IS NULL OR (home_latitude >= -90 AND home_latitude <= 90)),
    CONSTRAINT valid_home_longitude CHECK (home_longitude IS NULL OR (home_longitude >= -180 AND home_longitude <= 180)),
    CONSTRAINT valid_current_latitude CHECK (current_latitude IS NULL OR (current_latitude >= -90 AND current_latitude <= 90)),
    CONSTRAINT valid_current_longitude CHECK (current_longitude IS NULL OR (current_longitude >= -180 AND current_longitude <= 180))
);

-- Essential lookups
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone) WHERE phone IS NOT NULL;

-- Role-based queries with account status
CREATE INDEX idx_users_active_providers ON users(has_provider_profile, account_status) 
    WHERE has_provider_profile = true;
CREATE INDEX idx_users_active_seekers ON users(has_seeker_profile, account_status) 
    WHERE has_seeker_profile = true;

-- Admin operations and analytics
CREATE INDEX idx_users_admin_overview ON users(account_status, identity_verified, created_at);

-- =====================================================
-- SEEKER PROFILES & PREFERENCES  
-- =====================================================

CREATE TABLE seeker_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(), 
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    
    -- Basic preferences
    preferred_categories JSONB DEFAULT '{
        "categories": [],
        "subcategories": []
    }'::jsonb, -- key-value store with categories and subcategories arrays
    preferred_budget_range JSONB, -- {min: 0, max: 9999, currency: 'GBP'}
    preferred_distance_km INTEGER DEFAULT 25 CHECK (preferred_distance_km > 0),
    preferred_service_mode VARCHAR(50) DEFAULT 'both' 
        CHECK (preferred_service_mode IN ('in_person', 'remote', 'both')),
    
    -- Location
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    city VARCHAR(100),
    region VARCHAR(100),
    country_code VARCHAR(2),
    
    -- Behavioral preferences
    preferred_booking_notice VARCHAR(50) DEFAULT 'advance'
        CHECK (preferred_booking_notice IN ('immediate', 'same_day', 'advance')),
    preferred_communication VARCHAR(50) DEFAULT 'chat'
        CHECK (preferred_communication IN ('chat', 'phone', 'email', 'video')),
    language_preferences TEXT[] DEFAULT ARRAY['en'],
    accessibility_needs JSONB DEFAULT '{
        "categories": []
    }'::jsonb, -- categories for accessibility requirements
    
    -- AI-learned preferences (from behavior)
    learned_preferences JSONB DEFAULT '{}'::jsonb,
    quality_vs_price_vs_time JSONB DEFAULT '{
        "quality_weight": 0.33,
        "price_weight": 0.33,
        "time_weight": 0.34
    }'::jsonb, -- Three separate weights that should sum to 1.0
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT valid_latitude CHECK (latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
    CONSTRAINT valid_longitude CHECK (longitude IS NULL OR (longitude >= -180 AND longitude <= 180)),
    CONSTRAINT valid_country_code CHECK (country_code IS NULL OR LENGTH(country_code) = 2),
    CONSTRAINT valid_coordinates CHECK ((latitude IS NULL AND longitude IS NULL) OR 
                                      (latitude IS NOT NULL AND longitude IS NOT NULL))
);

-- Essential profile lookup
CREATE INDEX idx_seeker_user ON seeker_profiles(user_id);

-- Core matching queries (location-based matching)
CREATE INDEX idx_seeker_location ON seeker_profiles(latitude, longitude) 
    WHERE latitude IS NOT NULL AND longitude IS NOT NULL;

-- Category-based matching (expensive but necessary for AI matching)
CREATE INDEX idx_seeker_categories ON seeker_profiles USING GIN(preferred_categories);

-- Service delivery preference matching
CREATE INDEX idx_seeker_service_distance ON seeker_profiles(preferred_service_mode, preferred_distance_km);
CREATE TABLE seeker_saved_providers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(), 
    seeker_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    list_name VARCHAR(100) DEFAULT 'favorites' 
        CHECK (list_name IN ('favorites', 'maybe_later', 'blacklist')),
    notes TEXT CHECK (LENGTH(notes) <= 500), -- limit to 500 chars
    saved_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    UNIQUE(seeker_user_id, provider_user_id, list_name),
    
    -- Ensure seeker and provider are different users
    CONSTRAINT different_users CHECK (seeker_user_id != provider_user_id)
);

-- Primary lookup: get saved providers for a seeker
CREATE INDEX idx_saved_seeker_list ON seeker_saved_providers(seeker_user_id, list_name);

-- Reverse lookup: see who saved a provider
CREATE INDEX idx_saved_provider ON seeker_saved_providers(provider_user_id);

-- =====================================================
-- PROVIDER PROFILES (Enhanced from before)
-- =====================================================

CREATE TABLE provider_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    
    -- Basic info
    business_name VARCHAR(200), -- limit to 200 chars
    tagline TEXT CHECK (LENGTH(tagline) <= 500), -- limit to 500 chars
    bio TEXT CHECK (LENGTH(bio) <= 500), -- limit to 500 chars
    years_experience INTEGER CHECK (years_experience >= 0),
    
    -- Status
    profile_status VARCHAR(50) DEFAULT 'draft' 
        CHECK (profile_status IN ('draft', 'active', 'paused', 'hidden')),
    profile_completeness FLOAT DEFAULT 0.0 
        CHECK (profile_completeness >= 0.0 AND profile_completeness <= 1.0),
    accepting_new_clients BOOLEAN DEFAULT true,
    
    -- Location & service area
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    service_radius_km INTEGER DEFAULT 10 CHECK (service_radius_km > 0),
    offers_remote BOOLEAN DEFAULT false,
    offers_in_person BOOLEAN DEFAULT true,
    
    -- Business details
    business_type VARCHAR(50) 
        CHECK (business_type IN ('individual', 'company', 'freelancer')),
    registration_number VARCHAR(100),
    insurance_verified BOOLEAN DEFAULT false,
    
    -- Response behavior
    typical_response_time_hours INTEGER CHECK (typical_response_time_hours >= 0),
    auto_accept_bookings BOOLEAN DEFAULT false,
    minimum_booking_notice_hours INTEGER DEFAULT 24 CHECK (minimum_booking_notice_hours >= 0),
    
    -- Stats (denormalized for performance)
    total_reviews INTEGER DEFAULT 0 CHECK (total_reviews >= 0),
    average_rating DECIMAL(3, 2) CHECK (average_rating IS NULL OR (average_rating >= 0.0 AND average_rating <= 5.0)),
    total_completed_bookings INTEGER DEFAULT 0 CHECK (total_completed_bookings >= 0),
    repeat_client_percentage FLOAT CHECK (repeat_client_percentage IS NULL OR (repeat_client_percentage >= 0.0 AND repeat_client_percentage <= 1.0)),
    
    -- Flexible data
    profile_data JSONB DEFAULT '{}'::jsonb,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    published_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT valid_latitude CHECK (latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
    CONSTRAINT valid_longitude CHECK (longitude IS NULL OR (longitude >= -180 AND longitude <= 180)),
    CONSTRAINT valid_coordinates CHECK ((latitude IS NULL AND longitude IS NULL) OR 
                                      (latitude IS NOT NULL AND longitude IS NOT NULL)),
    CONSTRAINT valid_service_options CHECK (offers_remote OR offers_in_person),
    CONSTRAINT valid_published_date CHECK (published_at IS NULL OR published_at >= created_at)
);

-- Essential profile lookup
CREATE INDEX idx_provider_user ON provider_profiles(user_id);

-- Core provider discovery (most important matching query)
CREATE INDEX idx_provider_active_location ON provider_profiles(profile_status, accepting_new_clients, latitude, longitude) 
    WHERE profile_status = 'active' AND latitude IS NOT NULL AND longitude IS NOT NULL;

-- Search result ranking (rating with availability)
CREATE INDEX idx_provider_rating ON provider_profiles(average_rating DESC, total_completed_bookings DESC) 
    WHERE average_rating IS NOT NULL AND profile_status = 'active';

-- Service delivery options for matching
CREATE INDEX idx_provider_service_options ON provider_profiles(offers_remote, offers_in_person, service_radius_km);

-- Admin operations and analytics
CREATE INDEX idx_provider_admin ON provider_profiles(profile_status, created_at, profile_completeness);

-- =====================================================
-- CATEGORIES (Hierarchical)
-- =====================================================

CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parent_id UUID REFERENCES categories(id) ON DELETE CASCADE,
    category_name VARCHAR(255) NOT NULL,
    category_slug VARCHAR(255) UNIQUE NOT NULL,
    level INTEGER DEFAULT 0 CHECK (level >= 0 AND level <= 5), -- 0=main, 1=sub, 2=specific
    icon_name VARCHAR(100),
    
    -- Market data
    typical_price_range JSONB,
    required_certifications JSONB DEFAULT '{
        "certifications": []
    }'::jsonb, -- structured list of certifications instead of free text array
    typical_duration_minutes INTEGER CHECK (typical_duration_minutes > 0),
    
    -- For AI/search
    keywords TEXT[] DEFAULT ARRAY[]::TEXT[],
    embedding vector(1536), -- standardized to 1536 dimensions for flexibility
    
    is_active BOOLEAN DEFAULT true NOT NULL,
    display_order INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'::jsonb,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT valid_hierarchy CHECK (
        (parent_id IS NULL AND level = 0) OR 
        (parent_id IS NOT NULL AND level > 0)
    ),
    CONSTRAINT valid_slug_format CHECK (
    category_slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'
    )
);

-- Essential URL/API lookups
CREATE INDEX idx_category_slug ON categories(category_slug);

-- Core hierarchical navigation with ordering
CREATE INDEX idx_category_hierarchy ON categories(parent_id, display_order, is_active) 
    WHERE is_active = true;

-- AI semantic search (critical for matching)
CREATE INDEX idx_category_embedding ON categories USING hnsw (embedding vector_cosine_ops)
    WHERE is_active = true;

-- Keyword-based search (fallback to embeddings)
CREATE INDEX idx_category_keywords ON categories USING GIN(keywords) 
    WHERE is_active = true;

-- Admin operations and category management
CREATE INDEX idx_category_admin ON categories(is_active, level, created_at);

-- =====================================================
-- SERVICES (What providers offer)
-- =====================================================

CREATE TABLE services (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(), 
    provider_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id),
    
    -- Service details
    service_name VARCHAR(255) NOT NULL,
    service_description TEXT CHECK (LENGTH(service_description) <= 2000), -- limit for reasonable descriptions
    
    -- Pricing
    pricing_type VARCHAR(50) NOT NULL 
        CHECK (pricing_type IN ('hourly', 'fixed', 'package', 'quote')),
    price_amount DECIMAL(10, 2) CHECK (price_amount IS NULL OR price_amount >= 0),
    price_currency VARCHAR(3) DEFAULT 'GBP' CHECK (LENGTH(price_currency) = 3),
    price_unit VARCHAR(50) 
        CHECK (price_unit IN ('per_hour', 'per_session', 'per_project', 'per_day', 'per_week')),
    
    -- Delivery
    duration_minutes INTEGER CHECK (duration_minutes IS NULL OR duration_minutes > 0),
    delivery_method VARCHAR(50) NOT NULL DEFAULT 'in_person'
        CHECK (delivery_method IN ('in_person', 'remote', 'hybrid')),
    max_distance_km INTEGER CHECK (max_distance_km IS NULL OR max_distance_km > 0),
    
    -- Availability
    is_active BOOLEAN DEFAULT true NOT NULL,
    instant_book BOOLEAN DEFAULT false NOT NULL,
    cancellation_policy VARCHAR(50) DEFAULT 'moderate'
        CHECK (cancellation_policy IN ('flexible', 'moderate', 'strict')),
    
    -- For matching
    embedding vector(1536), -- standardized to 1536 dimensions for flexibility
    extracted_from UUID[] DEFAULT ARRAY[]::UUID[], -- conversation IDs that informed this
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT valid_pricing_combination CHECK (
        (pricing_type = 'quote' AND price_amount IS NULL) OR
        (pricing_type != 'quote' AND price_amount IS NOT NULL)
    ),
    -- CORRECT (remove the comma):
    CONSTRAINT valid_price_unit_combination CHECK (
    price_unit IS NULL OR 
    (pricing_type IN ('hourly', 'fixed', 'package') AND price_unit IS NOT NULL)
    )
);

-- Provider service management
CREATE INDEX idx_service_provider ON services(provider_user_id, is_active);

-- Core service discovery (category browsing with key filters)
CREATE INDEX idx_service_discovery ON services(category_id, is_active, delivery_method, instant_book) 
    WHERE category_id IS NOT NULL AND is_active = true;

-- AI semantic matching (critical for intelligent recommendations)
CREATE INDEX idx_service_embedding ON services USING hnsw (embedding vector_cosine_ops)
    WHERE is_active = true;

-- Price-based filtering and sorting
CREATE INDEX idx_service_pricing ON services(price_amount, pricing_type) 
    WHERE price_amount IS NOT NULL AND is_active = true;

-- Admin operations and analytics
CREATE INDEX idx_service_admin ON services(is_active, created_at, provider_user_id);

-- =====================================================
-- SERVICE REQUESTS (What seekers need)
-- =====================================================

CREATE TABLE service_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    seeker_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id),
    
    -- Request details
    title VARCHAR(255) NOT NULL,
    description TEXT CHECK (LENGTH(description) <= 5000), -- AI summarized text storage limit
    urgency VARCHAR(50) NOT NULL DEFAULT 'flexible'
        CHECK (urgency IN ('asap', 'today', 'this_week', 'flexible')),
    
    -- Requirements
    preferred_schedule JSONB DEFAULT '{}'::jsonb, -- flexible scheduling data
    location_latitude DECIMAL(10, 8),
    location_longitude DECIMAL(11, 8),
    location_flexible BOOLEAN DEFAULT false NOT NULL,
    remote_acceptable BOOLEAN DEFAULT false NOT NULL,
    
    -- Budget
    budget_amount DECIMAL(10, 2) CHECK (budget_amount IS NULL OR budget_amount >= 0),
    budget_type VARCHAR(50) 
        CHECK (budget_type IN ('hourly', 'total', 'negotiable')),
    
    -- Status
    status VARCHAR(50) DEFAULT 'open' NOT NULL
        CHECK (status IN ('open', 'matched', 'booked', 'completed', 'cancelled', 'expired')),
    expires_at TIMESTAMP WITH TIME ZONE,
    
    -- For AI matching
    embedding vector(1536), -- standardized to 1536 dimensions for flexibility
    ai_extracted_requirements JSONB DEFAULT '{}'::jsonb,
    
    -- Matching results
    matched_provider_ids UUID[] DEFAULT ARRAY[]::UUID[],
    selected_provider_id UUID REFERENCES users(id),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT valid_latitude CHECK (location_latitude IS NULL OR (location_latitude >= -90 AND location_latitude <= 90)),
    CONSTRAINT valid_longitude CHECK (location_longitude IS NULL OR (location_longitude >= -180 AND location_longitude <= 180)),
    CONSTRAINT valid_coordinates CHECK (
        (location_latitude IS NULL AND location_longitude IS NULL) OR 
        (location_latitude IS NOT NULL AND location_longitude IS NOT NULL)
    ),
    CONSTRAINT valid_budget_combination CHECK (
        (budget_amount IS NULL AND budget_type IS NULL) OR
        (budget_amount IS NOT NULL AND budget_type IS NOT NULL)
    ),
    CONSTRAINT valid_expires_at CHECK (expires_at IS NULL OR expires_at > created_at),
    CONSTRAINT valid_status_transitions CHECK (
        (status = 'open') OR
        (status = 'matched' AND matched_provider_ids IS NOT NULL AND matched_provider_ids != '{}') OR
        (status IN ('booked', 'completed') AND selected_provider_id IS NOT NULL) OR
        (status IN ('cancelled', 'expired'))
    )
);

-- Seeker request management
CREATE INDEX idx_request_seeker_status ON service_requests(seeker_user_id, status, created_at);

-- Provider discovery of open requests (core matching query)
CREATE INDEX idx_request_provider_discovery ON service_requests(status, category_id, urgency) 
    WHERE status = 'open' AND category_id IS NOT NULL;

-- AI semantic matching for open requests
CREATE INDEX idx_request_embedding ON service_requests USING hnsw (embedding vector_cosine_ops)
    WHERE status = 'open';

-- Provider relationship tracking
CREATE INDEX idx_request_selected_provider ON service_requests(selected_provider_id, status) 
    WHERE selected_provider_id IS NOT NULL;

-- Budget-based filtering for open requests
CREATE INDEX idx_request_budget ON service_requests(budget_amount, budget_type, remote_acceptable) 
    WHERE budget_amount IS NOT NULL AND status = 'open';

-- Admin operations and cleanup
CREATE INDEX idx_request_admin ON service_requests(status, expires_at, created_at);

-- =====================================================
-- BOOKINGS & TRANSACTIONS
-- =====================================================

CREATE TABLE bookings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(), 
    booking_reference VARCHAR(20) UNIQUE NOT NULL,
    
    -- Parties
    seeker_user_id UUID NOT NULL REFERENCES users(id),
    provider_user_id UUID NOT NULL REFERENCES users(id),
    service_id UUID REFERENCES services(id),
    service_request_id UUID REFERENCES service_requests(id),
    
    -- Booking details
    status VARCHAR(50) DEFAULT 'pending' NOT NULL
        CHECK (status IN ('pending', 'confirmed', 'in_progress', 'completed', 'cancelled', 'disputed')),
    
    -- Schedule
    scheduled_start TIMESTAMP WITH TIME ZONE,
    scheduled_end TIMESTAMP WITH TIME ZONE,
    actual_start TIMESTAMP WITH TIME ZONE,
    actual_end TIMESTAMP WITH TIME ZONE,
    
    -- Location
    location_type VARCHAR(50) 
        CHECK (location_type IN ('provider_location', 'seeker_location', 'remote', 'other')),
    location_details JSONB DEFAULT '{}'::jsonb,
    
    -- Pricing
    agreed_price DECIMAL(10, 2) CHECK (agreed_price IS NULL OR agreed_price >= 0),
    currency VARCHAR(3) DEFAULT 'GBP' CHECK (LENGTH(currency) = 3),
    platform_fee DECIMAL(10, 2) CHECK (platform_fee IS NULL OR platform_fee >= 0),
    provider_earnings DECIMAL(10, 2) CHECK (provider_earnings IS NULL OR provider_earnings >= 0),
    
    -- Payment
    payment_status VARCHAR(50) 
        CHECK (payment_status IN ('pending', 'paid', 'refunded', 'disputed', 'failed')),
    payment_method VARCHAR(50) 
        CHECK (payment_method IN ('card', 'bank_transfer', 'paypal', 'stripe', 'cash', 'other')),
    paid_at TIMESTAMP WITH TIME ZONE,
    
    -- Cancellation
    cancelled_by UUID REFERENCES users(id),
    cancelled_at TIMESTAMP WITH TIME ZONE,
    cancellation_reason TEXT CHECK (LENGTH(cancellation_reason) <= 1000),
    
    -- Notes
    seeker_notes TEXT CHECK (LENGTH(seeker_notes) <= 2000),
    provider_notes TEXT CHECK (LENGTH(provider_notes) <= 2000),
    internal_notes TEXT CHECK (LENGTH(internal_notes) <= 5000),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT different_users CHECK (seeker_user_id != provider_user_id),
    CONSTRAINT valid_scheduled_times CHECK (
        scheduled_end IS NULL OR scheduled_start IS NULL OR scheduled_end > scheduled_start
    ),
    CONSTRAINT valid_actual_times CHECK (
        actual_end IS NULL OR actual_start IS NULL OR actual_end >= actual_start
    ),
    CONSTRAINT valid_cancellation CHECK (
        (cancelled_by IS NULL AND cancelled_at IS NULL AND cancellation_reason IS NULL) OR
        (cancelled_by IS NOT NULL AND cancelled_at IS NOT NULL AND status = 'cancelled')
    ),
    CONSTRAINT valid_payment_status CHECK (
        (payment_status IS NULL) OR 
        (payment_status = 'paid' AND paid_at IS NOT NULL) OR
        (payment_status != 'paid')
    ),
    CONSTRAINT valid_earnings_calculation CHECK (
        (agreed_price IS NULL OR platform_fee IS NULL OR provider_earnings IS NULL) OR
        (provider_earnings = agreed_price - platform_fee)
    ),
    CONSTRAINT valid_service_or_request CHECK (
        service_id IS NOT NULL OR service_request_id IS NOT NULL
    )
);

-- Essential booking lookup (customer support, quick access)
-- With these two indexes:
CREATE INDEX idx_booking_reference ON bookings(booking_reference);
CREATE INDEX idx_booking_seeker_reference ON bookings(seeker_user_id, booking_reference);

-- User booking management (covers both seeker and provider patterns)
CREATE INDEX idx_booking_seeker_status ON bookings(seeker_user_id, status, scheduled_start);
CREATE INDEX idx_booking_provider_status ON bookings(provider_user_id, status, scheduled_start);

-- Calendar and scheduling operations
CREATE INDEX idx_booking_schedule ON bookings(scheduled_start, scheduled_end, status) 
    WHERE scheduled_start IS NOT NULL;

-- Payment and financial operations
CREATE INDEX idx_booking_payment ON bookings(payment_status, paid_at, agreed_price) 
    WHERE payment_status IS NOT NULL;

-- Admin operations and analytics
CREATE INDEX idx_booking_admin ON bookings(status, created_at, provider_user_id);


-- =====================================================
-- PROFILE INTERVIEW DATA (Optimized version)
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

-- Essential indexes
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

-- Only the vector search index - the UNIQUE constraint handles interview_id lookups
CREATE INDEX idx_interview_embedding_vector ON interview_embeddings 
    USING hnsw (embedding vector_cosine_ops);

-- =====================================================
-- TRIGGERS (Improved version)
-- =====================================================

-- Enhanced function to update the updated_at timestamp
-- Only updates when data actually changes for better performance
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    -- Only update if the row has actually changed
    IF NEW IS DISTINCT FROM OLD THEN
        NEW.updated_at = CURRENT_TIMESTAMP;
    END IF;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to all tables with updated_at columns
CREATE TRIGGER update_users_updated_at 
    BEFORE UPDATE ON users 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_seeker_profiles_updated_at 
    BEFORE UPDATE ON seeker_profiles 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_provider_profiles_updated_at 
    BEFORE UPDATE ON provider_profiles 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_categories_updated_at 
    BEFORE UPDATE ON categories 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_services_updated_at 
    BEFORE UPDATE ON services 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_service_requests_updated_at 
    BEFORE UPDATE ON service_requests 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_bookings_updated_at 
    BEFORE UPDATE ON bookings 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add missing updated_at column and trigger for seeker_saved_providers
-- (in case users change notes or list categories)
ALTER TABLE seeker_saved_providers ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

CREATE TRIGGER update_seeker_saved_providers_updated_at 
    BEFORE UPDATE ON seeker_saved_providers 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Optional: Add updated_at to interview tables if you plan to modify them after creation
ALTER TABLE profile_interviews ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

CREATE TRIGGER update_profile_interviews_updated_at 
    BEFORE UPDATE ON profile_interviews 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE interview_embeddings ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

CREATE TRIGGER update_interview_embeddings_updated_at 
    BEFORE UPDATE ON interview_embeddings 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

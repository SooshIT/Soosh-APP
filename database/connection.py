from databases import Database

# Database URL with your credentials
DATABASE_URL = "postgresql://postgres:SpiritOfEternity@localhost:5432/shoosh_prototype_001"

# Async database connection
database = Database(DATABASE_URL)
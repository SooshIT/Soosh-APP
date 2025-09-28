import asyncio
import json
from database.connection import database

async def extract_categories():
    """Extract all categories and subcategories from database and save to file"""

    # Connect to database
    await database.connect()

    try:
        # Get all categories with their hierarchy
        query = """
            SELECT id, parent_id, category_name, category_slug, level, icon_name,
                   typical_price_range, required_certifications, typical_duration_minutes,
                   keywords, is_active, display_order, created_at
            FROM categories
            WHERE is_active = true
            ORDER BY level, display_order, category_name
        """

        categories = await database.fetch_all(query)

        # Organize categories by level (0 = main categories, 1+ = subcategories)
        organized_categories = {
            "main_categories": [],
            "subcategories": []
        }

        for category in categories:
            category_data = {
                "id": str(category["id"]),
                "name": category["category_name"],
                "slug": category["category_slug"],
                "level": category["level"],
                "parent_id": str(category["parent_id"]) if category["parent_id"] else None,
                "keywords": category["keywords"] or [],
                "typical_price_range": category["typical_price_range"],
                "typical_duration_minutes": category["typical_duration_minutes"]
            }

            if category["level"] == 0:
                organized_categories["main_categories"].append(category_data)
            else:
                organized_categories["subcategories"].append(category_data)

        # Save to JSON file
        with open("categories_context.json", "w", encoding="utf-8") as f:
            json.dump(organized_categories, f, indent=2, ensure_ascii=False)

        print(f"Extracted {len(organized_categories['main_categories'])} main categories")
        print(f"Extracted {len(organized_categories['subcategories'])} subcategories")
        print("Categories saved to categories_context.json")

        return organized_categories

    finally:
        await database.disconnect()

if __name__ == "__main__":
    asyncio.run(extract_categories())
import pandas as pd
import json

def convert_excel_to_json():
    """Convert CategoryTree.xlsx to categories_context.json"""

    # Read the Excel file
    df = pd.read_excel("CategoryTree.xlsx")

    print("Excel columns:", df.columns.tolist())
    print("First few rows:")
    print(df.head())

    # Organize categories structure
    categories_data = {
        "main_categories": [],
        "subcategories": [],
        "all_categories": []
    }

    # Convert each row to category data
    for index, row in df.iterrows():
        category_entry = {}

        # Add all non-null columns to the category entry
        for col in df.columns:
            if pd.notna(row[col]):
                category_entry[col] = row[col]

        categories_data["all_categories"].append(category_entry)

    # Save to JSON file
    with open("categories_context.json", "w", encoding="utf-8") as f:
        json.dump(categories_data, f, indent=2, ensure_ascii=False, default=str)

    print(f"Converted {len(categories_data['all_categories'])} categories")
    print("Categories saved to categories_context.json")

    return categories_data

if __name__ == "__main__":
    convert_excel_to_json()
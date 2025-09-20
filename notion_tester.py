import requests
import json
import os
from datetime import datetime

def test_notion_simple():
    """Simple test with your existing database"""
    
    # Your credentials - load from environment variables
    NOTION_TOKEN = os.getenv("NOTION_TOKEN")
    NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "274ddaf12fe880a0a8c3d085ee7299a3")  # Extracted from your URL
    
    if not NOTION_TOKEN:
        print("❌ Error: NOTION_TOKEN environment variable not set!")
        return False
    
    headers = {
        'Authorization': f'Bearer {NOTION_TOKEN}',
        'Content-Type': 'application/json',
        'Notion-Version': '2022-06-28'  # Try older stable version first
    }
    
    print("🧪 Simple Notion Test")
    print("=" * 20)
    
    # Step 1: Test connection
    print("1. Testing connection...")
    user_url = "https://api.notion.com/v1/users/me"
    response = requests.get(user_url, headers=headers)
    
    if response.status_code == 200:
        print("✅ Connection successful")
    else:
        print(f"❌ Connection failed: {response.status_code}")
        return False
    
    # Step 2: Get database info with different API versions
    print("\n2. Testing database access...")
    
    api_versions = ['2022-06-28', '2025-09-03']
    
    for version in api_versions:
        print(f"\n   Testing API version: {version}")
        test_headers = headers.copy()
        test_headers['Notion-Version'] = version
        
        db_url = f"https://api.notion.com/v1/databases/{NOTION_DATABASE_ID}"
        response = requests.get(db_url, headers=test_headers)
        
        if response.status_code == 200:
            db_data = response.json()
            properties = db_data.get('properties', {})
            print(f"   ✅ Database accessible with {len(properties)} properties")
            
            if properties:
                print("   Properties found:")
                for prop_name, prop_info in properties.items():
                    prop_type = prop_info.get('type', 'unknown')
                    print(f"     - '{prop_name}': {prop_type}")
                
                # Try to create a test page
                print(f"\n   Testing page creation...")
                success = test_page_creation(test_headers, NOTION_DATABASE_ID, properties)
                
                if success:
                    print(f"🎉 SUCCESS! Working configuration found:")
                    print(f"   API Version: {version}")
                    print(f"   Database ID: {NOTION_DATABASE_ID}")
                    return True
            else:
                print("   ⚠️  No properties found")
        else:
            error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
            print(f"   ❌ Failed: {response.status_code}")
            if 'message' in error_data:
                print(f"   Error: {error_data['message']}")
    
    print("\n❌ No working configuration found")
    return False

def test_page_creation(headers, database_id, properties):
    """Test creating a page with actual database properties"""
    
    # Find the title property (required)
    title_property = None
    for prop_name, prop_info in properties.items():
        if prop_info.get('type') == 'title':
            title_property = prop_name
            break
    
    if not title_property:
        print("     ❌ No title property found")
        return False
    
    # Create minimal test data
    test_properties = {
        title_property: {
            "title": [{"text": {"content": f"Test Entry - {datetime.now().strftime('%H:%M:%S')}"}}]
        }
    }
    
    # Add other simple properties if they exist
    for prop_name, prop_info in properties.items():
        if prop_name == title_property:
            continue
            
        prop_type = prop_info.get('type')
        
        try:
            if prop_type == 'number':
                test_properties[prop_name] = {"number": 42}
            elif prop_type == 'rich_text':
                test_properties[prop_name] = {"rich_text": [{"text": {"content": "Test description"}}]}
            elif prop_type == 'date':
                test_properties[prop_name] = {"date": {"start": datetime.now().strftime("%Y-%m-%d")}}
            elif prop_type == 'select':
                # Get first available option
                options = prop_info.get('select', {}).get('options', [])
                if options:
                    test_properties[prop_name] = {"select": {"name": options[0]['name']}}
            elif prop_type == 'multi_select':
                # Get first available option
                options = prop_info.get('multi_select', {}).get('options', [])
                if options:
                    test_properties[prop_name] = {"multi_select": [{"name": options[0]['name']}]}
        except:
            continue  # Skip problematic properties
    
    # Create the page
    page_data = {
        "parent": {"database_id": database_id},
        "properties": test_properties
    }
    
    page_url = "https://api.notion.com/v1/pages"
    response = requests.post(page_url, headers=headers, json=page_data)
    
    if response.status_code == 200:
        page_info = response.json()
        page_url = page_info.get('url', 'N/A')
        print(f"     ✅ Test page created successfully!")
        print(f"     🔗 Page URL: {page_url}")
        return True
    else:
        error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
        print(f"     ❌ Page creation failed: {response.status_code}")
        if 'message' in error_data:
            print(f"     Error: {error_data['message']}")
        return False

def create_working_database():
    """Create a new simple database that definitely works"""
    
    NOTION_TOKEN = os.getenv("NOTION_TOKEN")
    
    if not NOTION_TOKEN:
        print("❌ Error: NOTION_TOKEN environment variable not set!")
        return False
    
    headers = {
        'Authorization': f'Bearer {NOTION_TOKEN}',
        'Content-Type': 'application/json',
        'Notion-Version': '2022-06-28'
    }
    
    print("\n🏗️ Creating new working database...")
    
    # First, find a parent page
    search_url = "https://api.notion.com/v1/search"
    search_data = {
        "query": "",
        "filter": {"value": "page", "property": "object"},
        "page_size": 5
    }
    
    response = requests.post(search_url, headers=headers, json=search_data)
    
    if response.status_code != 200:
        print("❌ Could not find parent pages")
        return None
    
    pages = response.json().get('results', [])
    if not pages:
        print("❌ No pages found to create database in")
        return None
    
    parent_page_id = pages[0]['id']
    print(f"   Using parent page: {parent_page_id[:8]}...")
    
    # Create database with simple structure
    database_data = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "title": [{"type": "text", "text": {"content": "LeetCode Test Database"}}],
        "properties": {
            "Name": {"title": {}},  # Simple title property
            "Problem ID": {"number": {}},
            "Difficulty": {
                "select": {
                    "options": [
                        {"name": "Easy", "color": "green"},
                        {"name": "Medium", "color": "yellow"},
                        {"name": "Hard", "color": "red"}
                    ]
                }
            },
            "Status": {
                "select": {
                    "options": [
                        {"name": "Solved", "color": "green"},
                        {"name": "In Progress", "color": "yellow"}
                    ]
                }
            }
        }
    }
    
    db_url = "https://api.notion.com/v1/databases"
    response = requests.post(db_url, headers=headers, json=database_data)
    
    if response.status_code == 200:
        db_info = response.json()
        db_id = db_info['id'].replace('-', '')
        print(f"✅ New database created!")
        print(f"   Database ID: {db_id}")
        print(f"   Database URL: {db_info.get('url', 'N/A')}")
        
        # Test the new database
        print("\n   Testing new database...")
        properties = db_info.get('properties', {})
        success = test_page_creation(headers, db_id, properties)
        
        if success:
            print(f"\n🎉 NEW WORKING DATABASE READY!")
            print(f"📋 UPDATE YOUR SCRIPTS:")
            print(f"   NOTION_DATABASE_ID = \"{db_id}\"")
            print(f"   NOTION_API_VERSION = \"2022-06-28\"")
            return db_id
        else:
            print("⚠️ Database created but test failed")
            return db_id
    else:
        error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
        print(f"❌ Database creation failed: {response.status_code}")
        if 'message' in error_data:
            print(f"   Error: {error_data['message']}")
        return None

if __name__ == "__main__":
    print("🚀 Simple Notion Database Test")
    print("This script will test your current database and create a new one if needed.\n")
    
    # Test existing database
    success = test_notion_simple()
    
    if not success:
        print("\n" + "="*50)
        print("Current database has issues. Creating a new one...")
        new_db_id = create_working_database()
        
        if new_db_id:
            print(f"\n✨ Use this new database ID in your main script:")
            print(f"   {new_db_id}")
        else:
            print("\n❌ Could not create working database")
            print("\n💡 Manual steps:")
            print("1. Go to Notion and create a simple database manually")
            print("2. Add these properties: Name (Title), Problem ID (Number), Difficulty (Select)")
            print("3. Share the database with your integration")
            print("4. Copy the database ID from the URL")
    
    print("\n🏁 Test complete!")
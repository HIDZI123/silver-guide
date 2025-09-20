# Setup Instructions

## Environment Variables Setup

This project requires environment variables for API credentials. **Never commit your actual API tokens to Git.**

### Step 1: Create your environment file
```bash
cp .env.example .env
```

### Step 2: Add your credentials to `.env`
```bash
# Get your token from: https://www.notion.so/my-integrations
NOTION_TOKEN=ntn_your_actual_token_here

# Extract from your database URL: https://www.notion.so/DATABASE_ID?v=...
NOTION_DATABASE_ID=your_actual_database_id_here
```

### Step 3: Load environment variables (Windows PowerShell)
```powershell
# Option 1: Load from .env file (if using python-dotenv)
# The scripts will automatically load from .env file

# Option 2: Set manually for current session
$env:NOTION_TOKEN="your_token_here"
$env:NOTION_DATABASE_ID="your_database_id_here"

# Option 3: Set permanently (system-wide)
[System.Environment]::SetEnvironmentVariable("NOTION_TOKEN", "your_token_here", "User")
[System.Environment]::SetEnvironmentVariable("NOTION_DATABASE_ID", "your_database_id_here", "User")
```

### Step 4: Verify setup
Run the test script to verify your environment variables are working:
```bash
python notion_tester.py
```

## Security Notes

- ✅ The `.env` file is ignored by Git (never committed)
- ✅ API tokens are loaded from environment variables
- ✅ Example configuration provided in `.env.example`
- ❌ Never hardcode API tokens in source code
- ❌ Never commit `.env` files to version control

## Getting Your Notion API Token

1. Go to https://www.notion.so/my-integrations
2. Click "New integration"
3. Give it a name and select your workspace
4. Copy the "Internal Integration Token"
5. Add your integration to your Notion database by:
   - Opening your database in Notion
   - Click the "..." menu → "Add connections" 
   - Select your integration
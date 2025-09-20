import time
import requests
import json
from datetime import datetime
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import re
import pickle

class LeetCodeIntegration:
    def __init__(self, notion_token, notion_database_id):
        self.notion_token = notion_token
        self.notion_database_id = notion_database_id
        self.notion_headers = {
            'Authorization' : f'Bearer {notion_token}',
            'Content-Type' : 'application/json',
            'Notion-Version' : '2022-06-28'  # Use stable API version
        }
        self.leetcode_session: None
        self.driver = None
        self.session_file = "leetcode_session.json"
        self.cookies_file = "leetcode_cookies.pkl"
        
    def setup_selenium_driver(self):
        """Setup Chrome Driver for web Scraping"""
        chrome_options = Options()
        # chrome_options.add_argument('--headless') # Remove this to see browser
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=chrome_options)
        # Hide automation
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return self.driver

    def load_saved_session(self):
        """Load saved session from files"""
        try:
            print("🔄 Loading saved session...")
            
            # Check if session files exist
            if not os.path.exists(self.session_file) or not os.path.exists(self.cookies_file):
                print("❌ No saved session found.")
                print("💡 Please run 'python auth_setup.py' first to setup authentication.")
                return False
            
            # Load session data
            with open(self.session_file, 'r') as f:
                session_data = json.load(f)
            
            with open(self.cookies_file, 'rb') as f:
                cookies = pickle.load(f)
            
            # Check session age
            session_age = time.time() - session_data['timestamp']
            hours_old = session_age / 3600
            
            print(f"📅 Session age: {hours_old:.1f} hours")
            
            if session_age > 7 * 24 * 60 * 60:  # 7 days
                print("⚠️  Session is older than 7 days and might be expired.")
            
            # Load LeetCode and apply cookies
            print("🌐 Applying saved session to browser...")
            self.driver.get("https://leetcode.com")
            time.sleep(2)
            
            # Add each cookie
            cookies_added = 0
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                    cookies_added += 1
                except Exception as e:
                    # Some cookies might not be valid for the current domain
                    continue
            
            print(f"🍪 Applied {cookies_added}/{len(cookies)} cookies")
            
            # Test if session works
            return self.verify_session()
            
        except Exception as e:
            print(f"❌ Error loading saved session: {e}")
            return False
    
    def verify_session(self):
        """Verify that the loaded session is working"""
        try:
            print("🔍 Verifying session...")
            
            # Navigate to a page that requires authentication
            self.driver.get("https://leetcode.com/problemset/")
            time.sleep(3)
            
            current_url = self.driver.current_url
            
            # Check if redirected to login
            if "login" in current_url.lower():
                print("❌ Session expired - redirected to login")
                print("💡 Please run 'python auth_setup.py' to re-authenticate")
                return False
            
            # Try to find user-specific elements
            try:
                # Look for user avatar, profile menu, or other logged-in indicators
                user_indicators = self.driver.find_elements(By.CSS_SELECTOR, 
                    '[data-cypress="navbar-user-avatar"], .avatar, [class*="user-avatar"], [data-track-click="profile"]')
                
                if user_indicators:
                    print("✅ Session verified - user elements found")
                    return True
                else:
                    # Try alternative verification
                    # Check if we can access submissions page
                    self.driver.get("https://leetcode.com/submissions/")
                    time.sleep(2)
                    
                    if "login" not in self.driver.current_url.lower():
                        print("✅ Session verified - can access submissions")
                        return True
                    else:
                        print("❌ Session verification failed")
                        return False
                        
            except Exception as e:
                print(f"⚠️  Could not verify user elements, but session might still work: {e}")
                return True  # Assume it works and let other methods handle failures
                
        except Exception as e:
            print(f"❌ Error verifying session: {e}")
            return False

    def login_to_leetcode_with_session(self):
        """Login using saved session instead of username/password"""
        try:
            print("🔐 Authenticating with LeetCode...")
            
            if self.load_saved_session():
                print("✅ Successfully authenticated using saved session!")
                return True
            else:
                print("❌ Failed to authenticate with saved session")
                print("\n💡 To fix this issue:")
                print("1. Run: python auth_setup.py")
                print("2. Complete manual login in the browser")
                print("3. Then run this script again")
                return False
                
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return False

    def get_problem_details(self, problem_slug):
        """ Fetch Problem Details from Leetcode GraphQl API"""
        graphql_url = "https://leetcode.com/graphql"
        
        query = {
            "query": """
                query questionData($titleSlug: String!){
                    question(titleSlug: $titleSlug){
                        questionId
                        title,
                        content,
                        difficulty,
                        topicTags{
                            name
                        }
                        stats
                    }
                }
            """,
            "variables" : {"titleSlug" : problem_slug}
        }
        
        try:
            #Get Cookies from Selenium Session for authenticated Request
            cookie = {cookie['name'] : cookie['value'] for cookie in self.driver.get_cookies()}
            
            response = requests.post(graphql_url, json=query, cookies=cookie)
            data = response.json()
            
            if 'data' in data and data['data']['question']:
                question = data['data']['question']
                
                return {
                    'id' : question['questionId'],
                    'title' : question['title'],
                    'content' : question['content'],
                    'difficulty': question['difficulty'],
                    'tags': [tag['name'] for tag in question['topicTags']]
                }
            else:
                print(f"Failed to fetch problem details for {problem_slug}")
                return None
            
        except Exception as e:
            print(f"Error fetching Problem details: {e}")
            return None
    
    def get_latest_submission(self, problem_slug):
        """Get Latest accepted Submission for a problem"""
        try:
            # First try the problem page itself
            problem_url = f"https://leetcode.com/problems/{problem_slug}/"
            print(f"Navigating to problem page: {problem_url}")
            self.driver.get(problem_url)
            
            # Wait for the page to load
            print("Waiting for problem page to load...")
            wait = WebDriverWait(self.driver, 20)
            time.sleep(5)
            
            # Check if there's a "My Submissions" or similar button/link on the problem page
            print("Looking for submissions section on problem page...")
            
            # Try to find submissions section or button
            submission_elements = []
            submission_selectors = [
                "a[href*='submissions']",
                "button[class*='submission']",
                "[class*='my-submission']",
                "[class*='submissions']",
                "a:contains('Submissions')",
                "button:contains('Submissions')",
                "[data-track-click*='submission']"
            ]
            
            for selector in submission_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        print(f"Found {len(elements)} submission-related elements with {selector}")
                        submission_elements.extend(elements)
                except:
                    continue
            
            # Try to find any submission status on the problem page itself
            accepted_indicators = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'Accepted') or contains(text(), 'Solved')]")
            if accepted_indicators:
                print(f"Found {len(accepted_indicators)} accepted/solved indicators on problem page")
            
            # Look for a submissions tab or section
            tabs_or_sections = self.driver.find_elements(By.CSS_SELECTOR, "[role='tab'], .tab, [class*='tab']")
            for tab in tabs_or_sections:
                if "submission" in tab.text.lower():
                    print(f"Found submissions tab: {tab.text}")
                    try:
                        tab.click()
                        time.sleep(3)
                        break
                    except:
                        continue
            
            # Now try the traditional submissions page approach
            submission_list_url = f"https://leetcode.com/problems/{problem_slug}/submissions/"
            print(f"Navigating to submissions page: {submission_list_url}")
            self.driver.get(submission_list_url)
            
            # Wait for the submission list to be loaded
            print("Waiting for submissions to load...")
            time.sleep(8)  # Increased wait time
            
            # Enhanced debugging
            print("Debugging: Checking submissions page content...")
            try:
                page_title = self.driver.title
                print(f"Page title: {page_title}")
                
                # Check page source for debugging
                page_source = self.driver.page_source
                
                # Look for common LeetCode submission page indicators
                indicators_found = []
                indicators_to_check = [
                    ("accepted", "accepted" in page_source.lower()),
                    ("submission", "submission" in page_source.lower()),
                    ("runtime", "runtime" in page_source.lower()),
                    ("memory", "memory" in page_source.lower()),
                    ("status", "status" in page_source.lower())
                ]
                
                for indicator, found in indicators_to_check:
                    if found:
                        indicators_found.append(indicator)
                        print(f"✓ Found '{indicator}' in page source")
                    else:
                        print(f"✗ '{indicator}' not found in page source")
                
                if not indicators_found:
                    print("❌ This doesn't appear to be a submissions page")
                    
                    # Check if we're redirected or blocked
                    current_url = self.driver.current_url
                    print(f"Current URL: {current_url}")
                    
                    if "login" in current_url:
                        print("❌ Redirected to login - session may have expired")
                        return None
                    
            except Exception as debug_e:
                print(f"Debug error: {debug_e}")
            
            # Try a completely different approach - look for any table or list structure
            print("Trying alternative element detection...")
            
            # Wait for any dynamic content
            time.sleep(5)
            
            # Look for any structure that might contain submissions
            container_selectors = [
                "table",
                "[role='table']",
                "[class*='table']",
                ".ant-table",
                "[class*='list']",
                ".submission-list",
                "[data-track-click]",
                "[class*='row']",
                "tbody",
                ".ant-table-tbody"
            ]
            
            found_containers = []
            for selector in container_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        found_containers.append((selector, len(elements)))
                        print(f"Found {len(elements)} containers with {selector}")
                except:
                    continue
            
            if not found_containers:
                print("❌ No submission containers found")
                
                # Last resort - try to extract any visible text that mentions accepted
                try:
                    body = self.driver.find_element(By.TAG_NAME, "body")
                    body_text = body.text
                    
                    if "accepted" in body_text.lower():
                        print("✓ Found 'accepted' in page text, but couldn't locate clickable elements")
                        
                        # Try to find any links or buttons in the entire page
                        all_clickable = self.driver.find_elements(By.CSS_SELECTOR, "a, button, [onclick], [data-track-click]")
                        print(f"Found {len(all_clickable)} total clickable elements on page")
                        
                        # Look through clickable elements for anything submission-related
                        for element in all_clickable:
                            try:
                                element_text = element.text.lower()
                                if "accept" in element_text or "submiss" in element_text:
                                    print(f"Found potentially relevant element: {element.text[:50]}...")
                                    
                                    # Try clicking it
                                    try:
                                        self.driver.execute_script("arguments[0].click();", element)
                                        time.sleep(3)
                                        
                                        # Check if we navigated to a submission detail page
                                        new_url = self.driver.current_url
                                        if "submission" in new_url:
                                            print(f"✓ Successfully navigated to submission: {new_url}")
                                            break
                                    except:
                                        continue
                            except:
                                continue
                                
                except Exception as e:
                    print(f"Error in fallback text search: {e}")
                
                return None
            
            # If we found containers, try to find accepted submissions within them
            print("Searching for accepted submissions in found containers...")
            
            accepted_submission_element = None
            
            # Strategy: Look for "Accepted" text anywhere and find its clickable parent
            try:
                accepted_texts = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'Accepted')]")
                print(f"Found {len(accepted_texts)} elements with 'Accepted' text")
                
                for accepted_text in accepted_texts:
                    try:
                        # Try to find a clickable ancestor
                        clickable_ancestors = [
                            "./ancestor::a[1]",
                            "./ancestor::button[1]",
                            "./ancestor::*[@onclick][1]",
                            "./ancestor::*[@data-track-click][1]",
                            "./ancestor::tr[1]",
                            "./ancestor::*[@role='row'][1]",
                            "./parent::*",
                            "./.."
                        ]
                        
                        for ancestor_xpath in clickable_ancestors:
                            try:
                                ancestor = accepted_text.find_element(By.XPATH, ancestor_xpath)
                                
                                # Check if this ancestor seems clickable
                                tag_name = ancestor.tag_name.lower()
                                has_click_attribute = (
                                    ancestor.get_attribute("onclick") or
                                    ancestor.get_attribute("data-track-click") or
                                    tag_name in ["a", "button"] or
                                    ancestor.get_attribute("href")
                                )
                                
                                if has_click_attribute or tag_name in ["tr", "td"]:
                                    accepted_submission_element = ancestor
                                    print(f"✓ Found clickable accepted submission element: {tag_name}")
                                    break
                                    
                            except:
                                continue
                        
                        if accepted_submission_element:
                            break
                        
                    except Exception as e:
                        continue
                        
            except Exception as e:
                print(f"Error finding accepted submissions: {e}")
            
            if not accepted_submission_element:
                print("❌ Could not find any clickable accepted submission")
                return None
            
            # Click on the accepted submission
            print("Found an accepted submission. Clicking to view details...")
            try:
                # Scroll into view and click
                self.driver.execute_script("arguments[0].scrollIntoView(true);", accepted_submission_element)
                time.sleep(2)
                self.driver.execute_script("arguments[0].click();", accepted_submission_element)
                time.sleep(5)
                
                print(f"Clicked submission, current URL: {self.driver.current_url}")
                
            except Exception as click_e:
                print(f"Error clicking submission: {click_e}")
                return None
            
            # Extract the submission code
            print("Attempting to extract submission code...")
            
            # Wait longer for the submission page to fully load
            time.sleep(8)
            
            # Try multiple approaches to get the code
            code_extraction_methods = [
                # Method 1: Monaco Editor
                ("Monaco Editor .view-lines", "div.monaco-editor .view-lines"),
                ("Monaco Editor container", "div.monaco-editor"),
                ("Monaco Editor textarea", "div.monaco-editor textarea"),
                
                # Method 2: Standard code elements
                ("Pre code", "pre code"),
                ("Code element", "code"),
                ("Highlight pre", ".highlight pre"),
                
                # Method 3: Text areas and inputs
                ("Textarea", "textarea"),
                ("Input", "input[type='text']"),
                
                # Method 4: Generic code containers
                ("Code container", "[class*='code']"),
                ("Editor container", "[class*='editor']"),
                ("Source container", "[class*='source']"),
            ]
            
            submission_code = None
            
            for method_name, selector in code_extraction_methods:
                try:
                    print(f"Trying {method_name}...")
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    
                    for element in elements:
                        # Try multiple ways to get text
                        text_sources = [
                            element.text,
                            element.get_attribute('value'),
                            element.get_attribute('textContent'),
                            element.get_attribute('innerText')
                        ]
                        
                        for text in text_sources:
                            if text and len(text.strip()) > 50:  # Reasonable code length
                                # Basic validation - should look like code
                                if any(keyword in text.lower() for keyword in ['class', 'def', 'function', 'public', 'private', 'return', '{', '}', 'if', 'for']):
                                    submission_code = text.strip()
                                    print(f"✅ Found code using {method_name} ({len(submission_code)} chars)")
                                    break
                        
                        if submission_code:
                            break
                    
                    if submission_code:
                        break
                        
                except Exception as e:
                    print(f"{method_name} failed: {e}")
                    continue
            
            if not submission_code:
                print("❌ Could not extract code from submission page")
                print("Debug info:")
                try:
                    current_url = self.driver.current_url
                    page_title = self.driver.title
                    print(f"  Current URL: {current_url}")
                    print(f"  Page title: {page_title}")
                    
                    # Show some page content for debugging
                    body = self.driver.find_element(By.TAG_NAME, "body")
                    body_text = body.text
                    if len(body_text) > 0:
                        print(f"  Page content preview: {body_text[:300]}...")
                        
                except:
                    pass
                
                return None
            
            submission_url = self.driver.current_url
            
            print(f"✅ Successfully extracted submission code!")
            print(f"   Code length: {len(submission_code)} characters")
            print(f"   Submission URL: {submission_url}")
            
            return {
                'code': submission_code,
                'url': submission_url,
                'timestamp': datetime.now().isoformat()
            }
        
        except Exception as e:
            print(f"Error getting latest submission: {e}")
            import traceback
            traceback.print_exc()
            return None
        
    def detect_language(self, code):
        """Detect Programming Language from code synntax"""
        code_lower = code.lower()
        
        if 'class Solution:' in code or 'def ' in code and ':' in code:
            return 'python'
        elif 'public class Solution' in code or 'public ' in code and '{' in code:
            return 'java'
        elif '#include' in code or 'int main(' in code:
            return 'cpp'
        elif 'var ' in code and '=>' in code or 'function' in code:
            return 'javascript'
        elif 'func ' in code and '{' in code:
            return 'go'
        else:
            return 'plain text'
        
    
    def create_notion_page(self, problem_data, submission_data):
        """Create a new Page in Notion Database with the correct property structure"""
        notion_url = f"https://api.notion.com/v1/pages"
        
        # Clean HTML content from description
        description = re.sub(r'<[^>]+>', '', problem_data['content'])
        description = description.strip()[:2000]  # Limit to 2000 chars to avoid API limits
        
        # Get the submission URL instead of code
        submission_url = submission_data.get('url', 'No URL available')
        
        # Page structure matching your database properties
        page_data = {
            "parent": {"database_id": self.notion_database_id},
            "properties": {
                "Problem id": {
                    "number": int(problem_data['id'])
                },
                "Title": {  # This is the title property
                    "title": [{"text": {"content": problem_data['title']}}]
                },
                "Description": {
                    "rich_text": [{"text": {"content": description}}]
                },
                "Difficulty": {
                    "select": {"name": problem_data['difficulty']}
                },
                "Topic tags": {
                    "multi_select": [{"name": tag} for tag in problem_data['tags'][:10]]  # Limit to 10 tags
                },
                "Solution Link": {  # Changed from "Code" to "Solution Link"
                    "url": submission_url  # Store as URL property instead of rich_text
                }
            }
        }
        
        try:
            print(f"Creating Notion table entry for: {problem_data['title']}")
            response = requests.post(notion_url, headers=self.notion_headers, json=page_data)
            
            if response.status_code == 200:
                page_url = response.json().get('url', 'N/A')
                print(f"✅ Successfully created Notion table entry for {problem_data['title']}")
                print(f"   📄 Page URL: {page_url}")
                print(f"   🔗 Solution URL: {submission_url}")
                return response.json()
            else:
                print(f"❌ Failed to create Notion table entry: {response.status_code}")
                error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
                
                if response.status_code == 400:
                    error_message = error_data.get('message', 'Unknown error')
                    print(f"   Error: {error_message}")
                    
                    # Handle common errors
                    if "not a property that exists" in error_message.lower():
                        print("   💡 Property name mismatch detected.")
                        print("   🔄 Trying with flexible property mapping...")
                        return self.create_flexible_notion_page(problem_data, submission_data)
                    
                    elif "validation_error" in error_message:
                        print("   💡 Database schema validation error.")
                        print("   🔄 Trying with flexible structure...")
                        return self.create_flexible_notion_page(problem_data, submission_data)
                
                print(f"   Full error response: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Error creating Notion table entry: {e}")
            return None

    def create_flexible_notion_page(self, problem_data, submission_data):
        """Create Notion page with flexible property handling"""
        notion_url = f"https://api.notion.com/v1/pages"
        
        # Clean data
        description = re.sub(r'<[^>]+>', '', problem_data['content']).strip()[:1500]
        submission_url = submission_data.get('url', 'No URL available')
        
        # Start with minimal required properties - just title
        page_data = {
            "parent": {"database_id": self.notion_database_id},
            "properties": {
                "Title": {  # Title is usually required
                    "title": [{"text": {"content": f"#{problem_data['id']} - {problem_data['title']}"}}]
                }
            }
        }
        
        # Try to add other properties one by one
        optional_properties = [
            ("Problem id", {"number": int(problem_data['id'])}),
            ("Difficulty", {"select": {"name": problem_data['difficulty']}}),
            ("Description", {"rich_text": [{"text": {"content": description}}]}),
            ("Solution Link", {"url": submission_url}),  # Changed from Code to Solution Link with URL type
            ("Topic tags", {"multi_select": [{"name": tag} for tag in problem_data['tags'][:5]]})
        ]
        
        # Test each property individually
        for prop_name, prop_value in optional_properties:
            try:
                # Test this property by creating a temporary page data
                test_data = page_data.copy()
                test_data["properties"][prop_name] = prop_value
                
                # Make a test request (we could optimize this by using schema validation instead)
                print(f"   Testing property: {prop_name}")
                
                # For now, just add it and handle errors in final creation
                page_data["properties"][prop_name] = prop_value
                print(f"   ✅ Added property: {prop_name}")
                    
            except Exception as e:
                print(f"   ⚠️  Error with property {prop_name}: {e}")
                continue
        
        # Final creation attempt
        try:
            print(f"Creating flexible Notion entry...")
            response = requests.post(notion_url, headers=self.notion_headers, json=page_data)
            
            if response.status_code == 200:
                page_url = response.json().get('url', 'N/A')
                print(f"✅ Successfully created flexible Notion entry for {problem_data['title']}")
                print(f"   📄 Page URL: {page_url}")
                print(f"   🔗 Solution URL: {submission_url}")
                return response.json()
            else:
                print(f"❌ Flexible creation failed: {response.status_code}")
                error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
                print(f"   Response: {error_data}")
                return None
                
        except Exception as e:
            print(f"❌ Error in flexible creation: {e}")
            return None

    def process_problem(self, porblem_slug):
        """Complete Workflow: get Problem details, submission, and create a Notion Page"""
        print(f"Processing problem: {porblem_slug}")
        
        #Get problem details
        problem_data = self.get_problem_details(porblem_slug)
        if not problem_data:
            return False
        
        #Get Latest Submisison
        submission_data = self.get_latest_submission(porblem_slug)
        if not submission_data:
            return False
        
        #Create Notion Page
        notion_page = self.create_notion_page(problem_data, submission_data)
        if notion_page:
            print(f"✅ Successfully processed {problem_data['title']}")
            return True
        
        else:
            print(f"❌ Failed to process {problem_data['title']}")
            return False
        
    def monitor_submission(self, check_intervals = 300):
        """Monitor for new Submisison and automatically Process Them"""
        print("Starting submisison monitoring...")
        processed_problems = set()
        
        while True:
            try:
                #Get Recent Submisison page
                self.driver.get("https://leetcode.com/submissions/")
                time.sleep(3)
                
                #Find Accepted submisison
                accepted_rows = self.driver.find_elements(
                    By.XPATH, "//span[contains(text(), 'Accepted')]/ancestor::tr"
                )
                
                
                for row in accepted_rows[:5]:
                    try:
                        #Extract Problem Link
                        problem_link = row.find_element(By.CSS_SELECTOR, "a[href*='/problems/']")
                        problem_url = problem_link.get_attribute('href')
                        problem_slug = problem_url.split('/problems/')[1].split('/')[0]
                        
                        
                        if problem_slug not in processed_problems:
                            print(f"New solved problem detected: {problem_slug}")
                            if self.process_problem(problem_slug):
                                processed_problems.add(problem_slug)
                                
                    except Exception as e:
                        print(F"Error processing Submisison row: {e}")
                        continue
                
                print(f"Waiting {check_intervals} seconds before next Check...")
                time.sleep(check_intervals)
                
            except KeyboardInterrupt:
                print("Monitoring stopped by user")
                break
            except Exception as e:
                print(f"Error in monitoring loop: {e}")
                time.sleep(60)
    
    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
    
# Configuration helper and usage example
def setup_configuration():
    """Helper function to set up configuration"""
    print("🔧 LeetCode to Notion Automation Setup")
    print("=====================================")
    
    config = {}
    
    print("\n1. Notion Configuration:")
    print("   - Go to https://www.notion.so/my-integrations")
    print("   - Create a new integration and copy the token")
    config['NOTION_TOKEN'] = input("   Enter your Notion Integration Token: ").strip()
    
    print("\n   - Copy your 'project-planner' database ID from the URL")
    print("   - Example: https://notion.so/your-workspace/DATABASE_ID?v=...")
    config['NOTION_DATABASE_ID'] = input("   Enter your Database ID: ").strip()
    
    print("\n2. LeetCode Configuration:")
    config['LEETCODE_USERNAME'] = input("   Enter your LeetCode username: ").strip()
    config['LEETCODE_PASSWORD'] = input("   Enter your LeetCode password: ").strip()
    
    return config

def test_single_problem(integration, problem_slug):
    """Test the integration with a single problem"""
    print(f"\n🧪 Testing with problem: {problem_slug}")
    print("Make sure you have an accepted submission for this problem!")
    
    if integration.process_problem(problem_slug):
        print("✅ Test successful! Check your Notion database.")
        return True
    else:
        print("❌ Test failed. Check the error messages above.")
        return False        
        
         
def main():
    """Main function with interactive setup"""          
    print("🚀 Starting LeetCode to Notion Automation")
    
    # Interactive configuration
    config = setup_configuration()
    
    #Initialise the integration
    integration = LeetCodeIntegration(
        config['NOTION_TOKEN'],
        config['NOTION_DATABASE_ID']
    )
    
    try:
        #Setup browser
        print("\n🌐 Setting up web browser...")
        integration.setup_selenium_driver()
        
        #Login to Leetcode
        print("🔐 Logging into LeetCode...")
        if(integration.login_to_leetcode_with_session()):
            print("✅ Successfully logged in!")
            
            # Ask user what they want to do
            print("\n📋 What would you like to do?")
            print("1. Test with a single problem (recommended for first time)")
            print("2. Process a specific problem")
            print("3. Start monitoring for new submissions")
            
            choice = input("Enter your choice (1-3): ").strip()
            
            if choice == "1":
                test_single_problem(integration)
            
            elif choice == "2":
                problem_slug = input("Enter the problem slug (e.g., 'two-sum'): ").strip()
                integration.process_problem(problem_slug)
            
            elif choice == "3":
                interval = input("Enter monitoring interval in seconds (default 300): ").strip()
                interval = int(interval) if interval.isdigit() else 300
                print(f"\n🔄 Starting continuous monitoring (checking every {interval} seconds)")
                print("Press Ctrl+C to stop...")
                integration.monitor_submissions(check_interval=interval)
                
        else:
            print("❌ Login failed. Please check your credentials.")
            
    except KeyboardInterrupt:
        print("\n⏹️ Script interrupted by user")
    except Exception as e:
        print(f"\n💥 An error occurred: {e}")
    finally:
        print("\n🧹 Cleaning up...")
        integration.close()
        print("👋 Done!")
        
# Quick start function for experienced users
def quick_start():
    """Quick start with pre-configured values"""
    NOTION_TOKEN = os.getenv("NOTION_TOKEN")
    NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "274ddaf12fe880a0a8c3d085ee7299a3")
    
    if not NOTION_TOKEN:
        print("❌ Error: NOTION_TOKEN environment variable not set!")
        print("Please set your Notion API token as an environment variable.")
        return
    
    integration = LeetCodeIntegration(NOTION_TOKEN, NOTION_DATABASE_ID)
    
    try:
        integration.setup_selenium_driver()
        if integration.login_to_leetcode_with_session():
            # Start monitoring immediately
            #integration.monitor_submissions(check_interval=300)
            test_single_problem(integration, "two-sum")
    finally:
        integration.close()
        
if __name__ == "__main__":
    quick_start()
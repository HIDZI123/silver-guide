import time
import json
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import pickle

class LeetCodeAuthenticator:
    def __init__(self):
        self.driver = None
        self.session_file = "leetcode_session.json"
        self.cookies_file = "leetcode_cookies.pkl"
        
    def setup_selenium_driver(self):
        """Setup Chrome Driver for authentication"""
        chrome_options = Options()
        # Don't use headless for manual login
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=chrome_options)
        # Hide the fact that this is automated
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return self.driver

    def manual_login_setup(self):
        """Let user login manually and capture session"""
        try:
            print("🚀 Starting LeetCode Authentication Setup")
            print("=" * 50)
            
            # Navigate to LeetCode
            print("🌐 Opening LeetCode login page...")
            self.driver.get('https://leetcode.com/accounts/login/')
            
            print("\n📋 MANUAL LOGIN INSTRUCTIONS:")
            print("1. Complete the login process in the browser window")
            print("2. Solve any CAPTCHAs if they appear")
            print("3. Make sure you're successfully logged in (you should see your profile)")
            print("4. Once logged in, come back here and press Enter")
            
            input("\n⏸️  Press Enter after you've successfully logged in...")
            
            # Verify login was successful
            print("🔍 Verifying login status...")
            current_url = self.driver.current_url
            
            # Check if still on login page
            if "login" in current_url.lower():
                print("❌ Still on login page. Please complete login first.")
                return False
                
            # Try to access a page that requires authentication
            print("🧪 Testing authentication by accessing profile...")
            self.driver.get("https://leetcode.com/profile/")
            time.sleep(3)
            
            current_url = self.driver.current_url
            if "login" in current_url.lower():
                print("❌ Authentication failed. You may need to login again.")
                return False
            
            print("✅ Authentication verified!")
            
            # Save session data
            self.save_session_data()
            
            print("\n🎉 Authentication setup complete!")
            print(f"📁 Session data saved to: {self.session_file}")
            print(f"🍪 Cookies saved to: {self.cookies_file}")
            print("\n💡 You can now use the main script without manual login!")
            
            return True
            
        except Exception as e:
            print(f"❌ Error during authentication setup: {e}")
            return False
    
    def save_session_data(self):
        """Save cookies and session information"""
        try:
            # Get all cookies
            cookies = self.driver.get_cookies()
            
            # Save cookies as pickle file
            with open(self.cookies_file, 'wb') as f:
                pickle.dump(cookies, f)
            
            # Extract important session information
            session_data = {
                'cookies': cookies,
                'user_agent': self.driver.execute_script("return navigator.userAgent;"),
                'current_url': self.driver.current_url,
                'timestamp': time.time(),
                'page_title': self.driver.title
            }
            
            # Try to get user information if possible
            try:
                # Look for username or profile info
                user_elements = self.driver.find_elements(By.CSS_SELECTOR, 
                    '[data-cypress="navbar-user-avatar"], .avatar, [class*="user"], [class*="profile"]')
                
                if user_elements:
                    session_data['user_detected'] = True
                else:
                    session_data['user_detected'] = False
            except:
                session_data['user_detected'] = False
            
            # Save as JSON
            with open(self.session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
                
            print(f"💾 Session data saved successfully!")
            print(f"   - Cookies: {len(cookies)} items")
            print(f"   - User Agent: {session_data['user_agent'][:50]}...")
            print(f"   - User Detected: {session_data['user_detected']}")
            
        except Exception as e:
            print(f"❌ Error saving session data: {e}")
    
    def test_saved_session(self):
        """Test if saved session still works"""
        try:
            print("\n🧪 Testing saved session...")
            
            if not os.path.exists(self.session_file) or not os.path.exists(self.cookies_file):
                print("❌ No saved session found. Please run authentication setup first.")
                return False
            
            # Load session data
            with open(self.session_file, 'r') as f:
                session_data = json.load(f)
            
            with open(self.cookies_file, 'rb') as f:
                cookies = pickle.load(f)
            
            # Check if session is too old (older than 7 days)
            session_age = time.time() - session_data['timestamp']
            if session_age > 7 * 24 * 60 * 60:  # 7 days
                print("⚠️  Session is older than 7 days. You may need to re-authenticate.")
            
            # Test the session
            print("🔄 Loading LeetCode with saved session...")
            self.driver.get("https://leetcode.com")
            
            # Add cookies
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    # Some cookies might not be valid anymore
                    continue
            
            # Navigate to a protected page
            self.driver.get("https://leetcode.com/profile/")
            time.sleep(3)
            
            current_url = self.driver.current_url
            if "login" in current_url.lower():
                print("❌ Session expired. Please re-run authentication setup.")
                return False
            else:
                print("✅ Session is still valid!")
                return True
                
        except Exception as e:
            print(f"❌ Error testing session: {e}")
            return False
    
    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()

def main():
    """Main function for authentication setup"""
    authenticator = LeetCodeAuthenticator()
    
    try:
        print("🔧 LeetCode Session Authentication Setup")
        print("=" * 45)
        print("\nChoose an option:")
        print("1. Setup new authentication (manual login)")
        print("2. Test existing saved session")
        print("3. Re-authenticate (if session expired)")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        authenticator.setup_selenium_driver()
        
        if choice == "1":
            authenticator.manual_login_setup()
        elif choice == "2":
            authenticator.test_saved_session()
        elif choice == "3":
            authenticator.manual_login_setup()
        else:
            print("Invalid choice. Please run the script again.")
            
    except KeyboardInterrupt:
        print("\n⏹️ Setup interrupted by user")
    except Exception as e:
        print(f"\n💥 An error occurred: {e}")
    finally:
        print("\n🧹 Cleaning up...")
        authenticator.close()
        print("👋 Setup complete!")

if __name__ == "__main__":
    main()
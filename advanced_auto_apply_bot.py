import os
import time
import random
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AdvancedAutoApplyBot:
    def __init__(self):
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.linkedin_email = os.getenv('LINKEDIN_EMAIL')
        self.linkedin_password = os.getenv('LINKEDIN_PASSWORD')
        self.internshala_email = os.getenv('INTERNSHALA_EMAIL')
        self.internshala_password = os.getenv('INTERNSHALA_PASSWORD')
        self.google_email = os.getenv('GOOGLE_EMAIL', self.linkedin_email)
        self.google_password = os.getenv('GOOGLE_PASSWORD', self.linkedin_password)
        
        # Personal information for forms
        self.personal_info = {
            'full_name': 'Karthik K V',
            'email': self.linkedin_email,
            'phone': '+919876543210',
            'whatsapp': '9876543210',
            'college': 'Anna University',
            'gender': 'Male',
            'course': 'B.Tech Computer Science',
            'year': '3rd Year',
            'cgpa': '8.5',
            'skills': 'Python, JavaScript, React, Node.js, MongoDB, Machine Learning, Data Science',
            'experience': '2 years of programming experience with multiple projects in web development and AI',
            'cover_letter': '''I am excited to apply for this internship opportunity. With strong technical skills in Python, JavaScript, and web development, along with experience in machine learning and data science, I am confident I can contribute effectively to your team. I am passionate about technology and eager to learn and grow in a professional environment.'''
        }
        
        self.processed_companies = set()
        self.applied_companies = []
        self.success_count = 0
        self.driver = None
    
    def send_telegram(self, message):
        try:
            url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
            data = {'chat_id': self.telegram_chat_id, 'text': message, 'parse_mode': 'HTML'}
            requests.post(url, data=data, timeout=10)
            logger.info("✅ Telegram sent")
        except Exception as e:
            logger.error(f"❌ Telegram error: {e}")
    
    def setup_driver(self):
        try:
            options = Options()
            # Keep browser persistent
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_argument("--disable-webrtc")
            options.add_argument("--disable-background-networking")
            
            # Keep logged in sessions
            options.add_argument("--user-data-dir=C:\\temp\\chrome_auto_apply")
            options.add_argument("--profile-directory=Default")
            
            self.driver = webdriver.Chrome(options=options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            logger.info("✅ Advanced driver ready")
            return True
        except Exception as e:
            logger.error(f"❌ Driver error: {e}")
            return False
    
    def handle_google_login(self):
        """Handle Google authentication for forms"""
        try:
            logger.info("🔑 Handling Google login...")
            
            # Look for Google sign-in elements
            google_selectors = [
                "//button[contains(text(), 'Sign up with Google')]",
                "//button[contains(text(), 'Sign in with Google')]",
                "//a[contains(text(), 'Sign up with Google')]",
                ".google-signin-button",
                "[data-provider='google']",
                "//div[contains(@class, 'google')]//button"
            ]
            
            for selector in google_selectors:
                try:
                    if selector.startswith("//"):
                        google_btn = self.driver.find_element(By.XPATH, selector)
                    else:
                        google_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if google_btn.is_displayed():
                        logger.info("🎯 Clicking Google sign-in...")
                        google_btn.click()
                        time.sleep(3)
                        
                        # Handle Google authentication popup
                        return self.complete_google_auth()
                except:
                    continue
            
            # If no Google button, handle regular email field
            return self.handle_email_input()
            
        except Exception as e:
            logger.error(f"❌ Google login error: {e}")
            return False
    
    def complete_google_auth(self):
        """Complete Google authentication process"""
        try:
            # Wait for Google login page
            time.sleep(5)
            
            # Switch to Google popup window if exists
            if len(self.driver.window_handles) > 1:
                self.driver.switch_to.window(self.driver.window_handles[-1])
            
            # Enter email
            email_selectors = [
                "#identifierId",
                "input[type='email']",
                "input[name='identifier']",
                "[data-testid='email']"
            ]
            
            for selector in email_selectors:
                try:
                    email_field = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    email_field.clear()
                    email_field.send_keys(self.google_email)
                    email_field.send_keys(Keys.ENTER)
                    time.sleep(3)
                    break
                except:
                    continue
            
            # Enter password
            password_selectors = [
                "input[type='password']",
                "input[name='password']",
                "#password",
                "[data-testid='password']"
            ]
            
            for selector in password_selectors:
                try:
                    password_field = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    password_field.clear()
                    password_field.send_keys(self.google_password)
                    password_field.send_keys(Keys.ENTER)
                    time.sleep(5)
                    break
                except:
                    continue
            
            # Switch back to main window
            if len(self.driver.window_handles) > 1:
                self.driver.switch_to.window(self.driver.window_handles[0])
            
            time.sleep(3)
            logger.info("✅ Google authentication completed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Google auth error: {e}")
            return False
    
    def handle_email_input(self):
        """Handle email input for non-Google login"""
        try:
            email_selectors = [
                "input[type='email']",
                "input[name='email']",
                "input[placeholder*='email']",
                "#email"
            ]
            
            for selector in email_selectors:
                try:
                    email_field = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if email_field.is_displayed():
                        email_field.clear()
                        email_field.send_keys(self.personal_info['email'])
                        logger.info("✅ Email entered")
                        return True
                except:
                    continue
            return False
        except Exception as e:
            logger.error(f"❌ Email input error: {e}")
            return False
    
    def fill_application_form(self):
        """Fill application forms automatically"""
        try:
            logger.info("📝 Filling application form...")
            
            # Common form fields and their values
            form_mappings = {
                # Name fields
                'full_name': self.personal_info['full_name'],
                'name': self.personal_info['full_name'],
                'fullname': self.personal_info['full_name'],
                'first_name': 'Karthik',
                'last_name': 'K V',
                
                # Contact fields
                'email': self.personal_info['email'],
                'phone': self.personal_info['phone'],
                'mobile': self.personal_info['phone'],
                'whatsapp': self.personal_info['whatsapp'],
                'contact': self.personal_info['phone'],
                
                # Education fields
                'college': self.personal_info['college'],
                'university': self.personal_info['college'],
                'school': self.personal_info['college'],
                'course': self.personal_info['course'],
                'branch': 'Computer Science',
                'year': self.personal_info['year'],
                'cgpa': self.personal_info['cgpa'],
                'gpa': self.personal_info['cgpa'],
                
                # Professional fields
                'skills': self.personal_info['skills'],
                'experience': self.personal_info['experience'],
                'projects': 'Multiple web development and machine learning projects',
                'resume': 'https://drive.google.com/your-resume-link',
                
                # Text areas
                'cover_letter': self.personal_info['cover_letter'],
                'motivation': self.personal_info['cover_letter'],
                'why': self.personal_info['cover_letter'],
                'about': self.personal_info['cover_letter'],
                'message': self.personal_info['cover_letter']
            }
            
            # Fill text inputs
            for field_name, value in form_mappings.items():
                selectors = [
                    f"input[name='{field_name}']",
                    f"input[id='{field_name}']",
                    f"input[placeholder*='{field_name}']",
                    f"textarea[name='{field_name}']",
                    f"textarea[id='{field_name}']",
                    f"textarea[placeholder*='{field_name}']"
                ]
                
                for selector in selectors:
                    try:
                        field = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if field.is_displayed() and field.is_enabled():
                            field.clear()
                            field.send_keys(value)
                            logger.info(f"✅ Filled {field_name}")
                            time.sleep(0.5)
                    except:
                        continue
            
            # Handle dropdowns
            self.handle_dropdowns()
            
            # Handle checkboxes
            self.handle_checkboxes()
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Form filling error: {e}")
            return False
    
    def handle_dropdowns(self):
        """Handle dropdown selections"""
        try:
            dropdown_mappings = {
                'gender': 'Male',
                'internship_domain': 'Software Development',
                'domain': 'Software Development',
                'field': 'Computer Science',
                'category': 'Technology',
                'type': 'Full Time',
                'duration': '6 months',
                'year': '3rd Year',
                'course': 'B.Tech'
            }
            
            for field_name, value in dropdown_mappings.items():
                selectors = [
                    f"select[name='{field_name}']",
                    f"select[id='{field_name}']"
                ]
                
                for selector in selectors:
                    try:
                        dropdown = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if dropdown.is_displayed():
                            select = Select(dropdown)
                            
                            # Try different selection methods
                            try:
                                select.select_by_visible_text(value)
                            except:
                                try:
                                    select.select_by_value(value.lower())
                                except:
                                    try:
                                        select.select_by_index(1)  # Select first option
                                    except:
                                        pass
                            
                            logger.info(f"✅ Selected {field_name}: {value}")
                    except:
                        continue
        except Exception as e:
            logger.error(f"❌ Dropdown error: {e}")
    
    def handle_checkboxes(self):
        """Handle checkbox selections"""
        try:
            # Common checkboxes to check
            checkbox_selectors = [
                "input[type='checkbox'][name*='agree']",
                "input[type='checkbox'][name*='terms']",
                "input[type='checkbox'][name*='condition']",
                "input[type='checkbox'][name*='policy']",
                "input[type='checkbox'][name*='consent']"
            ]
            
            for selector in checkbox_selectors:
                try:
                    checkboxes = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for checkbox in checkboxes:
                        if checkbox.is_displayed() and not checkbox.is_selected():
                            checkbox.click()
                            logger.info("✅ Checked agreement checkbox")
                except:
                    continue
        except Exception as e:
            logger.error(f"❌ Checkbox error: {e}")
    
    def submit_application(self):
        """Submit the application form"""
        try:
            submit_selectors = [
                "button[type='submit']",
                "input[type='submit']",
                "//button[contains(text(), 'Apply')]",
                "//button[contains(text(), 'Submit')]",
                "//button[contains(text(), 'Send')]",
                "//input[@value='Apply']",
                "//input[@value='Submit']",
                ".submit-btn",
                ".apply-btn",
                "#submit",
                "#apply"
            ]
            
            for selector in submit_selectors:
                try:
                    if selector.startswith("//"):
                        submit_btn = self.driver.find_element(By.XPATH, selector)
                    else:
                        submit_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if submit_btn.is_displayed() and submit_btn.is_enabled():
                        submit_btn.click()
                        logger.info("✅ Application submitted!")
                        time.sleep(3)
                        return True
                except:
                    continue
            
            return False
        except Exception as e:
            logger.error(f"❌ Submit error: {e}")
            return False
    
    def linkedin_continuous_apply(self):
        """Continuous LinkedIn application with form handling"""
        try:
            logger.info("🚀 Starting LinkedIn continuous apply...")
            
            # Login to LinkedIn
            self.driver.get("https://www.linkedin.com/login")
            time.sleep(3)
            
            email_field = self.driver.find_element(By.ID, "username")
            email_field.send_keys(self.linkedin_email)
            
            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(self.linkedin_password)
            
            login_btn = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_btn.click()
            time.sleep(8)
            
            # Search for jobs continuously
            search_keywords = [
                "software intern", "developer intern", "python intern", 
                "web developer intern", "full stack intern", "backend intern",
                "frontend intern", "react intern", "javascript intern"
            ]
            
            for round_num in range(1, 6):  # 5 rounds of applications
                logger.info(f"🔄 LinkedIn Round {round_num}/5")
                
                for keyword in search_keywords:
                    try:
                        search_url = f"https://www.linkedin.com/jobs/search/?keywords={keyword}&location=India&f_E=1&f_AL=true"
                        self.driver.get(search_url)
                        time.sleep(8)
                        
                        # Apply to jobs
                        self.apply_to_linkedin_jobs()
                        
                        time.sleep(5)  # Delay between searches
                        
                    except Exception as e:
                        logger.error(f"❌ LinkedIn search error: {e}")
                        continue
                
                time.sleep(30)  # Delay between rounds
            
        except Exception as e:
            logger.error(f"❌ LinkedIn continuous apply error: {e}")
    
    def apply_to_linkedin_jobs(self):
        """Apply to LinkedIn jobs with form handling"""
        try:
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, ".job-search-card, .jobs-search-results__list-item")
            
            for i, job_card in enumerate(job_cards[:5]):  # Apply to first 5 jobs
                try:
                    job_card.click()
                    time.sleep(3)
                    
                    # Get company name
                    company_name = f"LinkedIn_Company_{i}"
                    try:
                        company_elem = self.driver.find_element(By.CSS_SELECTOR, ".job-details-jobs-unified-top-card__company-name")
                        company_name = company_elem.text.strip()
                    except:
                        pass
                    
                    if company_name in self.processed_companies:
                        continue
                    
                    # Look for Easy Apply
                    easy_apply_selectors = [
                        "//button[contains(text(), 'Easy Apply')]",
                        ".jobs-apply-button"
                    ]
                    
                    for selector in easy_apply_selectors:
                        try:
                            if selector.startswith("//"):
                                easy_apply_btn = self.driver.find_element(By.XPATH, selector)
                            else:
                                easy_apply_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                            
                            if easy_apply_btn.is_displayed():
                                easy_apply_btn.click()
                                time.sleep(3)
                                
                                # Handle application forms
                                self.handle_google_login()
                                self.fill_application_form()
                                
                                if self.submit_application():
                                    self.success_count += 1
                                    self.applied_companies.append(company_name)
                                    self.processed_companies.add(company_name)
                                    
                                    self.send_telegram(f"""
✅ <b>LINKEDIN APPLICATION SUCCESS!</b>

🏢 <b>Company:</b> {company_name}
💼 <b>Position:</b> Software Intern
🌐 <b>Platform:</b> LinkedIn Easy Apply
📊 <b>Total Applied:</b> {self.success_count}
🎯 <b>Status:</b> FORM FILLED & SUBMITTED!

<b>CONTINUOUS AUTO APPLY WORKING!</b> 🚀
                                    """)
                                break
                        except:
                            continue
                    
                    time.sleep(5)
                    
                except Exception as e:
                    logger.error(f"❌ Job application error: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"❌ Apply jobs error: {e}")
    
    def internshala_continuous_apply(self):
        """Continuous Internshala application with form handling"""
        try:
            logger.info("🚀 Starting Internshala continuous apply...")
            
            # Go to Internshala
            self.driver.get("https://internshala.com/internships/")
            time.sleep(5)
            
            search_categories = [
                "software-development-internship",
                "web-development-internship", 
                "python-internship",
                "full-stack-development-internship",
                "frontend-development-internship"
            ]
            
            for round_num in range(1, 4):  # 3 rounds
                logger.info(f"🔄 Internshala Round {round_num}/3")
                
                for category in search_categories:
                    try:
                        url = f"https://internshala.com/internships/{category}/"
                        self.driver.get(url)
                        time.sleep(8)
                        
                        self.apply_to_internshala_jobs()
                        time.sleep(8)
                        
                    except Exception as e:
                        logger.error(f"❌ Internshala search error: {e}")
                        continue
                
                time.sleep(60)  # Delay between rounds
            
        except Exception as e:
            logger.error(f"❌ Internshala continuous apply error: {e}")
    
    def apply_to_internshala_jobs(self):
        """Apply to Internshala jobs with form handling"""
        try:
            internship_cards = self.driver.find_elements(By.CSS_SELECTOR, ".individual_internship, .internship_meta")
            
            for i, card in enumerate(internship_cards[:3]):  # Apply to first 3
                try:
                    # Get company name
                    company_name = f"Internshala_Company_{i}"
                    try:
                        company_elem = card.find_element(By.CSS_SELECTOR, ".company_name, h4")
                        company_name = company_elem.text.strip()
                    except:
                        pass
                    
                    if company_name in self.processed_companies:
                        continue
                    
                    # Get apply link
                    apply_link = None
                    try:
                        apply_elem = card.find_element(By.CSS_SELECTOR, ".view_detail_button, .btn-primary")
                        apply_link = apply_elem.get_attribute("href")
                    except:
                        continue
                    
                    if apply_link:
                        self.driver.get(apply_link)
                        time.sleep(5)
                        
                        # Look for apply button
                        apply_selectors = [
                            "//button[contains(text(), 'Apply now')]",
                            ".btn-primary",
                            "#apply_now"
                        ]
                        
                        for selector in apply_selectors:
                            try:
                                if selector.startswith("//"):
                                    apply_btn = self.driver.find_element(By.XPATH, selector)
                                else:
                                    apply_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                                
                                if apply_btn.is_displayed():
                                    apply_btn.click()
                                    time.sleep(5)
                                    
                                    # Handle authentication and forms
                                    self.handle_google_login()
                                    self.fill_application_form()
                                    
                                    if self.submit_application():
                                        self.success_count += 1
                                        self.applied_companies.append(company_name)
                                        self.processed_companies.add(company_name)
                                        
                                        self.send_telegram(f"""
✅ <b>INTERNSHALA APPLICATION SUCCESS!</b>

🏢 <b>Company:</b> {company_name}
💼 <b>Position:</b> Software Development Intern
🌐 <b>Platform:</b> Internshala
📊 <b>Total Applied:</b> {self.success_count}
🎯 <b>Status:</b> FORM FILLED & SUBMITTED!

<b>CONTINUOUS AUTO APPLY WORKING!</b> 🚀
                                        """)
                                    break
                            except:
                                continue
                    
                    time.sleep(8)
                    
                except Exception as e:
                    logger.error(f"❌ Internship application error: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"❌ Apply internships error: {e}")
    
    def run_continuous_bot(self):
        """Run continuous application bot"""
        try:
            logger.info("🚀 ADVANCED CONTINUOUS AUTO APPLY BOT STARTING...")
            
            self.send_telegram("""
🚀 <b>ADVANCED AUTO APPLY BOT STARTED!</b>

✅ <b>ENHANCED FEATURES:</b>
🔐 Google Authentication Handling
📝 Automatic Form Filling
🔄 Continuous Application (No Stop)
🎯 Both LinkedIn & Internshala
📧 Multiple Rounds of Applications
🛡️ Anti-Detection Technology

<b>STARTING CONTINUOUS AUTO APPLY...</b>
            """)
            
            if not self.setup_driver():
                self.send_telegram("❌ Driver setup failed")
                return
            
            # Run LinkedIn applications
            self.linkedin_continuous_apply()
            
            # Switch to Internshala
            self.send_telegram("🔄 <b>Switching to Internshala...</b>")
            self.internshala_continuous_apply()
            
            # Final summary
            self.send_telegram(f"""
🎯 <b>CONTINUOUS AUTO APPLY SUMMARY</b>

📊 <b>TOTAL APPLICATIONS SENT:</b> {self.success_count}
🏢 <b>COMPANIES APPLIED:</b> {len(self.applied_companies)}

<b>ALL APPLIED COMPANIES:</b>
{', '.join(self.applied_companies) if self.applied_companies else 'None'}

<b>CONTINUOUS AUTO APPLY COMPLETED!</b> 🎊
<b>FORMS FILLED AUTOMATICALLY!</b> 📝
<b>NO STOPPING POLICY IMPLEMENTED!</b> 🚀
            """)
            
        except Exception as e:
            logger.error(f"❌ Continuous bot error: {e}")
            self.send_telegram(f"❌ <b>Bot Error:</b> {str(e)}")
        
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass
            logger.info("🏁 Continuous bot finished")

if __name__ == "__main__":
    bot = AdvancedAutoApplyBot()
    bot.run_continuous_bot()

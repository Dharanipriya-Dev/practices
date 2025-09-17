#!/usr/bin/env python3
"""
Automatic Internship Detector and Applicator
Crawls LinkedIn, Internshala, and other platforms to find and apply to relevant internships
"""

import os
import time
import requests
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.options import Options
from dotenv import load_dotenv
import json
import re

load_dotenv()

# Telegram credentials
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Your credentials and preferences
USER_CREDENTIALS = {
    "email": os.getenv("USER_EMAIL", "pavithran@example.com"),
    "password": os.getenv("USER_PASSWORD", "your_password"),
    "linkedin_email": os.getenv("LINKEDIN_EMAIL", "pavithran@example.com"),
    "linkedin_password": os.getenv("LINKEDIN_PASSWORD", "your_linkedin_password"),
}

# Job preferences
JOB_PREFERENCES = {
    "keywords": ["mern stack", "full stack", "web developer", "ai engineer", "machine learning", "data science", "python developer", "react developer", "node.js"],
    "locations": ["Remote", "Bangalore", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"],
    "experience_levels": ["Internship", "Entry level", "Fresher"],
    "job_types": ["Internship", "Part-time", "Full-time"],
    "excluded_companies": ["spam company", "fake company"]  # Companies to avoid
}

# Resume mapping
RESUMES = {
    "mern": os.path.join(os.getcwd(), "resume", "Pavithran-Resume-mern stack.pdf"),
    "ai": os.path.join(os.getcwd(), "resume", "pavithran -Ai engineer.pdf"),
    "data": os.path.join(os.getcwd(), "resume", "pavithran- data-sci.pdf")
}

RESUME_KEYWORDS = {
    "mern": ["mern", "full stack", "web development", "react", "node", "javascript", "frontend", "backend", "web developer"],
    "ai": ["ai", "artificial intelligence", "machine learning", "ml", "deep learning", "neural", "nlp", "computer vision", "ai engineer"],
    "data": ["data science", "data scientist", "data analyst", "analytics", "python", "sql", "statistics", "data mining", "big data"]
}

class InternshipBot:
    def __init__(self):
        self.driver = None
        self.wait = None
        self.applied_jobs = self.load_applied_jobs()
        self.setup_driver()
        
    def setup_driver(self):
        """Setup Chrome driver with options"""
        chrome_options = Options()
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.wait = WebDriverWait(self.driver, 15)
        
    def load_applied_jobs(self):
        """Load previously applied jobs to avoid duplicates"""
        try:
            with open('applied_jobs.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {"linkedin": [], "internshala": [], "naukri": [], "indeed": []}
    
    def save_applied_jobs(self):
        """Save applied jobs list"""
        with open('applied_jobs.json', 'w') as f:
            json.dump(self.applied_jobs, f, indent=2)
    
    def send_telegram_notification(self, message):
        """Send notification via Telegram"""
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
            payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
            requests.post(url, json=payload, timeout=10)
        except Exception as e:
            print(f"Failed to send Telegram notification: {e}")
    
    def select_resume_for_job(self, job_title, job_description=""):
        """Select appropriate resume based on job content"""
        text = (job_title + " " + job_description).lower()
        
        scores = {}
        for resume_type, keywords in RESUME_KEYWORDS.items():
            scores[resume_type] = sum(1 for keyword in keywords if keyword in text)
        
        best_match = max(scores, key=scores.get) if scores else "mern"
        return RESUMES[best_match], best_match
    
    def linkedin_login(self):
        """Login to LinkedIn"""
        try:
            print("🔐 Logging into LinkedIn...")
            self.driver.get("https://www.linkedin.com/login")
            time.sleep(3)
            
            # Enter email
            email_field = self.wait.until(EC.presence_of_element_located((By.ID, "username")))
            email_field.send_keys(USER_CREDENTIALS["linkedin_email"])
            
            # Enter password
            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(USER_CREDENTIALS["linkedin_password"])
            
            # Click login
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            time.sleep(5)
            print("✅ LinkedIn login successful!")
            return True
            
        except Exception as e:
            print(f"❌ LinkedIn login failed: {e}")
            return False
    
    def search_linkedin_jobs(self):
        """Search for jobs on LinkedIn"""
        jobs_found = []
        
        try:
            for keyword in JOB_PREFERENCES["keywords"]:
                print(f"🔍 Searching LinkedIn for: {keyword}")
                
                # Navigate to jobs page
                jobs_url = f"https://www.linkedin.com/jobs/search/?keywords={keyword}&f_E=1&f_JT=I&geoId=102713980"  # India + Internship
                self.driver.get(jobs_url)
                time.sleep(3)
                
                # Get job listings
                job_cards = self.driver.find_elements(By.CSS_SELECTOR, ".job-search-card")
                
                for card in job_cards[:5]:  # Limit to first 5 jobs per keyword
                    try:
                        title_element = card.find_element(By.CSS_SELECTOR, ".base-search-card__title")
                        company_element = card.find_element(By.CSS_SELECTOR, ".base-search-card__subtitle")
                        location_element = card.find_element(By.CSS_SELECTOR, ".job-search-card__location")
                        link_element = card.find_element(By.CSS_SELECTOR, "a")
                        
                        job_data = {
                            "title": title_element.text.strip(),
                            "company": company_element.text.strip(),
                            "location": location_element.text.strip(),
                            "url": link_element.get_attribute("href"),
                            "platform": "linkedin",
                            "keyword": keyword
                        }
                        
                        # Check if already applied
                        if job_data["url"] not in self.applied_jobs["linkedin"]:
                            jobs_found.append(job_data)
                        
                    except Exception as e:
                        continue
                
                time.sleep(2)  # Rate limiting
        
        except Exception as e:
            print(f"❌ Error searching LinkedIn: {e}")
        
        return jobs_found
    
    def internshala_login(self):
        """Login to Internshala"""
        try:
            print("🔐 Logging into Internshala...")
            self.driver.get("https://internshala.com/login/user")
            time.sleep(3)
            
            # Enter email
            email_field = self.wait.until(EC.presence_of_element_located((By.ID, "email")))
            email_field.send_keys(USER_CREDENTIALS["email"])
            
            # Enter password
            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(USER_CREDENTIALS["password"])
            
            # Click login
            login_button = self.driver.find_element(By.ID, "login_submit")
            login_button.click()
            
            time.sleep(5)
            print("✅ Internshala login successful!")
            return True
            
        except Exception as e:
            print(f"❌ Internshala login failed: {e}")
            return False
    
    def search_internshala_jobs(self):
        """Search for internships on Internshala"""
        jobs_found = []
        
        try:
            for keyword in JOB_PREFERENCES["keywords"]:
                print(f"🔍 Searching Internshala for: {keyword}")
                
                # Search URL
                search_url = f"https://internshala.com/internships/{keyword.replace(' ', '-')}-internship/"
                self.driver.get(search_url)
                time.sleep(3)
                
                # Get internship cards
                internship_cards = self.driver.find_elements(By.CSS_SELECTOR, ".internship_meta")
                
                for card in internship_cards[:5]:  # Limit to first 5
                    try:
                        title_element = card.find_element(By.CSS_SELECTOR, ".job-internship-name")
                        company_element = card.find_element(By.CSS_SELECTOR, ".company-name")
                        
                        # Get link
                        link_element = card.find_element(By.CSS_SELECTOR, ".view_detail_button")
                        link = link_element.get_attribute("href")
                        
                        job_data = {
                            "title": title_element.text.strip(),
                            "company": company_element.text.strip(),
                            "location": "Remote/India",
                            "url": link,
                            "platform": "internshala",
                            "keyword": keyword
                        }
                        
                        # Check if already applied
                        if job_data["url"] not in self.applied_jobs["internshala"]:
                            jobs_found.append(job_data)
                        
                    except Exception as e:
                        continue
                
                time.sleep(2)  # Rate limiting
        
        except Exception as e:
            print(f"❌ Error searching Internshala: {e}")
        
        return jobs_found
    
    def apply_to_job(self, job_data):
        """Apply to a specific job"""
        try:
            print(f"📄 Applying to: {job_data['title']} at {job_data['company']}")
            
            # Open job page
            self.driver.get(job_data["url"])
            time.sleep(3)
            
            # Select appropriate resume
            selected_resume, resume_type = self.select_resume_for_job(job_data["title"])
            print(f"🎯 Using {resume_type.upper()} resume")
            
            # Platform-specific application logic
            if job_data["platform"] == "linkedin":
                success = self.apply_linkedin_job(selected_resume)
            elif job_data["platform"] == "internshala":
                success = self.apply_internshala_job(selected_resume)
            else:
                success = False
            
            if success:
                # Mark as applied
                self.applied_jobs[job_data["platform"]].append(job_data["url"])
                self.save_applied_jobs()
                
                # Send notification
                message = f"""✅ Application Submitted!
                
Title: {job_data['title']}
Company: {job_data['company']}
Platform: {job_data['platform'].title()}
Resume: {resume_type.upper()}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
                
                self.send_telegram_notification(message)
                print("✅ Application successful!")
                return True
            else:
                print("❌ Application failed!")
                return False
                
        except Exception as e:
            print(f"❌ Error applying to job: {e}")
            return False
    
    def apply_linkedin_job(self, resume_path):
        """Apply to LinkedIn job"""
        try:
            # Look for Easy Apply button
            apply_buttons = self.driver.find_elements(By.XPATH, "//button[contains(@class, 'jobs-apply-button')]")
            
            if apply_buttons:
                apply_buttons[0].click()
                time.sleep(2)
                
                # Handle multi-step application
                steps = 0
                while steps < 5:  # Max 5 steps
                    try:
                        # Look for file upload
                        file_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                        if file_inputs:
                            file_inputs[0].send_keys(resume_path)
                            time.sleep(2)
                        
                        # Look for next/submit button
                        next_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Next') or contains(text(), 'Submit') or contains(text(), 'Send')]")
                        
                        if next_buttons:
                            next_buttons[0].click()
                            time.sleep(3)
                            steps += 1
                        else:
                            break
                            
                    except Exception:
                        break
                
                return True
            else:
                print("⚠️ No Easy Apply button found")
                return False
                
        except Exception as e:
            print(f"❌ LinkedIn application error: {e}")
            return False
    
    def apply_internshala_job(self, resume_path):
        """Apply to Internshala job"""
        try:
            # Look for Apply Now button
            apply_buttons = self.driver.find_elements(By.CSS_SELECTOR, ".btn.btn-large")
            
            for button in apply_buttons:
                if "apply" in button.text.lower():
                    button.click()
                    time.sleep(3)
                    
                    # Fill application form
                    # Look for resume upload
                    file_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                    if file_inputs:
                        file_inputs[0].send_keys(resume_path)
                        time.sleep(2)
                    
                    # Fill cover letter if required
                    text_areas = self.driver.find_elements(By.CSS_SELECTOR, "textarea")
                    if text_areas:
                        cover_letter = f"Dear Hiring Manager,\n\nI am excited to apply for this internship position. I have relevant experience and skills that make me a great fit for this role.\n\nBest regards,\nPavithran"
                        text_areas[0].send_keys(cover_letter)
                    
                    # Submit application
                    submit_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Submit') or contains(text(), 'Apply')]")
                    if submit_buttons:
                        submit_buttons[0].click()
                        time.sleep(3)
                        return True
            
            return False
            
        except Exception as e:
            print(f"❌ Internshala application error: {e}")
            return False
    
    def run_auto_apply(self):
        """Main function to run automatic application process"""
        print("🚀 Starting Automatic Internship Application Bot...")
        
        applications_today = 0
        max_applications = 10  # Limit per day to avoid spam
        
        try:
            # Login to platforms
            platforms_ready = []
            
            # LinkedIn
            if self.linkedin_login():
                platforms_ready.append("linkedin")
            
            # Internshala
            if self.internshala_login():
                platforms_ready.append("internshala")
            
            if not platforms_ready:
                print("❌ Failed to login to any platform")
                return
            
            print(f"✅ Logged into: {', '.join(platforms_ready)}")
            
            # Search and apply
            all_jobs = []
            
            # Search LinkedIn
            if "linkedin" in platforms_ready:
                linkedin_jobs = self.search_linkedin_jobs()
                all_jobs.extend(linkedin_jobs)
                print(f"📊 Found {len(linkedin_jobs)} LinkedIn opportunities")
            
            # Search Internshala
            if "internshala" in platforms_ready:
                internshala_jobs = self.search_internshala_jobs()
                all_jobs.extend(internshala_jobs)
                print(f"📊 Found {len(internshala_jobs)} Internshala opportunities")
            
            print(f"📊 Total opportunities found: {len(all_jobs)}")
            
            # Apply to jobs
            for job in all_jobs:
                if applications_today >= max_applications:
                    print(f"📈 Reached daily application limit ({max_applications})")
                    break
                
                # Check if company is in excluded list
                if any(excluded.lower() in job["company"].lower() for excluded in JOB_PREFERENCES["excluded_companies"]):
                    print(f"⏭️ Skipping excluded company: {job['company']}")
                    continue
                
                if self.apply_to_job(job):
                    applications_today += 1
                    time.sleep(30)  # Wait between applications
                
                time.sleep(10)  # Rate limiting
            
            # Send summary
            summary = f"""📊 Daily Application Summary
            
✅ Applications sent: {applications_today}
🎯 Platforms used: {', '.join(platforms_ready)}
⏰ Date: {datetime.now().strftime('%Y-%m-%d')}
📈 Total jobs found: {len(all_jobs)}"""
            
            self.send_telegram_notification(summary)
            
        except Exception as e:
            print(f"❌ Error in auto-apply process: {e}")
            self.send_telegram_notification(f"❌ Auto-apply error: {str(e)}")
        
        finally:
            if self.driver:
                self.driver.quit()

if __name__ == "__main__":
    bot = InternshipBot()
    bot.run_auto_apply()

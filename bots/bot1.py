import os
import time
import subprocess
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from webdriver_manager.chrome import ChromeDriverManager

# Load environment variables from .env file
load_dotenv()

# Get configuration from environment variables
PLAYLIST_URL = os.getenv("PLAYLIST_URL")
DOWNLOAD_DIR = os.getenv("DOWNLOAD_DIR", "downloads")

print(f"[CONFIG] Playlist URL: {PLAYLIST_URL}")
print(f"[CONFIG] Download Directory: {DOWNLOAD_DIR}")

# Create download directory if it doesn't exist
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
print(f"[SETUP] Created/verified download directory: {DOWNLOAD_DIR}")

# Configure Chrome options for headless operation
options = webdriver.ChromeOptions()
options.add_argument("--headless")  # Run without GUI
options.add_argument("--window-size=1920,1080")  # Set window size
options.add_argument("--disable-gpu")  # Disable GPU acceleration
options.add_argument("--no-sandbox")  # Bypass OS security model
options.add_argument("--disable-dev-shm-usage")  # Overcome limited resource problems
options.add_argument("--disable-blink-features=AutomationControlled")  # Hide automation
options.add_experimental_option("excludeSwitches", ["enable-automation"])  # Hide automation
options.add_experimental_option('useAutomationExtension', False)  # Disable automation extension

print("[SETUP] Chrome options configured for headless operation")

# Initialize Chrome driver with WebDriverManager
driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)
print("[SETUP] Chrome WebDriver initialized successfully")

def authenticate_drive():
    """Authenticate with Google Drive API using stored credentials"""
    print("[AUTH] Starting Google Drive authentication...")
    
    SCOPES = ['https://www.googleapis.com/auth/drive.file']
    creds = None

    # Load existing credentials if available
    if os.path.exists('token.json'):
        print("[AUTH] Found existing token.json file")
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    else:
        print("[AUTH] No token.json file found")

    # Refresh credentials if they're expired
    if creds and creds.expired and creds.refresh_token:
        print("[AUTH] Refreshing expired credentials...")
        creds.refresh(Request())

    # Exit if no valid credentials
    if not creds or not creds.valid:
        print("[ERROR] No valid token.json found! Please run authorization manually first.")
        sys.exit(1)

    # Build and return the Google Drive service
    service = build('drive', 'v3', credentials=creds)
    print("[AUTH] Google Drive authentication successful!")
    return service

def upload_to_drive(service, file_path):
    """Upload a file to Google Drive and return success status"""
    try:
        print(f"[UPLOAD] Starting upload for: {os.path.basename(file_path)}")
        print(f"[UPLOAD] File size: {os.path.getsize(file_path) / (1024*1024):.2f} MB")
        
        # Prepare file metadata and media upload
        file_metadata = {'name': os.path.basename(file_path)}
        media = MediaFileUpload(file_path, resumable=True)
        
        # Execute the upload
        file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
        
        print(f"[UPLOAD] Successfully uploaded to Drive with ID: {file['id']}")
        return True
        
    except Exception as e:
        print(f"[ERROR] Failed to upload {file_path} to Drive: {str(e)}")
        return False

def download_video(url, download_dir):
    """Download video using yt-dlp with enhanced format selection"""
    try:
        print(f"[DOWNLOAD] Starting download for: {url}")
        
        # Enhanced yt-dlp command with better format selection
        result = subprocess.run([
            "yt-dlp",
            # Format priority: best mp4 -> merged video+audio -> fallback to best available
            "--format", "best[ext=mp4]/bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best",
            "--merge-output-format", "mp4",  # Force output format to mp4
            "--output", f"{download_dir}/%(title)s.%(ext)s",  # Output filename template
            url
        ], capture_output=True, text=True, timeout=300)  # 5 minute timeout
        
        if result.returncode == 0:
            print("[DOWNLOAD] Download completed successfully")
            if result.stdout:
                # Print last few lines of yt-dlp output for debugging
                stdout_lines = result.stdout.strip().split('\n')
                for line in stdout_lines[-3:]:
                    if line.strip():
                        print(f"[DOWNLOAD] {line}")
            return True
        else:
            print(f"[ERROR] Download failed with return code: {result.returncode}")
            if result.stderr:
                print(f"[ERROR] Error output: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("[ERROR] Download timed out after 5 minutes")
        return False
    except Exception as e:
        print(f"[ERROR] Unexpected error during download: {str(e)}")
        return False

def main():
    """Main function to process YouTube playlist videos"""
    try:
        print("[MAIN] Starting YouTube playlist processing bot...")
        
        # Step 1: Navigate to YouTube homepage
        print("[STEP 1] Navigating to YouTube...")
        driver.get("https://www.youtube.com")
        time.sleep(5)
        print("[STEP 1] Successfully loaded YouTube homepage")

        # Step 2: Navigate to the specified playlist
        print(f"[STEP 2] Navigating to playlist: {PLAYLIST_URL}")
        driver.get(PLAYLIST_URL)
        
        # Wait for playlist content to load
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.ID, "contents")))
        print("[STEP 2] Playlist loaded successfully")

        # Step 3: Extract all video links from the playlist
        print("[STEP 3] Extracting video links from playlist...")
        video_links = driver.find_elements(By.XPATH, '//a[@id="video-title"]')
        video_urls = []

        print(f"[STEP 3] Found {len(video_links)} video link elements, filtering...")
        
        for i, v in enumerate(video_links, 1):
            href = v.get_attribute("href")
            if href and href.startswith("https://www.youtube.com/watch"):
                video_urls.append(href)
                print(f"[STEP 3] Valid URL {i}: {href}")
            else:
                print(f"[STEP 3] Skipped invalid URL {i}: {href}")

        print(f"[STEP 3] Total valid video URLs found: {len(video_urls)}")

        # Exit if no videos found
        if not video_urls:
            print("[ERROR] No valid video URLs found in playlist")
            return False

        # Save URLs to file for debugging purposes
        debug_file = "video_urls.txt"
        with open(debug_file, "w", encoding="utf-8") as f:
            for url in video_urls:
                f.write(url + "\n")
        print(f"[DEBUG] Video URLs saved to {debug_file}")

        # Step 4: Authenticate with Google Drive
        print("[STEP 4] Authenticating with Google Drive...")
        drive_service = authenticate_drive()

        # Step 5: Process each video (download, upload, cleanup)
        print("[STEP 5] Starting video processing loop...")
        processed_count = 0
        failed_count = 0

        for i, url in enumerate(video_urls, 1):
            print(f"\n[PROCESS] === Processing video {i}/{len(video_urls)} ===")
            
            if not url:
                print(f"[PROCESS] Skipping empty URL for video {i}")
                continue

            print(f"[PROCESS] Video URL: {url}")

            # Download the video using yt-dlp
            print(f"[PROCESS] Step A: Downloading video...")
            if not download_video(url, DOWNLOAD_DIR):
                print(f"[PROCESS] Download failed for video {i}, skipping...")
                failed_count += 1
                continue

            # Small delay to ensure file system consistency
            time.sleep(2)

            # Find the most recently downloaded file
            print(f"[PROCESS] Step B: Locating downloaded file...")
            try:
                # Get all files in download directory, filter for actual files only
                all_files = os.listdir(DOWNLOAD_DIR)
                downloaded_files = [f for f in all_files if os.path.isfile(os.path.join(DOWNLOAD_DIR, f))]
                
                if not downloaded_files:
                    print(f"[ERROR] No files found in {DOWNLOAD_DIR} after download")
                    failed_count += 1
                    continue

                # Sort by modification time (newest first)
                downloaded_files.sort(
                    key=lambda x: os.path.getmtime(os.path.join(DOWNLOAD_DIR, x)),
                    reverse=True
                )

                latest_file = os.path.join(DOWNLOAD_DIR, downloaded_files[0])
                file_size_mb = os.path.getsize(latest_file) / (1024*1024)
                
                print(f"[PROCESS] Found latest file: {downloaded_files[0]}")
                print(f"[PROCESS] File size: {file_size_mb:.2f} MB")

                # Upload to Google Drive
                print(f"[PROCESS] Step C: Uploading to Google Drive...")
                if upload_to_drive(drive_service, latest_file):
                    print(f"[PROCESS] Upload successful for video {i}")
                    processed_count += 1
                    
                    # Delete local file to save disk space
                    print(f"[PROCESS] Step D: Cleaning up local file...")
                    os.remove(latest_file)
                    print(f"[PROCESS] Deleted local file: {downloaded_files[0]}")
                else:
                    print(f"[PROCESS] Upload failed for video {i}, keeping local file")
                    failed_count += 1

            except Exception as e:
                print(f"[ERROR] Error processing downloaded files for video {i}: {str(e)}")
                failed_count += 1
                continue

            print(f"[PROCESS] === Completed video {i}/{len(video_urls)} ===")

        # Final summary
        print(f"\n[SUMMARY] Processing complete!")
        print(f"[SUMMARY] Total videos processed: {processed_count}")
        print(f"[SUMMARY] Total videos failed: {failed_count}")
        print(f"[SUMMARY] Success rate: {processed_count}/{len(video_urls)} ({processed_count/len(video_urls)*100:.1f}%)")
        
        if processed_count > 0:
            print("[SUCCESS] YouTube bot completed successfully!")
            return True
        else:
            print("[FAILURE] No videos were processed successfully")
            return False

    except Exception as e:
        print(f"[ERROR] Critical error occurred: {str(e)}")
        import traceback
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        return False

    finally:
        # Always close the browser
        print("[CLEANUP] Closing browser...")
        driver.quit()
        print("[CLEANUP] Browser closed successfully")

if __name__ == "__main__":
    print("=" * 50)
    print("YOUTUBE PLAYLIST TO GOOGLE DRIVE BOT")
    print("=" * 50)
    
    success = main()
    
    print("=" * 50)
    if success:
        print("FINAL STATUS: SUCCESS")
        sys.exit(0)
    else:
        print("FINAL STATUS: FAILED")
        sys.exit(1)
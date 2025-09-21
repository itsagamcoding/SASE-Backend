import os
import base64
import time
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from dotenv import load_dotenv

# Load the .env file from the parent directory
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

# CONFIGURATION
WATCH_EMAIL = os.getenv("WATCH_EMAIL")
CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES"))
REPLY_DELAY_SECONDS = int(os.getenv("REPLY_DELAY_SECONDS"))


# Hugging Face model path
MODEL_PATH = "./flan_t5_small"

# Gmail API SCOPES
SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.send'
]

# Load model and tokenizer once
print("Loading model...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_PATH)
print("Model loaded!")

# Gmail service helper
def get_gmail_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    else:
        flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
        creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    service = build('gmail', 'v1', credentials=creds)
    return service

# Generate reply text
def generate_reply(email_text):
    prompt = f"Write a reply from my side to this text:\n{email_text}"
    inputs = tokenizer(prompt, return_tensors="pt")

    outputs = model.generate(
        **inputs,
        max_length=150,
        min_length=30,
        num_return_sequences=1,
        num_beams=5,
        no_repeat_ngram_size=2,
        early_stopping=True,
        do_sample=True,
        top_p=0.95,
        temperature=0.7,
    )
    return tokenizer.decode(outputs[0], skip_special_tokens=True)

# Generate subject line
def generate_subject(email_text):
    prompt = f"Write a one liner subject from my side to this text:\n{email_text}"
    inputs = tokenizer(prompt, return_tensors="pt")

    outputs = model.generate(
        **inputs,
        max_length=20,
        min_length=5,
        num_return_sequences=1,
        num_beams=5,
        no_repeat_ngram_size=2,
        early_stopping=True,
        do_sample=True,
        top_p=0.95,
        temperature=0.7,
    )
    return tokenizer.decode(outputs[0], skip_special_tokens=True)

# Check inbox for new email from WATCH_EMAIL
def check_for_new_email(service):
    print(f"[{datetime.now()}] Checking inbox...")
    results = service.users().messages().list(userId='me', q=f'from:{WATCH_EMAIL} is:unread').execute()
    messages = results.get('messages', [])
    if not messages:
        print("No new emails.")
        return None
    for msg in messages:
        msg_data = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
        payload = msg_data['payload']
        headers = payload['headers']
        subject = next(header['value'] for header in headers if header['name'] == 'Subject')
        print(f"New email found: {subject}")

        # Extract plain text body
        email_body = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data')
                    if data:
                        email_body = base64.urlsafe_b64decode(data).decode('utf-8')
                        break
        else:
            data = payload['body'].get('data')
            if data:
                email_body = base64.urlsafe_b64decode(data).decode('utf-8')

        return msg_data['id'], email_body
    return None

# Send reply to a message
def send_reply(service, message_id, reply_text, subject_line):
    message = service.users().messages().get(userId='me', id=message_id, format='full').execute()
    thread_id = message['threadId']
    to_email = next(header['value'] for header in message['payload']['headers'] if header['name'] == 'From')

    raw_message = (
        f"From: me\n"
        f"To: {to_email}\n"
        f"Subject: {subject_line}\n"
        f"In-Reply-To: {message_id}\n"
        f"References: {message_id}\n\n"
        f"{reply_text}"
    )
    raw_message_bytes = base64.urlsafe_b64encode(raw_message.encode("utf-8")).decode("utf-8")
    message_body = {'raw': raw_message_bytes, 'threadId': thread_id}

    sent_message = service.users().messages().send(userId='me', body=message_body).execute()
    print(f" Replied to {to_email} with subject: '{subject_line}'")

    # Mark original message as READ to prevent re-replying
    service.users().messages().modify(
        userId='me',
        id=message_id,
        body={'removeLabelIds': ['UNREAD']}
    ).execute()
    print(f" Marked message {message_id} as READ")


# Main bot logic (called by scheduler)
def bot_main():
    service = get_gmail_service()
    result = check_for_new_email(service)
    if result:
        message_id, email_body = result
        print("Generating subject...")
        subject_line = generate_subject(email_body)
        print("Generating reply...")
        reply_text = generate_reply(email_body)
        time.sleep(REPLY_DELAY_SECONDS)
        send_reply(service, message_id, reply_text, subject_line)
    else:
        print("No email to reply to this time.")

# Main program
if __name__ == "__main__":
    scheduler = BackgroundScheduler()
    scheduler.start()
    scheduler.add_job(bot_main, 'interval', minutes=CHECK_INTERVAL_MINUTES)
    print(" Gmail Auto-Reply Bot is running... Press Ctrl+C to exit.")
    try:
        while True:
            time.sleep(2)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        print("Bot stopped.")

from dotenv import load_dotenv
import os

load_dotenv()
basedir = os.path.abspath(os.path.dirname(__file__))

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4.1")
ENABLE_PLATFORM_ADAPTATION = os.getenv("ENABLE_PLATFORM_ADAPTATION", "false").lower() == "true"
SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'applications.db')
SQLALCHEMY_TRACK_MODIFICATIONS = False


G_CLIENT_SECRET = os.getenv("G_CLIENT_SECRET")
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"  # Only for local dev
SCOPES = ["https://www.googleapis.com/auth/gmail.compose"]
CLIENT_SECRETS_FILE = ".secret.json"

NAME = "your name"
EMAIL = "your email"
PHONE = "your phonenumber"
'''
FOR LATER IMPLEMENTATION
from config import ENABLE_PLATFORM_ADAPTATION

if ENABLE_PLATFORM_ADAPTATION:
    # Run platform-specific adaptation logic
else:
    # Use default generic behavior
'''

#from openai import OpenAI
#client = OpenAI()
#print(client.models.list())

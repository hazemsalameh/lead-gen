"""Run this once to authenticate hazemwebdesign@gmail.com via OAuth."""
from google_auth_oauthlib.flow import InstalledAppFlow
import pickle

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]

flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
creds = flow.run_local_server(port=8081)

with open("token.pickle", "wb") as f:
    pickle.dump(creds, f)

print("Done! token.pickle saved.")

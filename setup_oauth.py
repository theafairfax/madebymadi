"""Create Streamlit secrets locally using the owner's Google consent."""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import urlparse

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPE = "https://www.googleapis.com/auth/spreadsheets"
CALLBACK = "http://localhost:8765/"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client_json", type=Path)
    parser.add_argument("spreadsheet", help="Google spreadsheet URL or ID")
    parser.add_argument("--output", type=Path, default=Path(".streamlit/secrets.toml"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists. Choose a new filename with --output.")
    sheet_id = args.spreadsheet.strip()
    if sheet_id.startswith("https://"):
        match = re.search(r"/spreadsheets/d/([\w-]+)", urlparse(sheet_id).path)
        sheet_id = match.group(1) if match else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sheet_id):
        parser.error("Supply the spreadsheet URL or ID.")
    config = json.loads(args.client_json.read_text(encoding="utf-8-sig"))
    if "web" in config:
        if CALLBACK not in config["web"].get("redirect_uris", []):
            print(f"Register {CALLBACK} as an authorized redirect URI on this Web client before signing in.")
    elif "installed" not in config:
        parser.error("Expected a Google Web application or Desktop OAuth client download.")
    flow = InstalledAppFlow.from_client_config(config, scopes=[SCOPE])
    creds = flow.run_local_server(host="localhost", port=8765, prompt="consent", access_type="offline",
                                  authorization_prompt_message="Opening Google consent in your browser: {url}")
    if not creds.refresh_token:
        parser.error("Google did not return a refresh token. Run setup again and grant offline access.")
    sections = {
        "sheets": dict(spreadsheet_id=sheet_id, inventory_tab="Sheet1", history_tab="Snapshots"),
        "google_oauth": dict(client_id=creds.client_id, client_secret=creds.client_secret,
                             refresh_token=creds.refresh_token),
    }
    content = "\n".join(f"[{name}]\n" + "".join(f"{k} = {json.dumps(v)}\n" for k, v in fields.items())
                        for name, fields in sections.items())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with os.fdopen(os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as output:
        output.write(content)
    print(f"Saved {args.output}. Keep this file private.")


if __name__ == "__main__":
    main()

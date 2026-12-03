# Made by Madi

A Streamlit inventory dashboard for Madison's resale business.

## Run locally

Use Python 3.12, install dependencies with `python -m pip install -r requirements.txt`, and launch with `python -m streamlit run app.py`. The Model and CSV preview work before Google is connected.

## Connect with a downloaded Google OAuth client (Web or Desktop)

Enable the Google Sheets API. For a Web client, add `http://localhost:8765/` under Authorized redirect URIs in Google Auth Platform → Clients. For an External app in Testing, add the consenting Google account as a test user. Google normally expires testing-mode refresh tokens for Sheets after seven days.

From the repository folder, install requirements and run the following on your own computer:

```powershell
python setup_oauth.py "$HOME/Downloads/YOUR_CLIENT_FILE.json" "YOUR_SPREADSHEET_URL"
```

Sign in with an account that can edit the spreadsheet. The helper creates .streamlit/secrets.toml with the OAuth client ID, client secret, refresh token and sheet settings. Edit inventory_tab if necessary. If the file already exists, use --output with a new private path. For Community Cloud, paste the generated TOML into app Settings → Secrets. Limit app access to trusted users because every viewer uses the consenting account's sheet permissions through the app. Keep both files out of GitHub.

## Alternatively, connect with a service account

1. Enable the Google Sheets and Google Drive APIs in your Google Cloud project. Create a service account and a JSON key.
2. Share the spreadsheet with the service account's client_email as Editor.
3. Copy .streamlit/secrets.toml.example to .streamlit/secrets.toml. Fill in the spreadsheet ID, tab names, and matching fields from the JSON key. Preserve newline escapes in the private key. Keep the credentials private.
4. For Streamlit Community Cloud, select this repository and app.py, enter the same TOML in the app's Secrets settings, and restrict app access to people who should see inventory and save snapshots.

## Worksheets and calculations

The inventory reader recognizes the two-row header in the supplied export, uses the first column for item names, and ignores the summary columns on the right. Each named row represents one inventory unit or lot. A numeric Sold price (including zero) marks a completed sale. Enter zero explicitly for a free item.

Snapshot gross profit is sale proceeds less the purchase cost of sold items. Net purchase cash flow deducts the purchase cost of all items. Both exclude fees, shipping and subscriptions. Average time to sale is measured from List Date to Sold Date and excludes incomplete or reversed date pairs.

In Model, N is monthly volume times months. Revenue = N × average sale price. Profit = revenue × (1 − fee percentage / 100) − N × (average cost + shipping per unit) − total period subscriptions.

Save live snapshot appends the current cumulative metrics with a UTC timestamp to the designated history worksheet, creating it on first use. CSV uploads are preview-only. Historical charts show business-to-date totals or averages as observed on each save. Avoid adding cumulative snapshots together.

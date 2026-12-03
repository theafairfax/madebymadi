import csv
from datetime import datetime, timezone
from io import StringIO

from google.oauth2.credentials import Credentials
import gspread
import pandas as pd
import streamlit as st
from gspread.exceptions import WorksheetNotFound

from metrics import inventory, summarize

st.set_page_config(page_title="Made by Madi", layout="wide")
st.title("Made by Madi")
model, snapshot, history = st.tabs(["Model", "Snapshot", "Historical data"])

with model:
    st.subheader("Model a selling period")
    a, b, c = st.columns(3)
    months = a.number_input("Months in period", 1, 120, 3)
    units = a.number_input("Units sold per month", 0, 100000, 10)
    price = b.number_input("Average sale price ($)", 0.0, value=25.0)
    cost = b.number_input("Average cost per unit sold ($)", 0.0, value=8.0)
    fee = c.number_input("Transaction fee (%)", 0.0, 100.0, 10.0)
    shipping = c.number_input("Shipping and handling per sale ($)", 0.0, value=3.0)
    subs = a.number_input("Subscriptions for entire period ($)", 0.0, value=0.0)
    n = units * months
    revenue = n * price
    profit = revenue * (1 - fee / 100) - n * (cost + shipping) - subs
    a, b, c = st.columns(3)
    a.metric("Period units sold", n)
    b.metric("Period revenue", f"${revenue:,.2f}")
    c.metric("Period profit", f"${profit:,.2f}")
    st.caption("Cumulative projections assume steady monthly sales and spread subscriptions evenly across the period.")
    projection = pd.DataFrame({"Month": range(months + 1)})
    for label, total in [("Revenue", revenue), ("Profit", profit)]:
        projection[label] = projection.Month * total / months
    st.line_chart(projection, x="Month", y=["Revenue", "Profit"], y_label="Dollars")

try:
    config = dict(st.secrets.get("sheets", {}))
except FileNotFoundError:
    config = {}
book = None
source = config.get("inventory_tab", "Sheet1")
target = config.get("history_tab", "Snapshots")
if config:
    try:
        if source.casefold() == target.casefold():
            raise ValueError("Choose different inventory and snapshot worksheet names.")
        if "google_oauth" in st.secrets:
            oauth = st.secrets["google_oauth"]
            credentials = Credentials(
                token=None, client_id=oauth["client_id"], client_secret=oauth["client_secret"],
                refresh_token=oauth["refresh_token"], token_uri="https://oauth2.googleapis.com/token",
            )
            client = gspread.authorize(credentials)
        else:
            client = gspread.service_account_from_dict(dict(st.secrets["gcp_service_account"]))
        book = client.open_by_key(config["spreadsheet_id"])
    except Exception as exc:
        st.warning(f"Google connection unavailable ({type(exc).__name__}). Check secrets and sharing.")

with snapshot:
    st.subheader("Inventory snapshot")
    if book:
        st.button("Refresh from Google Sheets")
    upload = st.file_uploader("Preview an inventory CSV", type="csv")
    try:
        rows = (list(csv.reader(StringIO(upload.getvalue().decode("utf-8-sig")))) if upload
                else book.worksheet(source).get_all_values() if book else None)
        if rows is None:
            st.info("Connect your Google Sheet or upload its CSV export to view a snapshot.")
        else:
            items = inventory(rows)
            summary = summarize(items)
            for start in (0, 4):
                for col, (label, value) in zip(st.columns(4), list(summary.items())[start:start + 4]):
                    fmt = ",.0f" if label.startswith("Units") else ",.2f"
                    prefix = "" if label.startswith("Units") or "days" in label else "$"
                    col.metric(label, "—" if pd.isna(value) else prefix + format(value, fmt))
            st.caption("Inventory cost covers unsold items. Gross profit deducts sold-item cost. Days to sale uses completed sales with valid listing and sale dates.")
            st.bar_chart(pd.Series({k: summary[k] for k in ["Inventory cost", "Revenue", "Gross profit"]}, name="Dollars"))
            st.dataframe(items, hide_index=True)
            if st.button("Save live snapshot", disabled=upload is not None or book is None):
                headers = ["Captured UTC", *summary]
                try:
                    sheet = book.worksheet(target)
                except WorksheetNotFound:
                    sheet = book.add_worksheet(target, rows=1000, cols=len(headers))
                existing = sheet.row_values(1)
                if existing and existing != headers:
                    raise ValueError("Snapshot worksheet headers differ. Choose an empty worksheet in secrets.")
                stamp = datetime.now(timezone.utc).isoformat()
                row = [stamp, *["" if pd.isna(v) else float(v) for v in summary.values()]]
                sheet.append_rows([row] if existing else [headers, row], value_input_option="RAW")
                st.success("Snapshot saved.")
    except ValueError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Snapshot operation failed ({type(exc).__name__}). Check worksheet names, permissions and connectivity.")

with history:
    st.subheader("Saved performance")
    try:
        records = book.worksheet(target).get_all_records() if book else []
        if records:
            frame = pd.DataFrame(records).set_index("Captured UTC")
            frame.index = pd.to_datetime(frame.index, utc=True)
            frame = frame.apply(pd.to_numeric, errors="raise").sort_index()
            metric = st.selectbox("Metric over time", frame.columns)
            st.line_chart(frame[[metric]])
            st.dataframe(frame, use_container_width=True)
        else:
            st.info("Save a live snapshot to start tracking performance over time.")
    except WorksheetNotFound:
        st.info("Your first saved snapshot will appear here.")
    except Exception as exc:
        st.error(f"Could not read snapshot history ({type(exc).__name__}). Check the worksheet and its headers.")

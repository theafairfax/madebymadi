import pandas as pd


def inventory(rows):
    for i, row in enumerate(rows):
        headers = [str(v).strip() for v in row]
        if {"Cost", "Listed", "Sold", "List Date", "Sold Date"}.issubset(headers):
            break
    else:
        raise ValueError("Expected the inventory headers Cost, Listed, Sold, List Date and Sold Date.")
    headers[0] = "Item"
    records = [dict(zip(headers, r)) for r in rows[i + 1:] if r and str(r[0]).strip()]
    items = pd.DataFrame(records, columns=["Item", "Cost", "Sold", "List Date", "Sold Date"])
    for col in ["Cost", "Sold"]:
        values = items[col].fillna("").astype(str).str.strip().str.replace(r"[$,]", "", regex=True)
        items[col] = pd.to_numeric(values.replace("", None), errors="raise")
    if items.Cost.isna().any():
        raise ValueError("Enter a cost for each item. Use 0 for free inventory.")
    if (items["Sold Date"].fillna("").ne("") & items.Sold.isna()).any():
        raise ValueError("An item has a sold date but no sale price.")
    return items


def summarize(items):
    sold = items[items.Sold.notna()]
    days = (pd.to_datetime(sold["Sold Date"], errors="coerce") -
            pd.to_datetime(sold["List Date"], errors="coerce")).dt.days
    return {
        "Units sold": len(sold),
        "Units on hand": len(items) - len(sold),
        "Inventory cost": items.loc[items.Sold.isna(), "Cost"].sum(),
        "Revenue": sold.Sold.sum(),
        "Gross profit": (sold.Sold - sold.Cost).sum(),
        "Average gross profit": (sold.Sold - sold.Cost).mean(),
        "Average days to sale": days[days >= 0].mean(),
        "Net purchase cash flow": sold.Sold.sum() - items.Cost.sum(),
    }

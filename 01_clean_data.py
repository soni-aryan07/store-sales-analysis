"""
01_clean_data.py
------------------------------------------------------------------
Cleans 'sales_store_raw.csv' and writes 'sales_store_clean.csv'.

Can be run two ways:
  (a) standalone in Jupyter / VS Code, or
  (b) pasted into Power BI  ->  Get Data > Python script
      (in Power BI, delete the pd.read_csv line and the to_csv line,
       and point the script at the already-loaded 'dataset' frame).
------------------------------------------------------------------
"""
import numpy as np
import pandas as pd

RAW   = "sales_store_raw.csv"
CLEAN = "sales_store_clean.csv"

df = pd.read_csv(RAW)
log = {"rows_in": len(df)}

# ------------------------------------------------------------ 1. drop empty column
blank_share = lambda s: (s.isna() | (s.astype(str).str.strip() == "")).mean()
empty_cols  = [c for c in df.columns if blank_share(df[c]) > 0.95]
df = df.drop(columns=empty_cols)
log["dropped_columns"] = empty_cols

# ------------------------------------------------------------ 2. remove duplicates
before = len(df)
df = df.drop_duplicates()
log["duplicates_removed"] = before - len(df)

# ------------------------------------------------------------ 3. trim + standardise text
# Update: exclude="number" selects the text columns in both pandas 2 and pandas 3
text_cols = df.select_dtypes(exclude="number").columns
for c in text_cols:
    df[c] = df[c].astype(str).str.strip().replace({"nan": np.nan})

df["Region"]   = df["Region"].str.title()
df["Category"] = df["Category"].str.title()
df["City"]     = df["City"].str.title()

# Segment: fix casing and the 'HomeOffice' variant
df["Segment"] = (df["Segment"].str.replace(r"(?<=[a-z])(?=[A-Z])", " ", regex=True)
                              .str.title().str.strip())

# Order Priority: expand abbreviations
prio_map = {"L": "Low", "Med": "Medium", "Hi": "High", "Critical": "Critical",
            "Low": "Low", "Medium": "Medium", "High": "High"}
df["Order Priority"] = (df["Order Priority"].str.strip().str.title()
                          .replace({"Critical": "Critical"})
                          .map(lambda v: prio_map.get(v, prio_map.get(str(v).title(), v))))

# ------------------------------------------------------------ 4. numeric conversion
df["Sales"] = (df["Sales"].astype(str)
                 .str.replace(r"[^0-9.\-]", "", regex=True)   # strip $, EUR, commas
                 .replace("", np.nan).astype(float))
df["Profit"]   = pd.to_numeric(df["Profit"], errors="coerce")
df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
df["Discount"] = pd.to_numeric(df["Discount"], errors="coerce")

# ------------------------------------------------------------ 5. dates (mixed formats)
def parse_mixed(s):
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    eur = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(eur)

df["Order Date"] = parse_mixed(df["Order Date"])
df["Ship Date"]  = parse_mixed(df["Ship Date"])
log["unparsed_dates"] = int(df["Order Date"].isna().sum())

# ------------------------------------------------------------ 6. missing values
df["Customer Name"] = df["Customer Name"].replace(
    {"": np.nan, "N/A": np.nan, "Unknown": np.nan, "unknown": np.nan})
log["customer_name_missing"] = int(df["Customer Name"].isna().sum())

# Update: recover missing names from the Customer ID where possible.
# Five Customer IDs are shared by two different customers (for example C-7221 is
# used by both Clara Tanaka and Imran Petrov), so a name is only filled in when
# the ID belongs to exactly one customer.
names_per_id = df.dropna(subset=["Customer Name"]).groupby("Customer ID")["Customer Name"].unique()
log["shared_customer_ids"] = int((names_per_id.str.len() > 1).sum())
unique_name = names_per_id[names_per_id.str.len() == 1].str[0]
recovered = df["Customer Name"].isna() & df["Customer ID"].isin(unique_name.index)
df.loc[recovered, "Customer Name"] = df.loc[recovered, "Customer ID"].map(unique_name)
log["customer_name_recovered"] = int(recovered.sum())

df["Customer Name"] = df["Customer Name"].fillna("Unknown Customer")

df["City"] = df["City"].replace({"": np.nan}).fillna("Not Recorded")

# Quantity: median imputation (only ~2% of rows)
qty_median = df["Quantity"].median()
log["quantity_imputed"] = int(df["Quantity"].isna().sum())
df["Quantity"] = df["Quantity"].fillna(qty_median)

# Profit: drop, because it is the analysis target and must not be invented
log["profit_rows_dropped"] = int(df["Profit"].isna().sum())
df = df.dropna(subset=["Profit", "Sales"])

# ------------------------------------------------------------ 7. business rules
log["negative_quantity_fixed"] = int((df["Quantity"] <= 0).sum())
df.loc[df["Quantity"] <= 0, "Quantity"] = df.loc[df["Quantity"] <= 0, "Quantity"].abs()
df = df[df["Quantity"] > 0]

log["invalid_discount_fixed"] = int((df["Discount"] > 1).sum())
df.loc[df["Discount"] > 1, "Discount"] = np.nan
df["Discount"] = df["Discount"].fillna(df["Discount"].median())

bad_ship = df["Ship Date"] < df["Order Date"]
log["ship_before_order"] = int(bad_ship.sum())
df.loc[bad_ship, "Ship Date"] = pd.NaT

# ------------------------------------------------------------ 8. derived columns
df["Order Month"]    = df["Order Date"].dt.to_period("M").dt.to_timestamp()
df["Order Year"]     = df["Order Date"].dt.year
df["Profit Margin"]  = df["Profit"] / df["Sales"]
df["Shipping Days"]  = (df["Ship Date"] - df["Order Date"]).dt.days
df["Is Loss Making"] = df["Profit"] < 0

df = df.reset_index(drop=True)
log["rows_out"] = len(df)

df.to_csv(CLEAN, index=False)

print("=== CLEANING LOG ===")
for k, v in log.items():
    print(f"{k:28s}: {v}")
print(f"\nretention: {log['rows_out'] / log['rows_in']:.1%}")
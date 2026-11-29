# ============================================================
# 02_analysis.py
# Correlation, regression and customer grouping.
#
# Run this after 01_clean_data.py
# ============================================================

import pandas as pd
from scipy import stats
import statsmodels.api as sm
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

df = pd.read_csv("sales_store_clean.csv")


# ------------------------------------------------------------
# 1. How closely are Sales and Profit related?
# ------------------------------------------------------------
correlation = df["Sales"].corr(df["Profit"])
print("Correlation between Sales and Profit:", round(correlation, 3))

# Get the p-value as well, to check it is not down to chance
r, p_value = stats.pearsonr(df["Sales"], df["Profit"])
print("p-value:", p_value)

# Discount against profit margin
discount_corr = df["Discount"].corr(df["Profit Margin"])
print("Correlation between Discount and Profit Margin:", round(discount_corr, 3))


# ------------------------------------------------------------
# 2. Does the relationship change by category?
# ------------------------------------------------------------
print("\nCorrelation for each category:")
categories = df["Category"].unique()
for category in categories:
    rows = df[df["Category"] == category]
    category_corr = rows["Sales"].corr(rows["Profit"])
    print(" ", category, "->", round(category_corr, 3), " orders:", len(rows))

print("\nCorrelation for each segment:")
segments = df["Segment"].unique()
for segment in segments:
    rows = df[df["Segment"] == segment]
    segment_corr = rows["Sales"].corr(rows["Profit"])
    print(" ", segment, "->", round(segment_corr, 3), " orders:", len(rows))


# ------------------------------------------------------------
# 3. Work out a correlation for each customer
# ------------------------------------------------------------
# Skip the "Unknown Customer" label, because that is not a real
# person - it is just where we filled in missing names.
real_customers = df[df["Customer Name"] != "Unknown Customer"]

customer_rows = []
for customer in real_customers["Customer Name"].unique():
    orders = real_customers[real_customers["Customer Name"] == customer]

    # A correlation needs enough orders to mean anything
    if len(orders) < 5:
        continue

    customer_rows.append({
        "Customer Name": customer,
        "Orders": len(orders),
        "Total Sales": orders["Sales"].sum(),
        "Total Profit": orders["Profit"].sum(),
        "Avg Discount": orders["Discount"].mean(),
        "Correlation": round(orders["Sales"].corr(orders["Profit"]), 3)
    })

customers = pd.DataFrame(customer_rows)
customers.to_csv("customer_correlation.csv", index=False)
print("\nCustomers with 5 or more orders:", len(customers))


# ------------------------------------------------------------
# 4. Regression: what drives profit?
# ------------------------------------------------------------
# We test whether Sales, Quantity and Discount explain Profit.
inputs = df[["Sales", "Quantity", "Discount"]]
inputs = sm.add_constant(inputs)
target = df["Profit"]

model = sm.OLS(target, inputs).fit()
print("\n--- Regression results ---")
print(model.summary())

# Update: the residuals are heavy-tailed (kurtosis ~17), so the standard errors
# are re-checked with heteroskedasticity-robust (HC3) errors. The coefficients
# stay the same; only the uncertainty around them changes.
robust = sm.OLS(target, inputs).fit(cov_type="HC3")
print("\n--- Same regression with robust (HC3) standard errors ---")
print(robust.summary().tables[1])


# ------------------------------------------------------------
# 5. Group the customers with K-means
# ------------------------------------------------------------
# Pick the four things we want to group customers on
features = customers[["Total Sales", "Total Profit", "Orders", "Avg Discount"]]

# Put them on the same scale, otherwise Total Sales (in thousands)
# would completely overpower Avg Discount (a small decimal)
scaler = StandardScaler()
scaled_features = scaler.fit_transform(features)

# Try a few different numbers of groups to see which looks best
print("\nChecking how many groups to use:")
for k in range(2, 8):
    test_model = KMeans(n_clusters=k, n_init=10, random_state=42)
    test_model.fit(scaled_features)
    # Update: the silhouette score (-1 to 1, higher = better separated groups)
    # is printed next to the inertia, because the inertia curve has no clear elbow.
    silhouette = silhouette_score(scaled_features, test_model.labels_)
    print("  groups:", k, " score:", round(test_model.inertia_, 1),
          " silhouette:", round(silhouette, 3))

# 4 groups gave a good balance of detail and simplicity.
# Update: 2 groups separate best statistically, and 3-5 groups score about the
# same, so the groups overlap. 4 is chosen because the profiles are easy to
# act on, not because it is the statistically best split.
kmeans = KMeans(n_clusters=4, n_init=10, random_state=42)
kmeans.fit(scaled_features)
customers["Cluster"] = kmeans.labels_

# See what each group looks like
summary = customers.groupby("Cluster")[
    ["Total Sales", "Total Profit", "Orders", "Avg Discount"]
].mean()
summary["Customers"] = customers.groupby("Cluster").size()
print("\n--- Group profiles ---")
print(summary.round(2))

# Give the groups useful names, best profit first
ranked = summary.sort_values("Total Profit", ascending=False)
names = ["Champions", "Loyal High-Value", "Steady Regulars", "Discount-Driven"]

cluster_names = {}
position = 0
for cluster_number in ranked.index:
    cluster_names[cluster_number] = names[position]
    position = position + 1

customers["Cluster Name"] = customers["Cluster"].replace(cluster_names)
customers.to_csv("customer_clusters.csv", index=False)
print("\nGroup sizes:")
print(customers["Cluster Name"].value_counts())


# ------------------------------------------------------------
# 6. Headline numbers for the report
# ------------------------------------------------------------
print("\n--- Key figures ---")
print("Total Sales:", round(df["Sales"].sum()))
print("Total Profit:", round(df["Profit"].sum()))
print("Profit Margin:", round(df["Profit"].sum() / df["Sales"].sum() * 100, 2), "%")
print("Average Order Quantity:", round(df["Quantity"].mean(), 2))
print("Loss-making orders:", round(df["Is Loss Making"].mean() * 100, 1), "%")

print("\nSales and profit by category:")
by_category = df.groupby("Category")[["Sales", "Profit"]].sum()
# Update: margin = total profit / total sales, the same definition as the
# overall Profit Margin above and the Profit Margin DAX measure in Power BI
by_category["Margin %"] = (by_category["Profit"] / by_category["Sales"] * 100).round(1)
by_category["Share of sales %"] = (by_category["Sales"] / by_category["Sales"].sum() * 100).round(1)
by_category["Share of profit %"] = (by_category["Profit"] / by_category["Profit"].sum() * 100).round(1)
by_category["Loss-making orders %"] = (df.groupby("Category")["Is Loss Making"].mean() * 100).round(1)
print(by_category.round(1).to_string())

print("\nSales and profit by region:")
print(df.groupby("Region")[["Sales", "Profit"]].sum().round(0))

print("\nSales and profit by order priority:")
print(df.groupby("Order Priority")[["Sales", "Profit"]].sum().round(0))

# Group the orders into discount bands to find the break-even point
print("\nProfit by discount band:")
bands = pd.cut(df["Discount"],
               bins=[-0.01, 0.001, 0.15, 0.25, 0.30, 1.0],
               labels=["0%", "1-15%", "16-25%", "26-30%", "over 30%"])
band_summary = df.groupby(bands, observed=True)[["Sales", "Profit"]].sum()
band_summary["Margin %"] = (band_summary["Profit"] / band_summary["Sales"] * 100).round(1)
band_summary["Orders"] = df.groupby(bands, observed=True).size()
print(band_summary.round(0))

# Update: the data only contains a few discount levels (0, 10, 15, 20, 30, 40
# and 50%), so the margin is shown for each level. The break-even point lies
# between the last profitable and the first loss-making level; it is estimated
# by linear interpolation between those two levels.
print("\nProfit margin by discount level:")
levels = df.groupby("Discount")[["Sales", "Profit"]].sum()
levels["Margin %"] = (levels["Profit"] / levels["Sales"] * 100).round(1)
levels["Orders"] = df.groupby("Discount").size()
print(levels.round({"Sales": 0, "Profit": 0, "Margin %": 1}).to_string())

last_profitable = levels[levels["Margin %"] > 0].index.max()
first_loss = levels[levels["Margin %"] < 0].index.min()
m1 = levels.loc[last_profitable, "Profit"] / levels.loc[last_profitable, "Sales"]
m2 = levels.loc[first_loss, "Profit"] / levels.loc[first_loss, "Sales"]
break_even = last_profitable + (first_loss - last_profitable) * m1 / (m1 - m2)
print(f"Margin turns negative between {last_profitable:.0%} and {first_loss:.0%} discount "
      f"(estimated break-even: {break_even:.1%})")

high = df[df["Discount"] > 0.25]
print(f"Orders discounted above 25%: {len(high)}, profit: {high['Profit'].sum():,.0f} "
      f"({-high['Profit'].sum() / df['Profit'].sum():.1%} of total profit)")

print("\nTop 5 customers by sales:")
print(real_customers.groupby("Customer Name")["Sales"].sum().nlargest(5).round(0))
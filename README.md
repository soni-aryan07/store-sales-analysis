# Store Sales Profitability Analysis

Cleaning a messy retail sales dataset with Python, finding out **why revenue doesn't turn into profit**, and presenting the results in two **Power BI** dashboards.

## Key results

In this synthetic dataset, the business sold **€6.11M** over three years but kept only **€844,718** as profit (13.8% margin), and **16.3%** of all order lines lost money. The problem is margin, not revenue:

- **Discounts are the main cause.** Margin falls from 19.2% on undiscounted orders to 3.3% at a 20% discount and turns negative at 30% (−8.2%). The estimated break-even is a **23% discount**. The 231 order lines discounted above 25% lost **€59,010, or 7% of total profit**.
- **Furniture is the weak category.** It brings in 32.2% of sales but only 11.0% of profit (4.7% margin), and **26.6%** of its order lines lose money.
- **A "Discount-Driven" customer group** (73 customers) spends almost as much as the "Steady Regulars" (€16,581 vs €19,694 on average) but returns **less than half the profit** (€1,418 vs €2,961). The difference: an average discount of 12.5% vs 5.3%.

![Executive Summary dashboard](images/executive_summary.png)

## Data

- **Source:** A synthetic dataset I generated with an AI tool, modelled on the well-known Superstore sample data. Errors were deliberately added (duplicates, inconsistent labels, text-formatted numbers, mixed date formats, missing and invalid values) to practise data cleaning. All customers are fictional.
- **Content:** 2,295 order lines for a fictional German retailer, January 2022 – December 2024: customer, region, product, sales, quantity, discount, profit and order priority.

## Data cleaning

`01_clean_data.py` turns the raw file into an analysis-ready table and logs every fix:

| Issue | Rows affected | Fix |
|---|---:|---|
| `Notes` column more than 95% empty | all | Dropped |
| Exact duplicate rows | 95 | Removed |
| Inconsistent labels: 16 spellings of 4 regions, 7 of 3 segments, 6 of 3 categories, 8 of 4 priorities (`south`, `  West `, `HomeOffice`, `Hi`, `Med`, …) | many | Trimmed, title-cased, abbreviations mapped |
| Sales stored as text with `$`, `EUR` and thousands separators (`"1,760.97"`, `$424.17 EUR`) | most | Converted to numbers |
| Two date formats (`24/07/2024` and `2024-07-24`) | all | Both parsed explicitly |
| Missing customer names | 70 | 68 recovered from the Customer ID, 2 kept as "Unknown Customer" |
| Missing quantity | 39 | Median imputation |
| Missing profit | 55 | Removed: profit is what the analysis explains, so it is not invented |
| Negative quantity | 24 | Absolute value (sign-entry error) |
| Discount above 100% | 12 | Replaced with the median discount (0%) |

**Result:** 2,145 of 2,295 rows kept (93.5%), plus derived columns for order month, profit margin, shipping days and a loss-making flag.

## Analysis

`02_analysis.py` runs the statistics:

- **Correlation:** sales and profit are strongly related overall (r = 0.83), but only weakly for Furniture (r = 0.32). Furniture's thin margin means a discount pushes an order into a loss much sooner, so the scatter fans out.
- **Discounts:** discount and profit margin are strongly negatively correlated (r = −0.84).

| Discount | Order lines | Sales (€) | Profit (€) | Margin |
|---:|---:|---:|---:|---:|
| 0% | 1,242 | 4,063,128 | 778,813 | 19.2% |
| 10% | 283 | 770,483 | 83,073 | 10.8% |
| 15% | 228 | 488,743 | 31,348 | 6.4% |
| 20% | 161 | 322,425 | 10,494 | 3.3% |
| 30% | 120 | 266,672 | −21,759 | −8.2% |
| 40% | 70 | 130,632 | −22,021 | −16.9% |
| 50% | 41 | 64,552 | −15,230 | −23.6% |

- **Regression** (profit explained by sales, quantity and discount): R² = 0.75. Holding sales and quantity constant, every 10 percentage points of discount cost about **€175 of profit per order line**. All effects stay significant with robust (HC3) standard errors.
- **Customer segmentation:** K-means on the 229 customers with at least five orders, using total sales, total profit, number of orders and average discount:

| Group | Customers | Avg sales (€) | Avg profit (€) | Avg orders | Avg discount |
|---|---:|---:|---:|---:|---:|
| Champions | 36 | 48,926 | 8,678 | 10.1 | 7.5% |
| Loyal High-Value | 44 | 31,766 | 4,109 | 12.5 | 7.6% |
| Steady Regulars | 76 | 19,694 | 2,961 | 7.5 | 5.3% |
| Discount-Driven | 73 | 16,581 | 1,418 | 8.0 | 12.5% |

The groups show that customers with similar spending can return very different profit, and the least profitable group is also the one with the highest average discount.

![Customer Insight dashboard](images/customer_insight.png)

## Power BI dashboards

- **Executive Summary:** KPI cards (sales, profit, margin, average quantity), top customers, sales by category, regional performance and the monthly trend, with Region and Category slicers.
- **Customer Insight:** the customer groups as a scatter plot, segment comparison, a customer detail table and the yearly trend, with Cluster and Segment slicers. A manager can, for example, select all Discount-Driven customers in the Corporate segment and get a named list for follow-up.
- The DAX measures are in `powerbi/dax_measures.dax`.

## Recommendations (if this were a real business)

1. **Require approval for discounts above 20%.** Margin turns negative between 20% and 30%; the deepest discounts alone cost 7% of total profit.
2. **Review Furniture pricing and discounting.** It is the second-largest category by sales but earns a 4.7% margin.
3. **Price express fulfilment separately.** Critical and High priority orders earn no better margins (12.9% and 12.5%) than Low and Medium (14.8% and 14.5%).

## Improvements over the original coursework version

This project started as a university assignment. On review, I fixed these points:

- **Recovered missing customer names.** 68 of the 70 missing names could be filled in from the Customer ID. While doing this, I found that **5 Customer IDs are shared by two different customers**, so a name is only filled in when the ID belongs to exactly one person.
- **Corrected the discount table.** In the original report, the "16–25%" row accidentally included the 30% orders and showed a loss. In fact, 20% discounts are still slightly profitable; losses start at 30%.
- **One margin definition everywhere.** The category margins in the report were averages of individual order margins, while the overall margin was total profit ÷ total sales. All margins now use total profit ÷ total sales, the same as the Power BI measure.
- **Honest choice of the number of groups.** Silhouette scores show that 2 groups separate best and 3–5 groups score about the same, so the groups overlap. 4 groups were kept because they are easy to act on.
- **Robust standard errors** confirm the regression results despite heavy-tailed residuals.

## How to run

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                            # creates .venv with the exact versions in uv.lock
uv run python 01_clean_data.py     # writes sales_store_clean.csv and prints the cleaning log
uv run python 02_analysis.py       # prints all results, writes customer_clusters.csv
```

Without uv: `pip install -r requirements.txt` in a virtual environment, then run the same commands without `uv run`.

The Power BI report (`powerbi/store_sales.pbix`) imports the CSV files the scripts create: `sales_store_clean.csv`, `customer_clusters.csv` and `customer_correlation.csv`. The data is saved inside the `.pbix`, so it opens without running anything. To rebuild it from scratch, run both scripts, then in Power BI go to *Transform data → Data source settings*, point the three sources to your CSV files, and click **Refresh**.

## Project structure

```
├── 01_clean_data.py          # cleaning, with a log of every fix
├── 02_analysis.py            # correlation, regression, discount analysis, customer groups
├── sales_store_raw.csv       # the original messy data
├── pyproject.toml            # project dependencies
├── uv.lock                   # exact versions (uv sync installs these)
├── requirements.txt          # same dependencies, for pip users
├── powerbi/
│   ├── dax_measures.dax      # DAX measures used in the report
│   └── store_sales.pbix      # Power BI report
└── images/                   # dashboard screenshots
```

## Author

**Aryan Soni** · [LinkedIn](https://www.linkedin.com/in/aryansoni7331)

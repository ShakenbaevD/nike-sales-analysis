# Reproduction and audit notes

## Source and unit of analysis

The supplied classroom CSV follows the [Nike Sales Dataset](https://www.kaggle.com/datasets/nayakganesh007/nike-sales-uncleaned-dataset). The raw file is omitted. The repository includes a transformed snapshot so the reports can run offline. Each retained ID counts as one order. There is no shopper identifier or exposure log.

The original cleaning script was unavailable. I reconstructed transformations by comparing the raw file with the submitted export. Multiple rules could fit those files. The code documents the specific reconstruction used here.

## Rebuild the cohort

Use the original file with its original row order and date strings. Spreadsheet applications may reinterpret ambiguous dates. Run the following command from the project root.

```sh
python src/prepare.py /path/to/Nike_Sales_Uncleaned.csv
```

Optionally append `--compare /path/to/Nike_Sales_Cleaned.csv` to verify the original course export before writing the new snapshot. The script checks all IDs, date, city, channel, product, product line, units, price, discount, revenue and profit. Numeric tolerance is 0.000001. Rebuild the reports with the commands in the [README](README.md).

| Step | Removed | Remaining |
|---|---:|---:|
| Source | — | 2,500 |
| First occurrence of an order ID | 114 | 2,386 |
| Date available | 582 | 1,804 |
| Positive quantity after filling blanks | 305 | 1,499 |
| Discount between zero and one inclusive | 113 | 1,386 |
| Match the final course export | 19 | 1,367 |

**Repeated IDs.** Records with the same ID can disagree on product and profit. First occurrence reproduces the historical choice, but order alone cannot resolve conflicts. One comparison excludes the 19 retained orders with a repeated source ID. These are distinct from the 19 final exclusions.

**Dates and cities.** The parser accepts YYYY-MM-DD, YYYY/MM/DD and DD-MM-YYYY. Bengaluru maps to Bangalore. Hyd and hyderbad map to Hyderabad. Observations span 26 July 2023 to 22 July 2025. Month counts jump from 36 in July 2024 to 103 in August 2024. Partial years and changing sample density make seasonal and annual growth claims unreliable.

**Missing inputs.** The 1,804 dated rows determine product-line medians before quantity and discount filters. Within the final cohort, 809 quantities and 691 prices use those medians. The original calculation sets 993 missing discounts to zero. These groups overlap. A size placeholder becomes Unknown. No assumed discount enters the recorded-only correlation.

**Final exclusions.** Discount ≥ 95% together with source profit above ₹500 separates the 19 omitted rows in these files. This is an inferred matching rule, with no independent business justification. It selects on the outcome. The snapshot keeps all 1,386 rows with an inclusion flag so the broader sample can be checked. The original export also sets two positive profits on zero-revenue orders to zero. The broader recorded-discount check uses the original profit values.

## Measures

| Field | Meaning |
|---|---|
| order_id, date | Source ID and ISO order date |
| product, line, city, channel, size | Product, category, standardized city, sales channel and order size label |
| units, price, discount | Quantity, list price per unit and fractional discount after filling missing values |
| revenue | Units × price × (1 − discount). Recomputed because missing inputs often produced zero revenue in the source |
| source_profit, profit | Supplied profit and course-compatible profit. Costs are unavailable |
| missing_units, missing_price, missing_discount | 1 if the corresponding input was absent |
| repeated_id, included | 1 for IDs repeated in the raw file and for rows retained by the course export, respectively |

Profit margin is total profit divided by total estimated revenue, undefined when the denominator is zero. Profit per order uses all retained orders in the selection. The dashboard slider adjusts only revenue for rows missing a discount. It holds volumes and prices fixed and makes no assumption about profit response.

43 orders have profit greater than reconstructed revenue. They remain visible in the baseline. The quality filter can exclude them. There are 324 loss-making orders. No generalization to actual company operations is warranted.

## Statistical check

The [Python analysis](src/analysis.py) resamples paired discount and profit observations with replacement within each Basketball subset. A fixed seed of 42 and 5,000 resamples give the 2.5th and 97.5th percentiles using linear interpolation. Intervals assume independent orders and condition on the selected rows. They do not capture uncertainty from filling missing inputs or possible repeated customers. Correlation measures linear association, so zero correlation does not rule out nonlinear responses.

## Power BI model

The editable [project](powerbi/Sales.pbip) uses Power BI Project format with a PBIR report. Use a current Power BI Desktop version supporting Power BI projects and the enhanced report format. Extract the full directory first. If prompted, enable those preview features, restart Desktop and open the project. Select **Home → Refresh**. You can save a separate PBIX copy in Desktop.

Each Power Query partition decodes embedded JSON rows. There are no local file paths, data gateway dependencies or remote credentials. Refresh loads the embedded snapshot. To change that snapshot, regenerate the model from Python. The generator overwrites its report definitions, so keep manual design changes in a separate copy.

| One side | Many side | Purpose |
|---|---|---|
| Products[Product] | Sales[Product] | 20 products and five product lines |
| Regions[City] | Sales[City] | Six city labels |
| Dates[Day] | Sales[Day] | ISO day, month and year for 510 observed dates |

The three relationships filter Sales in one direction. Dates contains observed days only. The report uses sortable ISO text for month and day and does not use time intelligence. Price and size vary within products, so both stay in Sales.

The three pages cover sales, profitability and discount evidence. On page 3, selecting Basketball should give 92 recorded discounts, 203 missing, 24 complete orders and six orders with profit above revenue. The Pearson measure uses recorded discounts only.

The [checks](tests/check.py) decompress all partitions, compare order amounts, test keys and verify chart field bindings. The [JavaScript tests](tests/dashboard.cjs) exercise the standalone dashboard with a minimal DOM. I also refreshed the project in Power BI Desktop and checked the numbers on all three pages against Python. The unfiltered totals were 1,367 orders, ₹14,042,822.91 in estimated revenue, ₹1,880,038.03 in profit and 13.39% margin.

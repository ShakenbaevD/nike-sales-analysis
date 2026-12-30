# Nike Sales Analysis

**Should a retailer reduce discounts on Basketball products?** I revisited my original Power BI recommendation after finding that **203 of 295** Basketball orders had no recorded discount. Among the 92 with a known discount, the correlation with order profit was **+0.055**. I would keep the current policy while testing offers with a randomized comparison.

**Diyar Shakenbayev** · Data Visualization, Narxoz University · Python, Power BI, DAX

[Download the interactive dashboard](https://github.com/ShakenbaevD/nike-sales-analysis/raw/refs/heads/main/dashboard.html) · [Power BI project](powerbi) · [Methods and audit](METHODS.md) · [Results](results)

![Dashboard preview showing estimated revenue, reported profit, margin, monthly revenue and profit by product line](results/overview.svg)

This independent case study uses synthetic retail data for six Indian cities. All monetary amounts are in Indian rupees. The figures describe the coursework sample and do not represent Nike’s financial results.

## Explore the dashboard

Download [dashboard.html](dashboard.html) and open the saved file in a browser. It runs offline. Select **Basketball** and switch **Data quality** from **All course orders** to **Discount recorded**. The table shrinks from 295 orders to 92. The scatterplot uses recorded discounts throughout.

Try ranking product lines by total profit, profit per order and margin. Use the slider to vary the assumed discount for missing values. The table exports the filtered breakdown to CSV.

For Power BI, [download the repository](https://github.com/ShakenbaevD/nike-sales-analysis/archive/refs/heads/main.zip), extract it and open **powerbi/Sales.pbip** in Power BI Desktop. Select **Refresh** to load the embedded tables. Keep the report and semantic model folders together. [Model and refresh notes](METHODS.md#power-bi-model)

## Three different leaders

| Product line | Orders | Total profit | Profit per order | Estimated margin |
|---|---:|---:|---:|---:|
| Lifestyle | 278 | **₹388,568** | ₹1,398 | 11.33% |
| Basketball | 295 | ₹386,558 | ₹1,310 | 11.76% |
| Soccer | 263 | ₹383,163 | **₹1,457** | 12.83% |
| Training | 287 | ₹379,913 | ₹1,324 | 15.95% |
| Running | 244 | ₹341,836 | ₹1,401 | **17.47%** |

Lifestyle led Basketball by only **₹2,009** in total profit. Soccer earned the most profit per order. Running led on margin, but 14 of its 244 orders showed profit above estimated revenue. I would check the source prices and costs before using that ranking to allocate inventory.

[Product lines](results/by_line.csv) · [Products](results/by_product.csv) · [Cities](results/by_city.csv) · [Channels](results/by_channel.csv) · [Months](results/by_month.csv)

## How much confidence should we place in the discount finding?

I used Pearson correlation between the discount fraction and reported order profit within Basketball. Each interval comes from 5,000 paired bootstrap resamples of orders.

| Sample | Orders | Pearson r | 95% interval |
|---|---:|---:|---:|
| Original export with zero-filled discounts | 295 | +0.004 | −0.113 to +0.123 |
| Recorded discounts only | 92 | +0.055 | −0.152 to +0.256 |
| Recorded units, price and discount | 24 | +0.045 | −0.386 to +0.462 |
| Recorded discounts before the final exclusions | 94 | +0.067 | −0.136 to +0.259 |

All six [sensitivity checks](results/discount_checks.csv) include zero in their intervals. A moderate association remains plausible. The data cover purchases only, so they cannot show whether a different offer would change conversion.

**Next experiment.** Randomly assign eligible shoppers to the current offer or a smaller discount. Keep each shopper in one group. Measure profit per eligible shopper, including zero for non-buyers, and monitor conversion and returns.

## What changed from the course project?

- Reconstructed the [2,500-to-1,367 row selection](results/cohort.csv) and matched every retained ID and amount against the original cleaned file.
- Preserved missing-data flags. Only **83 orders** had all three pricing inputs recorded. At an assumed 20% discount on the missing entries, estimated revenue falls from ₹14.04M to ₹11.72M with prices and quantities held fixed.
- Moved price and size to individual orders. The [Power BI model](powerbi/Sales.SemanticModel/model.bim) contains three dimensions and 15 explicit DAX measures.
- Replaced the earlier discount-cut recommendation with a testable hypothesis. The original selection and a broader comparison sample remain available for review.

## Reproduce

Run from the repository root with Python 3.11+ and Node.js 22. All scripts use standard libraries.

```sh
python src/analysis.py
python src/powerbi.py
node tests/dashboard.cjs --preview
python tests/check.py
```

The included [analysis data](data/orders.csv) support every result. See [data provenance and reconstruction](METHODS.md) for the original input, inferred rules and limitations.

Data source · [Nike Sales Dataset on Kaggle](https://www.kaggle.com/datasets/nayakganesh007/nike-sales-uncleaned-dataset) by nayakganesh007. This student project is independent of Nike.

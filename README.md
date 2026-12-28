
# 🏦 Bank Loan Portfolio Analysis (SQL + Power BI)

SQL analysis of **38,576 loan applications** issued from January to December 2021, using **MariaDB** (MySQL Workbench) for the queries and **Power BI** for the dashboard.

## 🎯 Objective

Track the health of a loan portfolio: how much was lent, how much came back, how good the loans are, and how these change month by month.

## 📊 Key Results

| KPI | Value |
|---|---|
| Total applications | 38,576 |
| Total funded amount | $435,757,075 |
| Total amount received | $473,070,933 |
| Average interest rate | 12.05% |
| Average DTI | 13.33% |
| ✅ Good loans | 86.18% |
| ❌ Bad loans (Charged Off) | 13.82% |

### Latest month (December 2021) vs November

| KPI | December | Change |
|---|---|---|
| Applications | 4,314 | ▲ 6.91% |
| Funded amount | $53,981,425 | ▲ 13.04% |
| Amount received | $58,074,380 | ▲ 15.84% |

*SQL groups all monthly figures by loan issue date. The Power BI dashboard measures amount received by last payment date, so it shows $40.97M for December (▲ 18.2%).*

## 📈 Power BI Dashboard

Three pages with slicers for grade, state, purpose and loan quality (they differ by page).

### Summary
KPIs, good vs bad loans and the loan status table.

![Summary page](images/summary.png)

### Overview
Trends by month, state, term, employment length, purpose and home ownership, with a metric selector.

![Overview page](images/overview.png)

### Details
Loan-level table.

![Details page](images/details.png)

## 💡 Insights

- **Term:** 60-month loans were charged off at 22.3%, about twice the rate of 36-month loans (10.7%).
- **Grade:** charge-off rate rises from 5.7% (grade A) to 31.3% (grade G).
- **Purpose:** debt consolidation is the largest category, with 47.2% of applications.
- **State:** California has the most applications (6,894), followed by New York (3,701).
- **Home ownership:** renters (47.8%) and mortgage holders (44.6%) make up most applicants.

## ❓ Questions Answered

| Section | Questions | Topics |
|---|---|---|
| Summary | Q1–Q8 | KPIs, MTD and MoM change, good vs bad loans, loan status |
| Overview | Q9–Q14 | Month, state, term, employment length, purpose, home ownership |
| Details | Q15–Q23 | Loan-level detail with optional filters |

## 🛠️ Skills Used

**SQL**

- Staging table and data validation before loading
- Stored procedure with custom error messages (`SIGNAL`)
- Views, `CASE` expressions and aggregate functions
- Common table expressions (`WITH`)
- Window functions (`LAG`, `SUM() OVER()`)

**Power BI**

- Three-page interactive dashboard with page navigation
- KPI cards with MTD and MoM change
- Donut, area, map, bar and treemap visuals
- Slicers and a metric selector

## 📁 Files

| File | Purpose |
|---|---|
| `bank_loan_mariadb.sql` | Creates the database and tables, checks and loads the CSV |
| `bank_loan_final.sql` | Analysis queries (Q1–Q23) |
| `images/` | Dashboard screenshots |

## ▶️ How to Run

1. Put `bank_loan.csv` on your computer and set its path in `bank_loan_mariadb.sql` (use `/`, not `\`).
2. Run `bank_loan_mariadb.sql`. It needs `LOCAL INFILE` enabled:
   - Run `SET GLOBAL local_infile = 1;`
   - In Workbench, add `OPT_LOCAL_INFILE=1` under **Edit Connection → Advanced → Others**, then reconnect.
3. Run `bank_loan_final.sql`.

> Running `bank_loan_mariadb.sql` again drops and reloads the tables.

## 👩‍💻 Author

**Avantika Rankhambe**, Junior Data Analyst
GitHub: [rankhambeavantika-source](https://github.com/rankhambeavantika-source)

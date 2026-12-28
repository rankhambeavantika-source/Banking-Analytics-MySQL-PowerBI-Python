/* =====================================================================
   BANK LOAN PORTFOLIO ANALYSIS  (MariaDB 10.3+)
   Final analysis script: Q1-Q23
   Needs table bank_loan to be loaded first. This script only reads the
   data, so it is safe to run again and again.
   ===================================================================== */

USE BankLoanDB;
SET NAMES utf8mb4;   -- needed to show the symbols

-- Good / bad loan flag
CREATE OR REPLACE VIEW vw_loan AS
SELECT *,
       CASE WHEN loan_status = 'Charged Off' THEN 'Bad Loan'
            ELSE 'Good Loan' END AS loan_quality
FROM bank_loan;

/* =====================================================================
   📊 SUMMARY PAGE
   ===================================================================== */

-- Q1-Q5: Headline KPIs
SELECT COUNT(id) AS total_applications,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS total_funded,
       CONCAT('$', FORMAT(SUM(total_payment), 0)) AS total_received,
       CONCAT(FORMAT(AVG(int_rate) * 100, 2), '%') AS avg_interest_rate,
       CONCAT(FORMAT(AVG(dti) * 100, 2), '%') AS avg_dti
FROM vw_loan;

-- MTD and MoM % for all five KPIs (latest month vs previous month)
WITH monthly AS (
    SELECT DATE_FORMAT(issue_date, '%Y-%m-01') AS month_start,
           COUNT(id)          AS applications,
           SUM(loan_amount) AS funded,
           SUM(total_payment) AS received,
           AVG(int_rate) * 100 AS avg_int_rate,
           AVG(dti) * 100      AS avg_dti
    FROM vw_loan
    GROUP BY DATE_FORMAT(issue_date, '%Y-%m-01')
),
kpi AS (
    SELECT month_start, 'Applications' AS kpi_name, applications AS kpi_value FROM monthly
    UNION ALL SELECT month_start, 'Funded Amount', funded FROM monthly
    UNION ALL SELECT month_start, 'Amount Received', received FROM monthly
    UNION ALL SELECT month_start, 'Avg Interest Rate', avg_int_rate FROM monthly
    UNION ALL SELECT month_start, 'Avg DTI', avg_dti FROM monthly
),
compared AS (
    SELECT month_start, kpi_name, kpi_value AS mtd,
           LAG(kpi_value) OVER (PARTITION BY kpi_name ORDER BY month_start) AS pmtd
    FROM kpi
)
SELECT kpi_name,
       CASE
           WHEN kpi_name IN ('Funded Amount', 'Amount Received') THEN CONCAT('$', FORMAT(mtd, 0))
           WHEN kpi_name LIKE 'Avg%' THEN CONCAT(FORMAT(mtd, 2), '%')
           ELSE FORMAT(mtd, 0)
       END AS mtd,
       CASE
           WHEN kpi_name IN ('Funded Amount', 'Amount Received') THEN CONCAT('$', FORMAT(pmtd, 0))
           WHEN kpi_name LIKE 'Avg%' THEN CONCAT(FORMAT(pmtd, 2), '%')
           ELSE FORMAT(pmtd, 0)
       END AS pmtd,
       CASE
           WHEN pmtd IS NULL OR pmtd = 0 THEN '-'
           WHEN mtd > pmtd THEN CONCAT('▲ ', FORMAT((mtd - pmtd) * 100 / NULLIF(pmtd, 0), 2), '%')
           WHEN mtd < pmtd THEN CONCAT('▼ ', FORMAT(ABS((mtd - pmtd) * 100 / NULLIF(pmtd, 0)), 2), '%')
           ELSE '● 0.00%'
       END AS mom_change
FROM compared
WHERE month_start = (SELECT MAX(month_start) FROM monthly);

-- Q6: Good vs bad loans
SELECT CASE WHEN loan_quality = 'Good Loan' THEN '✅ Good Loan'
            ELSE '❌ Bad Loan' END AS quality,
       COUNT(id) AS applications,
       CONCAT(FORMAT(COUNT(id) * 100 / SUM(COUNT(id)) OVER (), 2), '%') AS pct,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded,
       CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received
FROM vw_loan
GROUP BY loan_quality;

-- Q7-Q8: Loan status grid (charged-off funding is in the 'Charged Off' row)
SET @mtd_start = (SELECT DATE_FORMAT(MAX(issue_date), '%Y-%m-01') FROM bank_loan);

SELECT CASE loan_status
           WHEN 'Fully Paid'  THEN '✅ Fully Paid'
           WHEN 'Current'     THEN '⏳ Current'
           WHEN 'Charged Off' THEN '❌ Charged Off'
           ELSE loan_status
       END AS status,
       COUNT(id)          AS applications,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded,
       CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received,
       CONCAT('$', FORMAT(SUM(CASE WHEN issue_date >= @mtd_start THEN loan_amount ELSE 0 END), 0)) AS mtd_funded,
       CONCAT('$', FORMAT(SUM(CASE WHEN issue_date >= @mtd_start THEN total_payment ELSE 0 END), 0)) AS mtd_received,
       CONCAT(FORMAT(AVG(int_rate) * 100, 2), '%') AS avg_interest_rate,
       CONCAT(FORMAT(AVG(dti) * 100, 2), '%') AS avg_dti
FROM vw_loan
GROUP BY loan_status
ORDER BY applications DESC;

/* =====================================================================
   📊 OVERVIEW PAGE
   ===================================================================== */

-- Q9: Monthly trend
SELECT YEAR(issue_date) AS yr, MONTH(issue_date) AS month_no,
       MONTHNAME(issue_date) AS month_name,
       COUNT(id) AS applications, CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded,
       CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received
FROM vw_loan
GROUP BY YEAR(issue_date), MONTH(issue_date), MONTHNAME(issue_date)
ORDER BY yr, month_no;

-- Q10: By state
SELECT address_state, COUNT(id) AS applications,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded, CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received
FROM vw_loan
GROUP BY address_state
ORDER BY applications DESC;

-- Q11: By term
SELECT term, COUNT(id) AS applications,
       CONCAT(FORMAT(COUNT(id) * 100 / SUM(COUNT(id)) OVER (), 2), '%') AS pct,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded, CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received
FROM vw_loan
GROUP BY term
ORDER BY applications DESC;

-- Q12: By employment length
SELECT emp_length, COUNT(id) AS applications,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded, CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received
FROM vw_loan
GROUP BY emp_length
ORDER BY applications DESC;

-- Q13: By purpose
SELECT purpose, COUNT(id) AS applications,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded, CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received
FROM vw_loan
GROUP BY purpose
ORDER BY applications DESC;

-- Q14: By home ownership
SELECT home_ownership, COUNT(id) AS applications,
       CONCAT(FORMAT(COUNT(id) * 100 / SUM(COUNT(id)) OVER (), 2), '%') AS pct,
       CONCAT('$', FORMAT(SUM(loan_amount), 0)) AS funded, CONCAT('$', FORMAT(SUM(total_payment), 0)) AS received
FROM vw_loan
GROUP BY home_ownership
ORDER BY applications DESC;

/* =====================================================================
   📊 DETAILS PAGE
   ===================================================================== */

-- Q15-Q23: Loan-level detail (uncomment the WHERE line to act like slicers)
SELECT id AS loan_id, purpose, home_ownership, grade, sub_grade, issue_date,
       CONCAT('$', FORMAT(loan_amount, 0)) AS funded_amount,
       CONCAT(FORMAT(int_rate * 100, 2), '%') AS interest_rate,
       CONCAT('$', FORMAT(installment, 2)) AS installment,
       CONCAT('$', FORMAT(total_payment, 0)) AS amount_received
FROM vw_loan
-- WHERE loan_quality = 'Bad Loan' AND grade = 'B' AND address_state = 'CA'
ORDER BY sub_grade DESC, issue_date DESC;

SELECT '✅ ALL DONE' AS status;
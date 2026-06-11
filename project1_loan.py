# ============================================================
# PROJECT 1 : LOAN RISK ANALYSIS  (32 slides)
# Tables : cibil_data (External CIBIL, 62 cols) , bank_data (Internal Bank, 26 cols)
# Key    : PROSPECTID   |  Rows : 51,336 each
# ============================================================

SLIDES = {

1: {
"title": "Title Slide — Loan Risk Analysis",
"sql": """-- Create database for the project
CREATE DATABASE loan_risk_analysis;
USE loan_risk_analysis;""",
"python": """# Project setup — import core libraries
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

print("Loan Risk Analysis — Gaurav Dhillan")"""
},

2: {
"title": "Business Problem",
"sql": """-- Business problem: improve loan approval using internal + external data
-- Quick look at both source tables
SELECT * FROM cibil_data LIMIT 10;
SELECT * FROM bank_data  LIMIT 10;""",
"python": """# Load both datasets to start solving the business problem
import pandas as pd

cibil = pd.read_csv("external_cibil_data.csv")   # credit behaviour
bank  = pd.read_csv("internal_bank_data.csv")    # loan history

print(cibil.shape, bank.shape)
print(cibil.head())"""
},

3: {
"title": "Data Description (2 tables, 88 columns, 51,336 customers)",
"sql": """-- Verify the numbers shown on the slide
SELECT COUNT(*) AS total_customers FROM cibil_data;     -- 51,336

SELECT COUNT(*) AS cibil_columns
FROM information_schema.columns
WHERE table_name = 'cibil_data';                        -- 62

SELECT COUNT(*) AS bank_columns
FROM information_schema.columns
WHERE table_name = 'bank_data';                         -- 26""",
"python": """# Data description summary
print("CIBIL  :", cibil.shape[0], "rows ,", cibil.shape[1], "columns")
print("BANK   :", bank.shape[0], "rows ,", bank.shape[1], "columns")
print("Total columns :", cibil.shape[1] + bank.shape[1])   # 88

cibil.info()
bank.info()"""
},

4: {
"title": "Data Dictionary — External CIBIL (delinquency & enquiry columns)",
"sql": """-- Explore key delinquency / enquiry columns from the dictionary
SELECT PROSPECTID,
       time_since_recent_payment,
       num_times_delinquent,
       max_delinquency_level,
       num_deliq_6mts, num_deliq_12mts,
       num_times_30p_dpd, num_times_60p_dpd,
       tot_enq, CC_enq, CC_enq_L6m, CC_enq_L12m
FROM cibil_data
LIMIT 20;""",
"python": """# Inspect the dictionary columns described on this slide
cols = ["PROSPECTID","time_since_recent_payment","num_times_delinquent",
        "max_delinquency_level","num_deliq_6mts","num_deliq_12mts",
        "num_times_30p_dpd","num_times_60p_dpd","tot_enq","CC_enq"]
print(cibil[cols].describe())"""
},

5: {
"title": "Data Dictionary — CIBIL (income, utilization, flags, score)",
"sql": """-- Explore income / utilization / flag / score columns
SELECT PROSPECTID,
       NETMONTHLYINCOME, Time_With_Curr_Empr,
       CC_utilization, PL_utilization,
       CC_Flag, PL_Flag, HL_Flag, GL_Flag,
       Credit_Score, Approved_Flag
FROM cibil_data
LIMIT 20;""",
"python": """cols = ["NETMONTHLYINCOME","Time_With_Curr_Empr","CC_utilization",
        "PL_utilization","CC_Flag","PL_Flag","HL_Flag","GL_Flag",
        "Credit_Score","Approved_Flag"]
print(cibil[cols].describe(include="all"))
print(cibil["Approved_Flag"].value_counts())   # P1 = best ... """
},

6: {
"title": "Data Dictionary — Internal Bank (trade lines)",
"sql": """-- Trade line columns from internal bank data
SELECT PROSPECTID,
       Total_TL, Tot_Closed_TL, Tot_Active_TL,
       Total_TL_opened_L6M, Tot_TL_closed_L6M,
       pct_tl_open_L6M, pct_tl_closed_L6M,
       Tot_Missed_Pmnt, Auto_TL, CC_TL
FROM bank_data
LIMIT 20;""",
"python": """cols = ["Total_TL","Tot_Closed_TL","Tot_Active_TL",
        "Total_TL_opened_L6M","Tot_TL_closed_L6M",
        "Tot_Missed_Pmnt","Auto_TL","CC_TL"]
print(bank[cols].describe())"""
},

7: {
"title": "Tools To Be Used (SQL, Power BI, Python, Excel)",
"sql": """-- SQL is used to store data, audit, clean and do EDA
-- Example: confirm both tables are loaded
SHOW TABLES;
SELECT 'cibil_data' AS tbl, COUNT(*) AS rows_cnt FROM cibil_data
UNION ALL
SELECT 'bank_data', COUNT(*) FROM bank_data;""",
"python": """# Python is used for descriptive, diagnostic and predictive analysis
import pandas as pd, numpy as np
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.linear_model import LogisticRegression   # predictive part

print("Toolkit ready")"""
},

8: {
"title": "EDA — NULL verification, duplicates, -99999 placeholders",
"sql": """-- 1) NULL value verification (External CIBIL)
SELECT COUNT(*) AS null_income
FROM cibil_data WHERE NETMONTHLYINCOME IS NULL OR NETMONTHLYINCOME = 0;  -- 46 records

-- 2) -99999 used as a placeholder for missing data
SELECT COUNT(*) AS placeholder_rows
FROM cibil_data
WHERE time_since_recent_payment = -99999
   OR time_since_first_delinquency = -99999;

-- 3) Duplicate check at PROSPECTID level
SELECT PROSPECTID, COUNT(*) AS cnt
FROM cibil_data
GROUP BY PROSPECTID
HAVING COUNT(*) > 1;          -- expect: no rows

-- 4) Internal bank data — negative value check
SELECT COUNT(*) FROM bank_data WHERE Total_TL < 0;   -- expect 0""",
"python": """# EDA — data audit
print("Total NULLs (CIBIL):", cibil.isnull().sum().sum())          # 4,291
print("Placeholder -99999 :", (cibil == -99999).sum().sum())

print("Duplicates:", cibil["PROSPECTID"].duplicated().sum())        # 0
print("Bank NULLs:", bank.isnull().sum().sum())                     # 0

# Zero / NULL income records
bad_income = cibil[(cibil["NETMONTHLYINCOME"].isnull()) |
                   (cibil["NETMONTHLYINCOME"] == 0)]
print("Zero/NULL income records:", len(bad_income))                 # 46

# Age outlier check
sns.boxplot(x=cibil["Age"]); plt.title("Age outlier check"); plt.show()"""
},

9: {
"title": "Data Cleaning 1-3 — PK integrity, -99999 removal, outliers",
"sql": """-- 1. Primary key integrity : remove duplicates keeping one row
DELETE c1 FROM cibil_data c1
JOIN cibil_data c2
  ON c1.PROSPECTID = c2.PROSPECTID AND c1.id > c2.id;

-- 2. Invalid placeholder handling : remove -99999 rows
DELETE FROM cibil_data
WHERE time_since_recent_payment   = -99999
   OR time_since_first_delinquency = -99999;

-- 3. Outlier treatment example : cap Age outlier
UPDATE cibil_data
SET Age = (SELECT AVG(Age) FROM (SELECT Age FROM cibil_data
           WHERE Age BETWEEN 18 AND 80) t)
WHERE Age NOT BETWEEN 18 AND 80;""",
"python": """# 1. PK integrity
cibil = cibil.drop_duplicates(subset="PROSPECTID")

# 2. Replace -99999 placeholders with NaN then drop/impute
cibil = cibil.replace(-99999, np.nan)
cibil = cibil.dropna(thresh=int(0.7*cibil.shape[1]))   # drop very empty rows

# 3. Outlier treatment with IQR capping
def cap_iqr(s):
    q1, q3 = s.quantile([.25, .75]); iqr = q3 - q1
    return s.clip(q1 - 1.5*iqr, q3 + 1.5*iqr)
cibil["Age"] = cap_iqr(cibil["Age"])"""
},

10: {
"title": "Data Cleaning 4-6 — data types, column merge, negatives",
"sql": """-- 4. Data type consistency
ALTER TABLE cibil_data MODIFY NETMONTHLYINCOME DECIMAL(12,2);
ALTER TABLE cibil_data MODIFY Credit_Score INT;

-- 5. Column optimization : merged delinquency feature
ALTER TABLE cibil_data ADD COLUMN total_recent_deliq INT;
UPDATE cibil_data
SET total_recent_deliq = num_deliq_6mts + num_deliq_6_12mts;

-- 6. Negative value validation in financial fields
UPDATE cibil_data SET NETMONTHLYINCOME = NULL
WHERE NETMONTHLYINCOME < 0;""",
"python": """# 4. Data type consistency
num_cols = cibil.select_dtypes("object").columns
for c in ["NETMONTHLYINCOME", "Credit_Score"]:
    cibil[c] = pd.to_numeric(cibil[c], errors="coerce")

# 5. Column optimization — merged feature
cibil["total_recent_deliq"] = cibil["num_deliq_6mts"] + cibil["num_deliq_6_12mts"]

# 6. Negative value validation
fin_cols = ["NETMONTHLYINCOME"]
for c in fin_cols:
    cibil.loc[cibil[c] < 0, c] = np.nan"""
},

11: {
"title": "Key Risk Analysis in SQL 1-4 — unified dataset, risk segments",
"sql": """-- 1. Unified Risk Dataset (internal + external)
CREATE TABLE unified_risk AS
SELECT b.*, c.Credit_Score, c.tot_enq, c.num_times_delinquent,
       c.NETMONTHLYINCOME, c.Approved_Flag
FROM bank_data b
JOIN cibil_data c ON b.PROSPECTID = c.PROSPECTID;

-- 2. Enquiries vs Delinquency vs Active Loans
SELECT num_times_delinquent,
       AVG(tot_enq)       AS avg_enquiries,
       AVG(Tot_Active_TL) AS avg_active_loans
FROM unified_risk
GROUP BY num_times_delinquent
ORDER BY num_times_delinquent;

-- 3. Risk Classification Distribution
SELECT CASE
         WHEN Credit_Score >= 750 THEN 'Low Risk'
         WHEN Credit_Score >= 650 THEN 'Medium Risk'
         ELSE 'High Risk'
       END AS risk_category,
       COUNT(*) AS customers
FROM unified_risk
GROUP BY risk_category;

-- 4. Enquiries vs Risk Behaviour
SELECT CASE
         WHEN Credit_Score >= 750 THEN 'Low Risk'
         WHEN Credit_Score >= 650 THEN 'Medium Risk'
         ELSE 'High Risk'
       END AS risk_category,
       AVG(tot_enq) AS avg_enquiries
FROM unified_risk
GROUP BY risk_category;""",
"python": """# Same analysis in pandas
unified = bank.merge(cibil[["PROSPECTID","Credit_Score","tot_enq",
                            "num_times_delinquent","NETMONTHLYINCOME",
                            "Approved_Flag"]], on="PROSPECTID")

unified["risk_category"] = pd.cut(unified["Credit_Score"],
        bins=[0,650,750,900], labels=["High Risk","Medium Risk","Low Risk"])

print(unified["risk_category"].value_counts())
print(unified.groupby("risk_category")[["tot_enq","Tot_Active_TL"]].mean())"""
},

12: {
"title": "Key Risk Analysis in SQL 5-8 — delayed payments, employment, income",
"sql": """-- 5. Delayed payments in last 6 months (>2 flagged)
SELECT PROSPECTID, num_deliq_6mts
FROM cibil_data
WHERE num_deliq_6mts > 2;

-- 6. Employment stability vs approval
SELECT Approved_Flag, AVG(Time_With_Curr_Empr) AS avg_months_employed
FROM cibil_data
GROUP BY Approved_Flag;

-- 7. Unstable income & delinquency (1,198 of 1,414)
SELECT COUNT(*) AS unstable_income_customers,
       SUM(CASE WHEN num_times_delinquent > 0 THEN 1 ELSE 0 END) AS delinquent
FROM cibil_data
WHERE NETMONTHLYINCOME < 15000;

-- 8. Unsecured exposure risk
SELECT PROSPECTID, max_unsec_exposure_inPct
FROM cibil_data
WHERE max_unsec_exposure_inPct > 80
ORDER BY max_unsec_exposure_inPct DESC;""",
"python": """# 5. Flag customers with >2 delayed payments in 6 months
flagged = cibil[cibil["num_deliq_6mts"] > 2]
print("Flagged customers:", len(flagged))

# 6. Employment stability vs approval
print(cibil.groupby("Approved_Flag")["Time_With_Curr_Empr"].mean())

# 7. Unstable income vs delinquency
unstable = cibil[cibil["NETMONTHLYINCOME"] < 15000]
delinq   = unstable[unstable["num_times_delinquent"] > 0]
print(f"Unstable income: {len(unstable)} , delinquent: {len(delinq)}")

# 8. High unsecured exposure
high_unsec = cibil[cibil["max_unsec_exposure_inPct"] > 80]
print("High unsecured exposure customers:", len(high_unsec))"""
},

13: {
"title": "Power BI Dashboard Layout (section divider)",
"sql": """-- Base extract that feeds all Power BI dashboards
SELECT b.*, c.Credit_Score, c.tot_enq, c.num_times_delinquent,
       c.max_delinquency_level, c.Approved_Flag, c.Age,
       c.NETMONTHLYINCOME, c.CC_utilization, c.PL_utilization
FROM bank_data b
JOIN cibil_data c ON b.PROSPECTID = c.PROSPECTID;""",
"python": """# Export the unified dataset for Power BI
unified.to_csv("powerbi_loan_dataset.csv", index=False)
print("Exported", unified.shape, "→ powerbi_loan_dataset.csv")"""
},

14: {
"title": "Dashboard 1 (visual slide)",
"sql": """-- Queries behind Dashboard-1 visuals are on slide 15
SELECT 'See slide 15 for Dashboard-1 chart queries' AS note;""",
"python": """# Dashboard-1 charts are reproduced in Python on slide 15
print('See slide 15')"""
},

15: {
"title": "Dashboard 1 Explanation — delinquency bucket charts",
"sql": """-- Pie : customers in max delinquency bucket (~70.58% low risk)
SELECT CASE WHEN max_delinquency_level = 0 THEN 'Low Risk'
            WHEN max_delinquency_level <= 2 THEN 'Medium Risk'
            ELSE 'High Risk' END AS deliq_bucket,
       COUNT(*) AS customers,
       ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM cibil_data),2) AS pct
FROM cibil_data GROUP BY deliq_bucket;

-- Bar : customers by num_times_delinquent bucket
SELECT CASE WHEN num_times_delinquent = 0 THEN '0'
            WHEN num_times_delinquent BETWEEN 1 AND 3 THEN '1-3'
            ELSE '4+' END AS deliq_times_bucket,
       COUNT(*) AS customers
FROM cibil_data GROUP BY deliq_times_bucket;

-- Treemap : average enquiry by delinquency bucket
SELECT CASE WHEN max_delinquency_level = 0 THEN 'Low'
            WHEN max_delinquency_level <= 2 THEN 'Medium'
            ELSE 'High' END AS bucket,
       AVG(tot_enq) AS avg_enquiry
FROM cibil_data GROUP BY bucket;

-- Avg active TL by bucket (High Risk ~3.02)
SELECT CASE WHEN c.max_delinquency_level = 0 THEN 'Low'
            WHEN c.max_delinquency_level <= 2 THEN 'Medium'
            ELSE 'High' END AS bucket,
       AVG(b.Tot_Active_TL) AS avg_active_tl
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
GROUP BY bucket;""",
"python": """import matplotlib.pyplot as plt

unified["deliq_bucket"] = pd.cut(unified["max_delinquency_level"],
        bins=[-1,0,2,99], labels=["Low Risk","Medium Risk","High Risk"])

fig, ax = plt.subplots(2, 2, figsize=(12,9))

# Pie — customers per delinquency bucket
unified["deliq_bucket"].value_counts().plot.pie(autopct="%.2f%%", ax=ax[0,0])
ax[0,0].set_title("Customers in Max Delinquency Bucket")

# Bar — number of times delinquent
unified["num_times_delinquent"].clip(0,5).value_counts().sort_index()\\
       .plot.bar(ax=ax[0,1], title="Customers by Times Delinquent")

# Avg enquiry per bucket
unified.groupby("deliq_bucket")["tot_enq"].mean()\\
       .plot.bar(ax=ax[1,0], title="Avg Enquiry by Bucket")

# Avg active TL per bucket
unified.groupby("deliq_bucket")["Tot_Active_TL"].mean()\\
       .plot.bar(ax=ax[1,1], title="Avg Active TL by Bucket")
plt.tight_layout(); plt.show()"""
},

16: {
"title": "Dashboard 2 (visual slide)",
"sql": """SELECT 'See slide 17 for Dashboard-2 chart queries' AS note;""",
"python": """print('See slide 17')"""
},

17: {
"title": "Dashboard 2 Explanation — customer asset category",
"sql": """-- Asset category derived from STD / SUB / DBT / LSS counts
-- Bar : total customers by asset category (~31K 'No Loans')
SELECT CASE WHEN num_std > 0 THEN 'STD'
            WHEN num_sub > 0 THEN 'SUB'
            WHEN num_dbt > 0 THEN 'DBT'
            WHEN num_lss > 0 THEN 'LSS'
            ELSE 'No Loans' END AS asset_category,
       COUNT(*) AS total_customers
FROM cibil_data GROUP BY asset_category;

-- Missed payments by asset category (STD highest ~15K)
SELECT CASE WHEN c.num_std > 0 THEN 'STD'
            WHEN c.num_sub > 0 THEN 'SUB'
            WHEN c.num_dbt > 0 THEN 'DBT'
            WHEN c.num_lss > 0 THEN 'LSS'
            ELSE 'No Loans' END AS asset_category,
       SUM(b.Tot_Missed_Pmnt) AS total_missed,
       SUM(b.Tot_Active_TL)   AS active_tl,
       SUM(b.Tot_Closed_TL)   AS closed_tl,
       AVG(c.Credit_Score)    AS avg_credit_score
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
GROUP BY asset_category;""",
"python": """def asset_cat(r):
    if r["num_std"] > 0: return "STD"
    if r["num_sub"] > 0: return "SUB"
    if r["num_dbt"] > 0: return "DBT"
    if r["num_lss"] > 0: return "LSS"
    return "No Loans"

merged = cibil.merge(bank, on="PROSPECTID")
merged["asset_category"] = merged.apply(asset_cat, axis=1)

summary = merged.groupby("asset_category").agg(
    customers     = ("PROSPECTID","count"),
    missed_pmnts  = ("Tot_Missed_Pmnt","sum"),
    active_tl     = ("Tot_Active_TL","sum"),
    closed_tl     = ("Tot_Closed_TL","sum"),
    avg_score     = ("Credit_Score","mean"))
print(summary)
summary["customers"].plot.bar(title="Customers by Asset Category"); plt.show()"""
},

18: {
"title": "Dashboard 3 (visual slide)",
"sql": """SELECT 'See slide 19 for Dashboard-3 chart queries' AS note;""",
"python": """print('See slide 19')"""
},

19: {
"title": "Dashboard 3 Explanation — demographics (age, marital, gender, education)",
"sql": """-- Loans by age category (Mature highest ~314K)
SELECT CASE WHEN Age < 30 THEN 'Young'
            WHEN Age < 50 THEN 'Mature'
            ELSE 'Senior' END AS age_category,
       SUM(Total_TL) AS total_loans
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
GROUP BY age_category;

-- Loans by marital status (Married ~84.35%)
SELECT MARITALSTATUS, SUM(b.Total_TL) AS total_loans
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
GROUP BY MARITALSTATUS;

-- Loans by gender (Male ~86.7%)
SELECT GENDER, SUM(b.Total_TL) AS total_loans
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
GROUP BY GENDER;

-- Loans by education (Graduates highest)
SELECT EDUCATION, SUM(b.Total_TL) AS total_loans
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
GROUP BY EDUCATION ORDER BY total_loans DESC;

-- Secured vs unsecured TL by age category
SELECT CASE WHEN Age < 30 THEN 'Young'
            WHEN Age < 50 THEN 'Mature'
            ELSE 'Senior' END AS age_category,
       SUM(Secured_TL) AS secured, SUM(Unsecured_TL) AS unsecured
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
GROUP BY age_category;""",
"python": """m = merged.copy()
m["age_category"] = pd.cut(m["Age"], [0,30,50,99],
                           labels=["Young","Mature","Senior"])

fig, ax = plt.subplots(2,2, figsize=(12,9))
m.groupby("age_category")["Total_TL"].sum().plot.bar(ax=ax[0,0], title="Loans by Age")
m.groupby("MARITALSTATUS")["Total_TL"].sum().plot.pie(autopct="%.2f%%",
                                  ax=ax[0,1], title="Loans by Marital Status")
m.groupby("GENDER")["Total_TL"].sum().plot.pie(autopct="%.1f%%",
                                  ax=ax[1,0], title="Loans by Gender")
m.groupby("EDUCATION")["Total_TL"].sum().sort_values().plot.barh(
                                  ax=ax[1,1], title="Loans by Education")
plt.tight_layout(); plt.show()"""
},

20: {
"title": "Dashboard 4 (visual slide)",
"sql": """SELECT 'See slide 21 for Dashboard-4 chart queries' AS note;""",
"python": """print('See slide 21')"""
},

21: {
"title": "Dashboard 4 Explanation — flags, enquiries, utilization",
"sql": """-- Secured vs unsecured TL by flag type
SELECT 'CC' AS flag_type,
       SUM(CASE WHEN CC_Flag=1 THEN b.Secured_TL  ELSE 0 END) AS secured,
       SUM(CASE WHEN CC_Flag=1 THEN b.Unsecured_TL ELSE 0 END) AS unsecured
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
UNION ALL
SELECT 'PL', SUM(CASE WHEN PL_Flag=1 THEN b.Secured_TL ELSE 0 END),
             SUM(CASE WHEN PL_Flag=1 THEN b.Unsecured_TL ELSE 0 END)
FROM cibil_data c JOIN bank_data b USING (PROSPECTID);

-- Education-wise enquiry + credit score (Graduates ~91K enquiries)
SELECT EDUCATION, SUM(tot_enq) AS total_enquiries,
       AVG(Credit_Score) AS avg_score
FROM cibil_data GROUP BY EDUCATION;

-- % PL enquiries (L6m of L12m) by age category
SELECT CASE WHEN Age < 30 THEN 'Young' WHEN Age < 50 THEN 'Mature'
            ELSE 'Senior' END AS age_category,
       AVG(pct_PL_enq_L6m_of_L12m) AS avg_pct_pl_enq
FROM cibil_data GROUP BY age_category;

-- Avg CC utilization by age category
SELECT CASE WHEN Age < 30 THEN 'Young' WHEN Age < 50 THEN 'Mature'
            ELSE 'Senior' END AS age_category,
       AVG(CC_utilization) AS avg_cc_util
FROM cibil_data GROUP BY age_category;""",
"python": """m["age_category"] = pd.cut(m["Age"], [0,30,50,99],
                           labels=["Young","Mature","Senior"])

# Education-wise enquiries & score
print(m.groupby("EDUCATION").agg(total_enq=("tot_enq","sum"),
                                 avg_score=("Credit_Score","mean")))

# PL enquiry share & CC utilization by age
print(m.groupby("age_category")[["pct_PL_enq_L6m_of_L12m",
                                 "CC_utilization"]].mean())

m.groupby("age_category")["CC_utilization"].mean().plot.pie(
    autopct="%.1f%%", title="Avg CC Utilization by Age"); plt.show()"""
},

22: {
"title": "Dashboard 5 (visual slide)",
"sql": """SELECT 'See slide 23 for Dashboard-5 chart queries' AS note;""",
"python": """print('See slide 23')"""
},

23: {
"title": "Dashboard 5 Explanation — utilization categories",
"sql": """-- Customers by CC utilization category (Low ~49K)
SELECT CASE WHEN CC_utilization < 0.3 THEN 'Low'
            WHEN CC_utilization < 0.7 THEN 'Medium'
            ELSE 'High' END AS cc_util_category,
       COUNT(*) AS customers
FROM cibil_data GROUP BY cc_util_category;

-- Customers by PL utilization category (Low ~45K)
SELECT CASE WHEN PL_utilization < 0.3 THEN 'Low'
            WHEN PL_utilization < 0.7 THEN 'Medium'
            ELSE 'High' END AS pl_util_category,
       COUNT(*) AS customers
FROM cibil_data GROUP BY pl_util_category;

-- Avg age by PL utilization category (Medium ~36.5 yrs)
SELECT CASE WHEN PL_utilization < 0.3 THEN 'Low'
            WHEN PL_utilization < 0.7 THEN 'Medium'
            ELSE 'High' END AS pl_util_category,
       AVG(Age) AS avg_age
FROM cibil_data GROUP BY pl_util_category;""",
"python": """def util_cat(x):
    if x < 0.3: return "Low"
    if x < 0.7: return "Medium"
    return "High"

m["cc_util_cat"] = m["CC_utilization"].apply(util_cat)
m["pl_util_cat"] = m["PL_utilization"].apply(util_cat)

print(m["cc_util_cat"].value_counts())
print(m["pl_util_cat"].value_counts())
print(m.groupby("pl_util_cat")["Age"].mean())   # Medium ≈ 36.5

m["cc_util_cat"].value_counts().plot.bar(
    title="Customers by CC Utilization Category"); plt.show()"""
},

24: {
"title": "Python Analysis 1-2 — unsecured exposure & high DPD",
"sql": """-- Support queries for the Python analysis
SELECT PROSPECTID, max_unsec_exposure_inPct
FROM cibil_data WHERE max_unsec_exposure_inPct > 80;

SELECT PROSPECTID, num_times_30p_dpd, num_times_60p_dpd
FROM cibil_data
WHERE num_times_30p_dpd > 3 OR num_times_60p_dpd > 2;""",
"python": """# 1. Customers with high unsecured exposure
high_unsec = cibil[cibil["max_unsec_exposure_inPct"] > 80]
print(f"High unsecured exposure: {len(high_unsec)} customers")
sns.histplot(cibil["max_unsec_exposure_inPct"], bins=30)
plt.title("Unsecured Exposure %"); plt.show()

# 2. High DPD (days-past-due) customers
high_dpd = cibil[(cibil["num_times_30p_dpd"] > 3) |
                 (cibil["num_times_60p_dpd"] > 2)]
print(f"High DPD risk customers: {len(high_dpd)}")
print(high_dpd[["num_times_30p_dpd","num_times_60p_dpd",
                "Approved_Flag"]].head())"""
},

25: {
"title": "Python Analysis 3-5 — income stability, employment, approvals",
"sql": """-- Stable vs unstable income approval comparison
SELECT CASE WHEN NETMONTHLYINCOME >= 15000 THEN 'Stable' ELSE 'Unstable' END AS income_type,
       Approved_Flag, COUNT(*) AS customers
FROM cibil_data
GROUP BY income_type, Approved_Flag;

-- Employment duration vs approval
SELECT Approved_Flag, AVG(Time_With_Curr_Empr) AS avg_tenure_months
FROM cibil_data GROUP BY Approved_Flag;""",
"python": """# 3. Stable vs unstable income behaviour
cibil["income_type"] = np.where(cibil["NETMONTHLYINCOME"] >= 15000,
                                "Stable", "Unstable")
print(pd.crosstab(cibil["income_type"], cibil["Approved_Flag"],
                  normalize="index").round(3))

# 4. Employment duration vs approval flag
sns.boxplot(data=cibil, x="Approved_Flag", y="Time_With_Curr_Empr")
plt.title("Employment Duration vs Approval"); plt.show()"""
},

26: {
"title": "Python Analysis 6-7 — good customers & approval dominance",
"sql": """-- 6. Good customers : score > 750, low enquiries, low active loans
SELECT c.PROSPECTID, c.Credit_Score, c.tot_enq, b.Tot_Active_TL
FROM cibil_data c JOIN bank_data b USING (PROSPECTID)
WHERE c.Credit_Score > 750 AND c.tot_enq < 3 AND b.Tot_Active_TL < 2;

-- 7. Approval flag dominance by risk
SELECT CASE WHEN Credit_Score >= 750 THEN 'Low Risk'
            WHEN Credit_Score >= 650 THEN 'Medium Risk'
            ELSE 'High Risk' END AS risk,
       Approved_Flag, COUNT(*) AS cnt
FROM cibil_data GROUP BY risk, Approved_Flag;""",
"python": """# 6. Good customer segment
good = unified[(unified["Credit_Score"] > 750) &
               (unified["tot_enq"] < 3) &
               (unified["Tot_Active_TL"] < 2)]
print(f"Good customers (fast-track): {len(good)}")

# 7. Approval dominance — are risky profiles still approved?
ct = pd.crosstab(unified["risk_category"], unified["Approved_Flag"],
                 normalize="index")
print(ct.round(3))
ct.plot.bar(stacked=True, title="Approval Flag by Risk Category")
plt.show()"""
},

27: {
"title": "Python Analysis 8-10 — risk distribution & correlation",
"sql": """-- 8. Risk classification distribution
SELECT CASE WHEN Credit_Score >= 750 THEN 'Low'
            WHEN Credit_Score >= 650 THEN 'Medium'
            ELSE 'High' END AS risk, COUNT(*) AS customers
FROM cibil_data GROUP BY risk;

-- 9. Correlation drivers — pull data for Python
SELECT tot_enq, num_times_delinquent, Tot_Active_TL, Credit_Score
FROM cibil_data c JOIN bank_data b USING (PROSPECTID);""",
"python": """# 8. Risk distribution
unified["risk_category"].value_counts().plot.pie(autopct="%.1f%%",
        title="Risk Classification Distribution"); plt.show()

# 9. Correlation between enquiries, delinquency, active loans
corr = unified[["tot_enq","num_times_delinquent",
                "Tot_Active_TL","Credit_Score"]].corr()
sns.heatmap(corr, annot=True, cmap="RdYlGn_r")
plt.title("Correlation Matrix"); plt.show()

# 10. Credit score vs active loans vs approval
sns.scatterplot(data=unified, x="Credit_Score", y="Tot_Active_TL",
                hue="Approved_Flag", alpha=.4)
plt.title("Score vs Active Loans vs Approval"); plt.show()"""
},

28: {
"title": "Logistic Regression 1 — feature importance",
"sql": """-- Build the model training extract
SELECT c.Credit_Score, c.num_times_delinquent, c.NETMONTHLYINCOME,
       c.Time_With_Curr_Empr, c.CC_utilization, c.tot_enq,
       b.Tot_Missed_Pmnt, b.Tot_Active_TL,
       CASE WHEN c.Approved_Flag IN ('P1','P2') THEN 1 ELSE 0 END AS approved
FROM cibil_data c JOIN bank_data b USING (PROSPECTID);""",
"python": """from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

features = ["Credit_Score","num_times_delinquent","NETMONTHLYINCOME",
            "Time_With_Curr_Empr","CC_utilization","tot_enq",
            "Tot_Missed_Pmnt","Tot_Active_TL"]
df = unified.dropna(subset=features).copy()
df["approved"] = df["Approved_Flag"].isin(["P1","P2"]).astype(int)

X_tr, X_te, y_tr, y_te = train_test_split(df[features], df["approved"],
                                          test_size=.2, random_state=42)
sc = StandardScaler(); X_tr_s = sc.fit_transform(X_tr); X_te_s = sc.transform(X_te)

model = LogisticRegression(max_iter=1000).fit(X_tr_s, y_tr)

# Feature importance from coefficients
imp = pd.Series(model.coef_[0], index=features).sort_values()
imp.plot.barh(title="Feature Importance (Logistic Coefficients)")
plt.show()
# Negative drivers: delinquency, missed payments, high utilization
# Positive drivers: stable income, longer employment, healthy score"""
},

29: {
"title": "Logistic Regression 2 — business impact / model evaluation",
"sql": """-- Validate model value : approval quality by risk segment
SELECT CASE WHEN Credit_Score >= 750 THEN 'Low'
            WHEN Credit_Score >= 650 THEN 'Medium'
            ELSE 'High' END AS risk,
       AVG(CASE WHEN Approved_Flag IN ('P1','P2') THEN 1.0 ELSE 0 END) AS approval_rate
FROM cibil_data GROUP BY risk;""",
"python": """from sklearn.metrics import (accuracy_score, roc_auc_score,
                             classification_report, confusion_matrix)

pred  = model.predict(X_te_s)
proba = model.predict_proba(X_te_s)[:,1]

print("Accuracy :", round(accuracy_score(y_te, pred), 3))
print("ROC-AUC  :", round(roc_auc_score(y_te, proba), 3))
print(classification_report(y_te, pred))

sns.heatmap(confusion_matrix(y_te, pred), annot=True, fmt="d", cmap="Blues")
plt.title("Confusion Matrix — Loan Approval Model"); plt.show()
# Business impact: reduces NPA risk, automates screening,
# segments customers low/medium/high, improves profitability"""
},

30: {
"title": "Logistic Regression 3 — threshold 0.7 & conclusion",
"sql": """-- Simulate threshold logic in SQL using model scores stored back
SELECT PROSPECTID, approval_probability,
       CASE WHEN approval_probability > 0.7 THEN 'APPROVE'
            ELSE 'REJECT' END AS decision
FROM model_scores;""",
"python": """# Threshold logic : probability > 0.7 → Approve
THRESHOLD = 0.7
decision = np.where(proba > THRESHOLD, "APPROVE", "REJECT")

results = X_te.copy()
results["probability"] = proba.round(3)
results["decision"]    = decision
print(results.head(10))
print(pd.Series(decision).value_counts())

# Why 0.7? A stricter threshold reduces risky approvals —
# fewer false approvals at the cost of some missed good customers."""
},

31: {
"title": "Smart Loan Approval App (Streamlit)",
"sql": """-- Table the app reads/writes loan decisions to
CREATE TABLE loan_decisions (
  PROSPECTID   BIGINT,
  probability  DECIMAL(5,3),
  decision     VARCHAR(10),
  decided_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);""",
"python": """# smart_loan_app.py — Streamlit app from the slide
import streamlit as st, joblib, numpy as np

model  = joblib.load("loan_model.pkl")
scaler = joblib.load("scaler.pkl")

st.title("🏦 Smart Loan Approval App")
tab1, tab2 = st.tabs(["Loan Decision", "Power BI Dashboards"])

with tab1:
    score  = st.number_input("Credit Score", 300, 900, 700)
    deliq  = st.number_input("Times Delinquent", 0, 50, 0)
    income = st.number_input("Net Monthly Income", 0, 500000, 30000)
    tenure = st.number_input("Months with Employer", 0, 480, 24)
    util   = st.slider("CC Utilization", 0.0, 1.0, 0.3)
    enq    = st.number_input("Total Enquiries", 0, 50, 2)
    missed = st.number_input("Missed Payments", 0, 50, 0)
    active = st.number_input("Active Trade Lines", 0, 30, 1)

    if st.button("Predict"):
        X = scaler.transform([[score,deliq,income,tenure,util,enq,missed,active]])
        p = model.predict_proba(X)[0,1]
        st.metric("Approval Probability", f"{p:.1%}")
        st.success("✅ APPROVE") if p > 0.7 else st.error("❌ REJECT")

with tab2:
    st.markdown("[Open Power BI Dashboard](https://app.powerbi.com/...)")"""
},

32: {
"title": "Thank You",
"sql": """-- End of project
SELECT 'Thank You! — Loan Risk Analysis complete' AS message;""",
"python": """print("Thank You! — Loan Risk Analysis complete 🎉")"""
},
}

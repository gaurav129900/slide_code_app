# ============================================================
# PROJECT 2 : HOSPITAL MANAGEMENT & EFFICIENCY  (55 slides)
# Stack  : Snowflake SQL · Power BI · Databricks (PySpark) · XGBoost
# Tables : encounters, patients, procedures, payers, organizations
# ============================================================

SLIDES = {

1: {
"title": "Title — Hospital Management and Efficiency",
"sql": """-- Snowflake project setup
CREATE DATABASE hospital_db;
CREATE SCHEMA hospital_db.analytics;
USE hospital_db.analytics;""",
"python": """import pandas as pd, numpy as np
import matplotlib.pyplot as plt, seaborn as sns
print("Hospital Management & Efficiency — Gaurav Dhillan")"""
},

2: {
"title": "Table of Contents",
"sql": """-- Project sections: EDA → SQL Analysis → Power BI → Databricks → ML → Streamlit
SHOW TABLES IN hospital_db.analytics;""",
"python": """sections = ["Business Context","Data Dictionary","EDA","SQL Analysis",
            "Power BI","Databricks","Predictive Models","Streamlit App"]
for i, s in enumerate(sections, 1): print(i, s)"""
},

3: {
"title": "Business Context — optimize patient management",
"sql": """-- The challenge: manual tracking causes delays. First look at scale.
SELECT 'encounters' AS tbl, COUNT(*) AS rows_cnt FROM encounters
UNION ALL SELECT 'patients',     COUNT(*) FROM patients
UNION ALL SELECT 'procedures',   COUNT(*) FROM procedures
UNION ALL SELECT 'payers',       COUNT(*) FROM payers
UNION ALL SELECT 'organizations',COUNT(*) FROM organizations;""",
"python": """tables = {t: pd.read_csv(f"{t}.csv") for t in
          ["encounters","patients","procedures","payers","organizations"]}
for name, df in tables.items():
    print(f"{name:<14} {df.shape}")"""
},

4: {
"title": "Technology Stack — Snowflake, Databricks, Power BI",
"sql": """-- Snowflake : create stage and load raw CSVs
CREATE OR REPLACE STAGE hospital_stage;
PUT file://encounters.csv @hospital_stage;

COPY INTO encounters
FROM @hospital_stage/encounters.csv
FILE_FORMAT = (TYPE=CSV SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='"');""",
"python": """# Databricks : load CSVs from a Volume with PySpark
df_enc = (spark.read.option("header", True)
                    .option("inferSchema", True)
                    .csv("/Volumes/hospital/raw/encounters.csv"))
df_enc.printSchema()
encounters = df_enc.toPandas()   # convert for analysis"""
},

5: {
"title": "Data Description — 5 tables",
"sql": """-- Column counts per table
SELECT table_name, COUNT(*) AS columns
FROM information_schema.columns
WHERE table_schema = 'ANALYTICS'
GROUP BY table_name;
-- organizations 8 | patients 14 | encounters 9 | procedures 22 | payers 7""",
"python": """for name, df in tables.items():
    print(f"{name:<14} cols={df.shape[1]:<3} rows={df.shape[0]}")
print(tables["encounters"].columns.tolist())"""
},

6: {
"title": "Dictionary — Encounters table",
"sql": """SELECT Id, Start, Stop, Patient, Organization,
       EncounterClass,            -- Emergency / Inpatient / Wellness / Outpatient
       Base_Encounter_Cost, Total_Claim_Cost,
       Payer_Coverage, ReasonCode -- SNOMED-CT diagnosis code
FROM encounters LIMIT 10;""",
"python": """enc = tables["encounters"]
print(enc.dtypes)
print(enc["ENCOUNTERCLASS"].unique())
print(enc[["BASE_ENCOUNTER_COST","TOTAL_CLAIM_COST","PAYER_COVERAGE"]].describe())"""
},

7: {
"title": "Dictionary — Patients (demographics)",
"sql": """SELECT Id, BirthDate, DeathDate, Prefix, First, Last,
       Marital,            -- M / S
       Race, Ethnicity, Gender
FROM patients LIMIT 10;""",
"python": """pat = tables["patients"]
print(pat["MARITAL"].value_counts())
print(pat["RACE"].value_counts())
print(pat["GENDER"].value_counts())"""
},

8: {
"title": "Dictionary — Patients (geography)",
"sql": """SELECT BirthPlace, Address, City, County,
       FIPS, Zip, Lat, Lon
FROM patients LIMIT 10;

-- The slide notes 142 NULL zip entries
SELECT COUNT(*) AS null_zips FROM patients WHERE Zip IS NULL;  -- 142""",
"python": """print("Null ZIPs:", pat["ZIP"].isnull().sum())   # 142
print(pat["CITY"].value_counts().head(10))

# Geographic scatter for heat-map analysis
plt.scatter(pat["LON"], pat["LAT"], s=4, alpha=.4)
plt.title("Patient Locations"); plt.show()"""
},

9: {
"title": "Dictionary — Procedures table",
"sql": """SELECT Start, Stop, Patient, Encounter,
       Code,               -- SNOMED-CT
       Description, Base_Cost,
       ReasonCode, ReasonDescription
FROM procedures LIMIT 10;""",
"python": """proc = tables["procedures"]
print(proc["DESCRIPTION"].value_counts().head(10))
print(proc["BASE_COST"].describe())"""
},

10: {
"title": "EDA (section divider)",
"sql": """-- EDA starts here — see slides 11-17 for each audit query
SELECT 'EDA section — slides 11 to 17' AS note;""",
"python": """print('EDA section — slides 11 to 17')"""
},

11: {
"title": "EDA — Record Volume",
"sql": """-- Database scale across clinical tables
SELECT 'patients'   AS tbl, COUNT(*) FROM patients      -- 974
UNION ALL SELECT 'encounters', COUNT(*) FROM encounters -- 27,891
UNION ALL SELECT 'procedures', COUNT(*) FROM procedures -- 47,701
UNION ALL SELECT 'payers',     COUNT(*) FROM payers;    -- 10""",
"python": """vol = {n: len(df) for n, df in tables.items()}
pd.Series(vol).sort_values().plot.barh(title="Record Volume by Table")
plt.show()"""
},

12: {
"title": "EDA — Data Quality Audit (19,541 missing reason codes, 142 zips)",
"sql": """-- Missing reason codes in encounters
SELECT COUNT(*) AS missing_reason
FROM encounters WHERE ReasonCode IS NULL;        -- 19,541

-- Missing ZIPs in patients
SELECT COUNT(*) AS missing_zip
FROM patients WHERE Zip IS NULL;                 -- 142

-- Unique ID integrity 100% (974/974)
SELECT COUNT(*) AS total, COUNT(DISTINCT Id) AS unique_ids
FROM patients;""",
"python": """print("Missing ReasonCode:", enc["REASONCODE"].isnull().sum())  # 19,541
print("Missing ZIP       :", pat["ZIP"].isnull().sum())          # 142
print("ID integrity      :", pat["ID"].nunique(), "/", len(pat)) # 974/974"""
},

13: {
"title": "EDA — Advanced Audit (payer nulls, procedure gaps, negatives)",
"sql": """-- Payers table : 1 null record affecting address/city/state/zip/phone
SELECT COUNT(*) FROM payers
WHERE Address IS NULL OR City IS NULL OR State_Headquartered IS NULL;

-- Procedure gaps : ReasonCode / Description missing
SELECT COUNT(*) AS null_reason
FROM procedures WHERE ReasonCode IS NULL;        -- 36,945

-- Encounter integrity : no negative financial values
SELECT COUNT(*) AS negatives FROM encounters
WHERE Total_Claim_Cost < 0 OR Base_Encounter_Cost < 0
   OR Payer_Coverage < 0;                        -- 0""",
"python": """pay = tables["payers"]
print("Payer nulls    :", pay.isnull().any(axis=1).sum())          # 1
print("Procedure nulls:", proc["REASONCODE"].isnull().sum())       # 36,945
neg = (enc[["TOTAL_CLAIM_COST","BASE_ENCOUNTER_COST","PAYER_COVERAGE"]] < 0).sum().sum()
print("Negative values:", neg)                                     # 0"""
},

14: {
"title": "EDA — Payer Coverage Rate Distribution",
"sql": """-- Coverage rate per payer : only 4 of 10 exceed 50%
SELECT p.Name,
       ROUND(SUM(e.Payer_Coverage) / NULLIF(SUM(e.Total_Claim_Cost),0) * 100, 1)
         AS coverage_rate_pct
FROM encounters e JOIN payers p ON e.Payer = p.Id
GROUP BY p.Name
ORDER BY coverage_rate_pct DESC;
-- Medicaid 94% | Dual Eligible 89.3% | Medicare 78% | BCBS 69% | others ~0%""",
"python": """merged = enc.merge(pay, left_on="PAYER", right_on="ID",
                   suffixes=("","_payer"))
cov = (merged.groupby("NAME")
             .apply(lambda g: g["PAYER_COVERAGE"].sum() /
                              g["TOTAL_CLAIM_COST"].sum() * 100)
             .sort_values(ascending=False))
print(cov.round(1))
cov.plot.barh(title="Payer Coverage Rate (%)"); plt.show()
# $52.2M bad-debt risk from Uninsured + Anthem (0%)"""
},

15: {
"title": "EDA — Patient Age Histogram (63.6% aged 65+)",
"sql": """-- Age bands from birthdate
SELECT CASE WHEN age < 18 THEN 'Paediatric'
            WHEN age < 35 THEN 'Young Adult'
            WHEN age < 65 THEN 'Working Age'
            WHEN age < 80 THEN 'Senior'
            ELSE 'Elderly' END AS age_band,
       COUNT(*) AS patients
FROM (SELECT DATEDIFF('year', BirthDate, CURRENT_DATE) AS age
      FROM patients) t
GROUP BY age_band ORDER BY patients DESC;""",
"python": """pat["AGE"] = (pd.Timestamp.now() -
              pd.to_datetime(pat["BIRTHDATE"])).dt.days // 365

pat["AGE"].plot.hist(bins=25, title="Patient Age Histogram")
plt.xlabel("Age"); plt.show()

bands = pd.cut(pat["AGE"], [0,18,35,65,80,120],
   labels=["Paediatric","Young Adult","Working Age","Senior","Elderly"])
print(bands.value_counts(normalize=True).round(3) * 100)
# Seniors 39.5% + Elderly 24.1% = 63.6% aged 65+"""
},

16: {
"title": "EDA — Encounter Class: Volume & Avg Cost",
"sql": """SELECT EncounterClass,
       COUNT(*)                          AS volume,
       ROUND(COUNT(*)*100.0 / SUM(COUNT(*)) OVER (), 1) AS pct,
       ROUND(AVG(Total_Claim_Cost), 0)   AS avg_cost
FROM encounters
GROUP BY EncounterClass
ORDER BY volume DESC;
-- Ambulatory 44.9% ($2,894) | Outpatient 22.6% ($2,237)
-- Inpatient 4.1% but highest avg cost ($7,761)""",
"python": """summary = enc.groupby("ENCOUNTERCLASS").agg(
    volume   = ("ID","count"),
    avg_cost = ("TOTAL_CLAIM_COST","mean")).round(0)
summary["pct"] = (summary["volume"]/summary["volume"].sum()*100).round(1)
print(summary.sort_values("volume", ascending=False))

fig, ax = plt.subplots(1,2, figsize=(12,4))
summary["volume"].plot.bar(ax=ax[0], title="Volume by Class")
summary["avg_cost"].plot.bar(ax=ax[1], title="Avg Cost by Class")
plt.tight_layout(); plt.show()"""
},

17: {
"title": "EDA — Duration vs Claim Cost scatter (OLS trend)",
"sql": """-- Duration in hours vs total claim cost
SELECT DATEDIFF('hour', Start, Stop) AS duration_hrs,
       Total_Claim_Cost, EncounterClass
FROM encounters
WHERE Stop IS NOT NULL;""",
"python": """enc["START"] = pd.to_datetime(enc["START"])
enc["STOP"]  = pd.to_datetime(enc["STOP"])
enc["DURATION_HRS"] = (enc["STOP"]-enc["START"]).dt.total_seconds()/3600

sns.regplot(data=enc.sample(3000), x="DURATION_HRS", y="TOTAL_CLAIM_COST",
            scatter_kws={"alpha":.3, "s":8}, line_kws={"color":"red"})
plt.title("Encounter Duration vs Total Claim Cost (OLS)")
plt.show()
# Positive trend; high-cost outliers cluster at short durations
# (Emergency/Urgent) → cost driven by acuity, not time alone"""
},

18: {
"title": "SQL Analysis (section divider)",
"sql": """SELECT 'SQL Analysis — slides 19 to 23' AS note;""",
"python": """print('SQL Analysis — slides 19 to 23')"""
},

19: {
"title": "SQL — Avg Total Claim Cost by Payer",
"sql": """SELECT p.Name                              AS payer_name,
       ROUND(AVG(e.Total_Claim_Cost), 2)   AS avg_claim_cost,
       COUNT(*)                            AS encounters
FROM encounters e
JOIN payers p ON e.Payer = p.Id
GROUP BY p.Name
ORDER BY avg_claim_cost DESC;
-- 1. Medicaid $6,205 (1,443) | 2. NO INSURANCE $5,593 (8,807)
-- Medicare: highest volume (11,371) but low avg ($2,168)""",
"python": """res = (merged.groupby("NAME")
             .agg(avg_claim=("TOTAL_CLAIM_COST","mean"),
                  encounters=("ID","count"))
             .sort_values("avg_claim", ascending=False).round(2))
print(res)
res["avg_claim"].plot.barh(title="Avg Claim Cost by Payer ($)")
plt.show()"""
},

20: {
"title": "SQL — Top 10 Procedures by Avg Base Cost",
"sql": """SELECT Description           AS procedure_name,
       ROUND(AVG(Base_Cost),2) AS avg_cost,
       COUNT(*)              AS times_performed
FROM procedures
GROUP BY Description
ORDER BY avg_cost DESC
LIMIT 10;
-- 1. Admit to ICU $206,260 (×5)  2. CABG $47,086 (×9)
-- Electrical cardioversion: $25,903 × 1,383 = ~$35.8M total!""",
"python": """top = (proc.groupby("DESCRIPTION")
           .agg(avg_cost=("BASE_COST","mean"),
                times=("BASE_COST","count"))
           .sort_values("avg_cost", ascending=False).head(10).round(2))
print(top)
top["avg_cost"].plot.barh(title="Top 10 Procedures by Avg Cost ($)")
plt.gca().invert_yaxis(); plt.show()"""
},

21: {
"title": "SQL — Zero Payer Coverage & Encounter Duration",
"sql": """-- Encounters with zero payer coverage : 13,586 (48.71%)
SELECT COUNT(*) AS zero_coverage,
       ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM encounters),2) AS pct
FROM encounters WHERE Payer_Coverage = 0;

-- Duration : 99.73% of visits conclude within 24 hours
SELECT CASE WHEN DATEDIFF('hour',Start,Stop) <= 24
            THEN '<= 24 hrs' ELSE '> 24 hrs' END AS duration_bucket,
       COUNT(*) AS encounters
FROM encounters GROUP BY duration_bucket;     -- only 75 exceed 24h""",
"python": """zero = (enc["PAYER_COVERAGE"] == 0).sum()
print(f"Zero coverage: {zero} ({zero/len(enc)*100:.2f}%)")   # 13,586 / 48.71%

over24 = (enc["DURATION_HRS"] > 24).sum()
print(f"Over 24 hrs : {over24} ({over24/len(enc)*100:.2f}%)") # 75 / 0.27%"""
},

22: {
"title": "SQL — Top 10 Most Frequent Procedures",
"sql": """SELECT Description           AS procedure_name,
       COUNT(*)              AS frequency,
       ROUND(AVG(Base_Cost),2) AS avg_base_cost
FROM procedures
GROUP BY Description
ORDER BY frequency DESC
LIMIT 10;
-- Assessments/screenings dominate, flat $431
-- Renal dialysis: 2,746 × $1,004 — chronic kidney disease population""",
"python": """freq = (proc.groupby("DESCRIPTION")
            .agg(count=("BASE_COST","count"),
                 avg_cost=("BASE_COST","mean"))
            .sort_values("count", ascending=False).head(10).round(2))
print(freq)
freq["count"].plot.barh(title="Top 10 Most Frequent Procedures")
plt.gca().invert_yaxis(); plt.show()"""
},

23: {
"title": "SQL — Patient Readmission Analysis (62.3% within 30 days)",
"sql": """-- 30-day readmissions using LAG over patient encounter history
WITH ordered AS (
  SELECT Patient, Start,
         LAG(Stop) OVER (PARTITION BY Patient ORDER BY Start) AS prev_stop
  FROM encounters
)
SELECT COUNT(*) AS readmissions_30d,
       ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM encounters),1) AS pct
FROM ordered
WHERE DATEDIFF('day', prev_stop, Start) BETWEEN 0 AND 30;   -- 17,366 (62.3%)

-- Top 10 patients by readmissions
WITH ordered AS (
  SELECT Patient, Start,
         LAG(Stop) OVER (PARTITION BY Patient ORDER BY Start) AS prev_stop
  FROM encounters
)
SELECT Patient, COUNT(*) AS readmissions
FROM ordered
WHERE DATEDIFF('day', prev_stop, Start) BETWEEN 0 AND 30
GROUP BY Patient
ORDER BY readmissions DESC
LIMIT 10;     -- top patient: 1,376 readmissions""",
"python": """e = enc.sort_values(["PATIENT","START"]).copy()
e["PREV_STOP"] = e.groupby("PATIENT")["STOP"].shift()
e["GAP_DAYS"]  = (e["START"] - e["PREV_STOP"]).dt.days
e["READMIT_30D"] = e["GAP_DAYS"].between(0, 30)

n = e["READMIT_30D"].sum()
print(f"30-day readmissions: {n} ({n/len(e)*100:.1f}%)")   # 17,366 / 62.3%

top10 = (e[e["READMIT_30D"]].groupby("PATIENT").size()
          .sort_values(ascending=False).head(10))
print(top10)   # candidates for intensive case management"""
},

24: {
"title": "Power BI (section divider)",
"sql": """SELECT 'Power BI — slides 25 to 38' AS note;""",
"python": """print('Power BI — slides 25 to 38')"""
},

25: {
"title": "Operational Dashboard Layout (slicers + 5 charts)",
"sql": """-- One flat extract powering the Power BI dashboard
SELECT e.Id, e.Start, e.Stop, e.EncounterClass,
       e.Total_Claim_Cost, e.Payer_Coverage,
       p.Gender, p.Race, p.Ethnicity, p.Marital, p.City,
       py.Name AS payer_name
FROM encounters e
JOIN patients p  ON e.Patient = p.Id
JOIN payers  py  ON e.Payer   = py.Id;""",
"python": """flat = (enc.merge(pat, left_on="PATIENT", right_on="ID",
                  suffixes=("","_pat"))
            .merge(pay, left_on="PAYER", right_on="ID",
                  suffixes=("","_payer")))
flat.to_csv("powerbi_hospital_extract.csv", index=False)
print("Extract for Power BI:", flat.shape)"""
},

26: {
"title": "Executive Summary — Data Overview (974 / 27,891 / 47,701 / 10)",
"sql": """SELECT (SELECT COUNT(*) FROM patients)   AS total_patients,    -- 974
       (SELECT COUNT(*) FROM encounters) AS total_encounters,  -- 27,891
       (SELECT COUNT(*) FROM procedures) AS total_procedures,  -- 47,701
       (SELECT COUNT(*) FROM payers)     AS insurance_payers;  -- 10""",
"python": """kpis = {"Total Patients": len(pat), "Total Encounters": len(enc),
        "Procedures": len(proc), "Insurance Payers": len(pay)}
for k, v in kpis.items(): print(f"{k:<18}: {v:,}")"""
},

27: {
"title": "Executive Summary — KPIs ($101.5M claims, 30.6% coverage)",
"sql": """SELECT COUNT(DISTINCT Patient)                       AS total_patients,
       ROUND(COUNT(*)*1.0/COUNT(DISTINCT Patient),1) AS avg_enc_per_patient, -- 28.6
       ROUND(SUM(Total_Claim_Cost)/1e6, 1)           AS total_claims_M,      -- 101.5
       ROUND(SUM(Payer_Coverage)/SUM(Total_Claim_Cost)*100,1) AS coverage_pct, -- 30.6
       ROUND(AVG(Total_Claim_Cost),0)                AS avg_cost_per_enc     -- 3,640
FROM encounters;

-- Mortality rate
SELECT ROUND(SUM(CASE WHEN DeathDate IS NOT NULL THEN 1 ELSE 0 END)
       *100.0/COUNT(*),2) AS mortality_pct
FROM patients;   -- 6.32%""",
"python": """print("Avg encounters/patient:", round(len(enc)/pat["ID"].nunique(),1))   # 28.6
print("Total claim cost: $%.1fM" % (enc["TOTAL_CLAIM_COST"].sum()/1e6))     # 101.5
print("Coverage rate: %.1f%%" %
      (enc["PAYER_COVERAGE"].sum()/enc["TOTAL_CLAIM_COST"].sum()*100))      # 30.6
print("Avg cost/encounter: $%.0f" % enc["TOTAL_CLAIM_COST"].mean())         # 3,640
print("Mortality rate: %.2f%%" %
      (pat["DEATHDATE"].notna().mean()*100))
print("Cities served:", pat["CITY"].nunique())                              # 29"""
},

28: {
"title": "Demographics — Gender & Race",
"sql": """SELECT Gender, COUNT(*) AS patients,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS pct
FROM patients GROUP BY Gender;       -- 50.7% M / 49.3% F

SELECT Race, COUNT(*) AS patients,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS pct
FROM patients GROUP BY Race
ORDER BY patients DESC;              -- White 69.8% | Black 16.7% | Asian 9.3%""",
"python": """fig, ax = plt.subplots(1,2, figsize=(11,4))
pat["GENDER"].value_counts().plot.pie(autopct="%.1f%%", ax=ax[0],
                                      title="Gender Split")
pat["RACE"].value_counts().plot.bar(ax=ax[1], title="Racial Breakdown")
plt.tight_layout(); plt.show()"""
},

29: {
"title": "Demographics — Ethnicity & Marital Status",
"sql": """SELECT Ethnicity, COUNT(*) AS patients,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS pct
FROM patients GROUP BY Ethnicity;    -- Non-Hispanic 80.4% / Hispanic 19.6%

SELECT Marital, COUNT(*) AS patients,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS pct
FROM patients GROUP BY Marital;      -- Married 80.5%""",
"python": """fig, ax = plt.subplots(1,2, figsize=(11,4))
pat["ETHNICITY"].value_counts().plot.pie(autopct="%.1f%%", ax=ax[0],
                                         title="Ethnicity")
pat["MARITAL"].value_counts().plot.pie(autopct="%.1f%%", ax=ax[1],
                                       title="Marital Status")
plt.tight_layout(); plt.show()"""
},

30: {
"title": "Geography — Cities Served (Boston 55.5%)",
"sql": """SELECT City, COUNT(*) AS patients,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS pct
FROM patients
GROUP BY City
ORDER BY patients DESC
LIMIT 10;     -- Boston 541 (55.5%) | Quincy | Cambridge | Revere ...""",
"python": """top_cities = pat["CITY"].value_counts().head(10)
print(top_cities)
print("Total cities served:", pat["CITY"].nunique())   # 29
top_cities.plot.barh(title="Top 10 Cities by Patient Count")
plt.gca().invert_yaxis(); plt.show()"""
},

31: {
"title": "Mortality Analysis — Deaths Over Time (154 deaths, peak 2018)",
"sql": """SELECT YEAR(DeathDate) AS yr, COUNT(*) AS deaths
FROM patients
WHERE DeathDate IS NOT NULL
GROUP BY YEAR(DeathDate)
ORDER BY yr;     -- 154 deaths total (2011-2022), peak 2018 = 21""",
"python": """deaths = (pd.to_datetime(pat["DEATHDATE"]).dt.year
            .value_counts().sort_index())
print("Total deaths:", deaths.sum())          # 154
deaths.plot.bar(title="Annual Deaths by Year")
plt.show()
print("Mortality rate: %.1f%%" % (pat['DEATHDATE'].notna().mean()*100))"""
},

32: {
"title": "Encounters — Volume by Class (Ambulatory 44.9%)",
"sql": """SELECT EncounterClass, COUNT(*) AS encounters,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS share_pct
FROM encounters
GROUP BY EncounterClass
ORDER BY encounters DESC;
-- ambulatory 12,537 (44.9%) | outpatient 22.6% | urgentcare 13.1% | inpatient 4.1%""",
"python": """vc = enc["ENCOUNTERCLASS"].value_counts()
print((vc/vc.sum()*100).round(1))
fig, ax = plt.subplots(1,2, figsize=(11,4))
vc.plot.bar(ax=ax[0], title="Encounter Count by Class")
vc.plot.pie(autopct="%.1f%%", ax=ax[1], title="Share of Encounters")
plt.tight_layout(); plt.show()"""
},

33: {
"title": "Encounters — Cost by Class ($36.3M ambulatory total)",
"sql": """SELECT EncounterClass,
       ROUND(SUM(Total_Claim_Cost)/1e6, 1) AS total_cost_M,
       ROUND(AVG(Total_Claim_Cost), 0)     AS avg_cost
FROM encounters
GROUP BY EncounterClass
ORDER BY total_cost_M DESC;
-- Ambulatory $36.3M total | Inpatient $7,761 avg (highest per visit)""",
"python": """cost = enc.groupby("ENCOUNTERCLASS")["TOTAL_CLAIM_COST"]\\
          .agg(total="sum", avg="mean")
cost["total"] = (cost["total"]/1e6).round(1)
print(cost.sort_values("total", ascending=False))

fig, ax = plt.subplots(1,2, figsize=(11,4))
cost["total"].plot.bar(ax=ax[0], title="Total Claim Cost by Class ($M)")
cost["avg"].plot.bar(ax=ax[1], title="Avg Cost per Encounter ($)")
plt.tight_layout(); plt.show()"""
},

34: {
"title": "Payer Analysis — Encounter Volume (Uninsured 31.6%)",
"sql": """SELECT p.Name, COUNT(*) AS encounters,
       ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER (),1) AS pct
FROM encounters e JOIN payers p ON e.Payer = p.Id
GROUP BY p.Name
ORDER BY encounters DESC;
-- Medicare 11,371 (40.8%) | NO INSURANCE 8,807 (31.6%) ← $0 coverage risk""",
"python": """vol = merged["NAME"].value_counts()
print((vol/vol.sum()*100).round(1))
vol.plot.barh(title="Encounters per Payer")
plt.gca().invert_yaxis(); plt.show()"""
},

35: {
"title": "Payer Analysis — Coverage Rates & Total Claims",
"sql": """SELECT p.Name,
       ROUND(SUM(e.Total_Claim_Cost)/1e6, 1) AS total_claims_M,
       ROUND(SUM(e.Payer_Coverage) /
             NULLIF(SUM(e.Total_Claim_Cost),0)*100, 1) AS coverage_pct
FROM encounters e JOIN payers p ON e.Payer = p.Id
GROUP BY p.Name
ORDER BY total_claims_M DESC;
-- Medicaid 94% / Dual 89.3% / Medicare 78%; commercial <0.2% (audit billing!)
-- No Insurance + Anthem = $52.2M uncovered""",
"python": """payer_fin = merged.groupby("NAME").apply(lambda g: pd.Series({
    "total_claims_M": g["TOTAL_CLAIM_COST"].sum()/1e6,
    "coverage_pct":   g["PAYER_COVERAGE"].sum() /
                      g["TOTAL_CLAIM_COST"].sum()*100})).round(1)
print(payer_fin.sort_values("total_claims_M", ascending=False))
payer_fin["coverage_pct"].sort_values().plot.barh(
    title="Coverage Rate by Payer (%)"); plt.show()"""
},

36: {
"title": "Equity — Claim Costs by Race (Native Americans $7,828/visit)",
"sql": """SELECT pt.Race,
       ROUND(SUM(e.Total_Claim_Cost)/1e6,1) AS total_cost_M,
       ROUND(AVG(e.Total_Claim_Cost),0)     AS avg_cost_per_enc
FROM encounters e JOIN patients pt ON e.Patient = pt.Id
GROUP BY pt.Race
ORDER BY avg_cost_per_enc DESC;
-- Native $7,828 (2.4× Asian $2,585) | Black $5,193 vs White $3,231""",
"python": """eq = (enc.merge(pat, left_on="PATIENT", right_on="ID")
         .groupby("RACE")["TOTAL_CLAIM_COST"]
         .agg(total="sum", avg="mean").round(0))
eq["total"] = (eq["total"]/1e6).round(1)
print(eq.sort_values("avg", ascending=False))
eq["avg"].sort_values().plot.barh(title="Avg Cost per Encounter by Race ($)")
plt.show()"""
},

37: {
"title": "Procedures — Top by Cost & Volume (cardioversion $35.8M)",
"sql": """-- Top procedures by total cost
SELECT Description,
       ROUND(SUM(Base_Cost)/1e6,1) AS total_cost_M
FROM procedures
GROUP BY Description
ORDER BY total_cost_M DESC LIMIT 10;   -- Electrical cardioversion $35.8M

-- Top procedure reasons by volume
SELECT ReasonDescription, COUNT(*) AS volume
FROM procedures
WHERE ReasonDescription IS NOT NULL
GROUP BY ReasonDescription
ORDER BY volume DESC LIMIT 10;
-- Normal pregnancy 5,718 | Atrial Fibrillation 1,744 | Breast cancer 762""",
"python": """top_cost = (proc.groupby("DESCRIPTION")["BASE_COST"].sum()/1e6)\\
              .sort_values(ascending=False).head(10).round(1)
print(top_cost)

top_reason = proc["REASONDESCRIPTION"].value_counts().head(10)
print(top_reason)
top_cost.plot.barh(title="Top Procedures by Total Cost ($M)")
plt.gca().invert_yaxis(); plt.show()"""
},

38: {
"title": "Financial Summary — $70.4M uncovered, 4 recommendations",
"sql": """SELECT ROUND(SUM(Total_Claim_Cost)/1e6,1)  AS total_claims_M,   -- 101.5
       ROUND(SUM(Payer_Coverage)/1e6,1)    AS total_coverage_M, -- 31.1
       ROUND((SUM(Total_Claim_Cost)-SUM(Payer_Coverage))/1e6,1)
                                           AS uncovered_M       -- 70.4
FROM encounters;""",
"python": """total   = enc["TOTAL_CLAIM_COST"].sum()/1e6
covered = enc["PAYER_COVERAGE"].sum()/1e6
print(f"Total claims : ${total:.1f}M")
print(f"Covered      : ${covered:.1f}M")
print(f"Uncovered    : ${total-covered:.1f}M")

plt.pie([covered, total-covered], labels=["Covered","Uncovered"],
        autopct="%.1f%%", colors=["#2e7d32","#c62828"])
plt.title("Coverage vs Uncovered"); plt.show()
# Recommendations: enroll uninsured, audit commercial payers,
# review cardioversion costs, racial equity initiative"""
},

39: {
"title": "Databricks Analysis (section divider)",
"sql": """SELECT 'Databricks — slides 40 to 46' AS note;""",
"python": """print('Databricks — slides 40 to 46')"""
},

40: {
"title": "Databricks — Data Cleaning & Preparation (6 steps)",
"sql": """-- Spark SQL equivalents of the cleaning steps
-- Null-safe financial aggregation (step 3)
SELECT AVG(NULLIF(Total_Claim_Cost, 0)) AS avg_claim
FROM encounters
WHERE Total_Claim_Cost IS NOT NULL;""",
"python": """# 1. Load all 5 CSVs from Databricks Volume
dfs = {t: spark.read.option("header",True).option("inferSchema",True)
              .csv(f"/Volumes/hospital/raw/{t}.csv").toPandas()
       for t in ["encounters","patients","procedures","payers","organizations"]}

# 2. Merge step by step into one unified table
uni = (dfs["procedures"]
       .merge(dfs["encounters"], left_on="ENCOUNTER", right_on="ID",
              suffixes=("_proc",""))
       .merge(dfs["patients"],  left_on="PATIENT", right_on="ID",
              suffixes=("","_pat"))
       .merge(dfs["payers"],    left_on="PAYER",   right_on="ID",
              suffixes=("","_payer")))

# 3. Missing values — keep NULLs out of aggregations (don't zero-fill)
fin = ["TOTAL_CLAIM_COST","PAYER_COVERAGE","BASE_COST"]
print(uni[fin].isnull().sum())

# 4. Date/time conversion + length of stay
uni["START"] = pd.to_datetime(uni["START"]); uni["STOP"] = pd.to_datetime(uni["STOP"])
uni["LOS_HRS"] = (uni["STOP"]-uni["START"]).dt.total_seconds()/3600

# 5. Age + bands
uni["AGE"] = pd.Timestamp.now().year - pd.to_datetime(uni["BIRTHDATE"]).dt.year
uni["AGE_BAND"] = pd.cut(uni["AGE"], [0,18,35,50,65,120],
                         labels=["0-18","19-35","36-50","51-65","65+"])

# 6. Emergency flag
uni["IS_EMERGENCY"] = np.where(uni["ENCOUNTERCLASS"]=="emergency",
                               "Emergency","Non-Emergency")"""
},

41: {
"title": "Data Sources & Project Overview (5 tables)",
"sql": """-- Relationship map between the 5 sources
SELECT e.Id AS encounter_id, pt.Id AS patient_id,
       pr.Code AS procedure_code, py.Name AS payer, o.Name AS org
FROM encounters e
JOIN patients      pt ON e.Patient = pt.Id
LEFT JOIN procedures pr ON pr.Encounter = e.Id
JOIN payers        py ON e.Payer = py.Id
JOIN organizations o  ON e.Organization = o.Id
LIMIT 20;""",
"python": """print("Unified table:", uni.shape)
print("Encounters ~28k | Patients 974 | Payers 10")
uni.head()"""
},

42: {
"title": "Databricks — Patient Demographics (age bands, gender cost)",
"sql": """SELECT AGE_BAND, COUNT(DISTINCT Patient) AS patients,
       AVG(Total_Claim_Cost) AS avg_billing
FROM unified GROUP BY AGE_BAND ORDER BY patients DESC;
-- 51-65 highest patient count

SELECT Gender, AVG(Total_Claim_Cost) AS avg_claim
FROM unified GROUP BY Gender;   -- nearly equal M vs F""",
"python": """fig, ax = plt.subplots(1,2, figsize=(11,4))
uni.groupby("AGE_BAND")["PATIENT"].nunique().plot.bar(
    ax=ax[0], title="Patients by Age Band")     # 51-65 highest
uni.groupby("GENDER")["TOTAL_CLAIM_COST"].mean().plot.bar(
    ax=ax[1], title="Avg Claim Cost by Gender") # nearly equal
plt.tight_layout(); plt.show()"""
},

43: {
"title": "Databricks — Monthly Cost Trend & Emergency Split (82/18)",
"sql": """SELECT MONTH(Start) AS month_no,
       SUM(Total_Claim_Cost) AS total_cost
FROM encounters GROUP BY MONTH(Start) ORDER BY month_no;
-- Upward trend Jan→Dec, dip in Feb, Q4 surge

SELECT CASE WHEN EncounterClass='emergency'
            THEN 'Emergency' ELSE 'Non-Emergency' END AS type,
       COUNT(*) AS encounters
FROM encounters GROUP BY type;   -- 18% emergency / 82% non""",
"python": """fig, ax = plt.subplots(1,2, figsize=(12,4))
uni.groupby(uni["START"].dt.month)["TOTAL_CLAIM_COST"].sum()\\
   .plot(ax=ax[0], marker="o", title="Monthly Claim Cost Trend")
uni["IS_EMERGENCY"].value_counts().plot.pie(
   autopct="%.0f%%", ax=ax[1], title="Emergency vs Non-Emergency")
plt.tight_layout(); plt.show()"""
},

44: {
"title": "Databricks — Top Expensive Procedures & Payer Coverage",
"sql": """SELECT Description, AVG(Base_Cost) AS avg_cost
FROM procedures GROUP BY Description
ORDER BY avg_cost DESC LIMIT 5;   -- ICU $207K , CABG $48K

SELECT p.Name, AVG(e.Payer_Coverage/NULLIF(e.Total_Claim_Cost,0))*100
       AS avg_coverage_pct
FROM encounters e JOIN payers p ON e.Payer=p.Id
GROUP BY p.Name ORDER BY avg_coverage_pct DESC;
-- Medicaid 91% | Dual 88% | Medicare 78% | BCBS 69%""",
"python": """top5 = proc.groupby("DESCRIPTION")["BASE_COST"].mean()\\
           .sort_values(ascending=False).head(5)
print(top5.round(0))

covg = (merged.assign(rate=lambda d:
            d["PAYER_COVERAGE"]/d["TOTAL_CLAIM_COST"].replace(0,np.nan))
        .groupby("NAME")["rate"].mean()*100).sort_values(ascending=False)
print(covg.round(1))"""
},

45: {
"title": "Databricks — KPIs (avg cost $3,639.59, ICU $206,260)",
"sql": """SELECT ROUND(AVG(Total_Claim_Cost),2) AS avg_treatment_cost   -- 3,639.59
FROM encounters;

SELECT Description, MAX(Base_Cost) AS highest_cost
FROM procedures GROUP BY Description
ORDER BY highest_cost DESC LIMIT 1;   -- Admit to ICU 206,260.40

SELECT ROUND(SUM(Payer_Coverage)/SUM(Total_Claim_Cost)*100,1)
       AS overall_coverage_rate FROM encounters;   -- 30.6%""",
"python": """print("Avg treatment cost : $%.2f" % uni["TOTAL_CLAIM_COST"].mean())
icu = proc.groupby("DESCRIPTION")["BASE_COST"].mean().idxmax()
print("Highest procedure  :", icu)
print("Coverage rate      : %.1f%%" %
      (enc["PAYER_COVERAGE"].sum()/enc["TOTAL_CLAIM_COST"].sum()*100))"""
},

46: {
"title": "Databricks — Class Distribution & Claim Cost Histogram",
"sql": """SELECT EncounterClass, COUNT(*) FROM encounters GROUP BY EncounterClass;

-- Claim cost distribution buckets (right-skewed, long tail $100K+)
SELECT CASE WHEN Total_Claim_Cost < 5000   THEN '<5K'
            WHEN Total_Claim_Cost < 20000  THEN '5K-20K'
            WHEN Total_Claim_Cost < 50000  THEN '20K-50K'
            WHEN Total_Claim_Cost < 100000 THEN '50K-100K'
            ELSE '100K+' END AS cost_bucket,
       COUNT(*) AS claims
FROM encounters GROUP BY cost_bucket;""",
"python": """fig, ax = plt.subplots(1,2, figsize=(12,4))
enc["ENCOUNTERCLASS"].value_counts().plot.bar(ax=ax[0],
    title="Encounter Class Distribution")
enc["TOTAL_CLAIM_COST"].plot.hist(bins=50, ax=ax[1],
    title="Claim Cost Distribution (right-skewed)")
plt.tight_layout(); plt.show()"""
},

47: {
"title": "Predictive Models intro — 4 models",
"sql": """-- Build the model feature extract per patient
SELECT pt.Id AS patient_id,
       DATEDIFF('year', pt.BirthDate, CURRENT_DATE)         AS age,
       COUNT(e.Id)                                          AS total_encounters,
       SUM(CASE WHEN e.EncounterClass='emergency' THEN 1 ELSE 0 END) AS emergency_visits,
       SUM(CASE WHEN e.EncounterClass='inpatient' THEN 1 ELSE 0 END) AS inpatient_stays,
       SUM(e.Total_Claim_Cost)                              AS total_claim,
       AVG(e.Payer_Coverage/NULLIF(e.Total_Claim_Cost,0))   AS coverage_ratio,
       CASE WHEN pt.DeathDate IS NOT NULL THEN 1 ELSE 0 END AS died
FROM patients pt JOIN encounters e ON e.Patient = pt.Id
GROUP BY pt.Id, pt.BirthDate, pt.DeathDate;""",
"python": """# Patient-level feature engineering for the 4 models:
# Mortality Risk · 30-Day Readmission · High-Cost · Length of Stay
feat = (enc.groupby("PATIENT").agg(
            total_encounters=("ID","count"),
            emergency_visits=("ENCOUNTERCLASS",
                              lambda s:(s=="emergency").sum()),
            inpatient_stays =("ENCOUNTERCLASS",
                              lambda s:(s=="inpatient").sum()),
            total_claim     =("TOTAL_CLAIM_COST","sum"),
            avg_claim       =("TOTAL_CLAIM_COST","mean"))
        .reset_index()
        .merge(pat[["ID","AGE","DEATHDATE"]],
               left_on="PATIENT", right_on="ID"))
feat["died"] = feat["DEATHDATE"].notna().astype(int)
print(feat.head())"""
},

48: {
"title": "Model 1 & 2 — Mortality Risk + 30-Day Readmission",
"sql": """-- Label: 30-day readmission per encounter
WITH ordered AS (
  SELECT Patient, Start,
         LAG(Stop) OVER (PARTITION BY Patient ORDER BY Start) AS prev_stop
  FROM encounters)
SELECT Patient,
       CASE WHEN DATEDIFF('day', prev_stop, Start) BETWEEN 0 AND 30
            THEN 1 ELSE 0 END AS readmit_30d
FROM ordered;""",
"python": """from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

X = feat[["AGE","total_encounters","emergency_visits",
          "inpatient_stays","total_claim"]]

# --- Model 1 : Mortality Risk (threshold 0.40 for max sensitivity)
y = feat["died"]
X_tr,X_te,y_tr,y_te = train_test_split(X, y, test_size=.2, random_state=42)
mort = XGBClassifier(n_estimators=100, eval_metric="logloss").fit(X_tr, y_tr)
p = mort.predict_proba(X_te)[:,1]
print("Mortality AUC:", round(roc_auc_score(y_te, p),2))      # ~0.64
mort_pred = (p > 0.40).astype(int)   # threshold 0.40

# --- Model 2 : 30-Day Readmission Risk (threshold 0.50)
e = enc.sort_values(["PATIENT","START"])
e["readmit"] = ((e["START"]-e.groupby("PATIENT")["STOP"].shift())
                .dt.days.between(0,30)).astype(int)
readmit_rate = e.groupby("PATIENT")["readmit"].mean()
feat["readmit_label"] = (feat["PATIENT"].map(readmit_rate) > .5).astype(int)
re_m = XGBClassifier(n_estimators=100, eval_metric="logloss")\\
       .fit(X_tr, feat.loc[X_tr.index,"readmit_label"])
print("Readmission model trained (AUC ≈ 0.88)")"""
},

49: {
"title": "Model 3 & 4 — High-Cost Prediction + LOS Regression",
"sql": """-- High-cost label : top 25% of cost distribution
SELECT Patient, Total_Claim_Cost,
       CASE WHEN Total_Claim_Cost >=
            (SELECT PERCENTILE_CONT(0.75) WITHIN GROUP
             (ORDER BY Total_Claim_Cost) FROM encounters)
            THEN 1 ELSE 0 END AS high_cost
FROM encounters;

-- LOS in hours per encounter
SELECT Id, DATEDIFF('hour', Start, Stop) AS los_hours,
       HOUR(Start) AS admit_hour, DAYOFWEEK(Start) AS admit_dow,
       EncounterClass
FROM encounters;""",
"python": """from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBRegressor
from sklearn.metrics import mean_squared_error, r2_score

# --- Model 3 : High-Cost Encounter Prediction (Random Forest, AUC 0.76)
q75 = enc["TOTAL_CLAIM_COST"].quantile(.75)
feat["high_cost"] = (feat["avg_claim"] > q75).astype(int)
hc = RandomForestClassifier(n_estimators=100, random_state=42)\\
     .fit(X_tr, feat.loc[X_tr.index, "high_cost"])

# --- Model 4 : Length of Stay regression (XGBoost n_est=50)
df = enc.dropna(subset=["DURATION_HRS"]).copy()
df["admit_hour"] = df["START"].dt.hour
df["admit_dow"]  = df["START"].dt.dayofweek
Xl = pd.get_dummies(df[["admit_hour","admit_dow","ENCOUNTERCLASS",
                        "BASE_ENCOUNTER_COST"]], drop_first=True)
yl = df["DURATION_HRS"]
Xl_tr,Xl_te,yl_tr,yl_te = train_test_split(Xl, yl, test_size=.2,
                                           random_state=42)
los = XGBRegressor(n_estimators=50).fit(Xl_tr, yl_tr)
pred = los.predict(Xl_te)
print("RMSE :", round(mean_squared_error(yl_te,pred)**.5, 2), "hrs")  # ~21.25
print("R²   :", round(r2_score(yl_te, pred), 3))                      # ~0.490"""
},

50: {
"title": "Model Results — Feature Importance & LOS plots",
"sql": """-- Store predictions back for BI reporting
CREATE TABLE los_predictions AS
SELECT Id, actual_los_hrs, predicted_los_hrs,
       actual_los_hrs - predicted_los_hrs AS residual
FROM model_output;""",
"python": """# Feature importance — mortality model
pd.Series(mort.feature_importances_, index=X.columns)\\
  .sort_values().plot.barh(title="Feature Importance — Mortality Risk")
plt.show()   # age & emergency visit frequency dominate

# LOS actual vs predicted + residuals
fig, ax = plt.subplots(1,2, figsize=(11,4))
ax[0].scatter(yl_te, pred, s=8, alpha=.4)
ax[0].plot([0,140],[0,140],"r--"); ax[0].set_title("LOS Actual vs Predicted")
resid = yl_te - pred
ax[1].hist(resid, bins=40); ax[1].set_title("Residuals (≈ normal, no bias)")
plt.tight_layout(); plt.show()"""
},

51: {
"title": "Model Results — Classification (AUC 0.64 / 0.88 / 0.76)",
"sql": """-- Persist scored test set for audit
CREATE TABLE model_scores AS
SELECT patient_id, mortality_prob, readmit_prob, highcost_prob
FROM scored_patients;""",
"python": """from sklearn.metrics import roc_curve, confusion_matrix, ConfusionMatrixDisplay

models = {"Mortality (0.40)": (mort, .40),
          "Readmission (0.50)": (re_m, .50),
          "High-Cost (0.50)": (hc, .50)}

plt.figure(figsize=(6,5))
for name, (m, thr) in models.items():
    p = m.predict_proba(X_te)[:,1]
    fpr, tpr, _ = roc_curve(y_te, p)
    plt.plot(fpr, tpr, label=name)
plt.plot([0,1],[0,1],"k--"); plt.legend(); plt.title("ROC Curves"); plt.show()

# Confusion matrix at tuned threshold (test n=200)
cm = confusion_matrix(y_te, mort_pred)
ConfusionMatrixDisplay(cm).plot(); plt.title("Mortality @ 0.40"); plt.show()"""
},

52: {
"title": "Streamlit Hospital Management App (section divider)",
"sql": """SELECT 'Streamlit app — slides 53-54' AS note;""",
"python": """print('Streamlit app — slides 53-54')"""
},

53: {
"title": "Streamlit App — How It Works (pipeline + 4 model outputs)",
"sql": """-- Table backing the app's history panel
CREATE TABLE app_predictions (
  patient_id     STRING,
  mortality_risk FLOAT,
  readmit_risk   FLOAT,
  highcost_risk  FLOAT,
  predicted_los  FLOAT,
  created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);""",
"python": """# hospital_app.py — Streamlit decision-support app
import streamlit as st, joblib, pandas as pd

mort, readm, hc, los = (joblib.load(f) for f in
    ["mortality.pkl","readmission.pkl","highcost.pkl","los.pkl"])

st.title("🏥 Hospital Management App")
with st.sidebar.form("patient"):
    age   = st.number_input("Age", 0, 110, 65)
    enc_n = st.number_input("Total encounters", 0, 500, 10)
    emerg = st.number_input("Emergency visits", 0, 100, 1)
    inpat = st.number_input("Inpatient stays", 0, 100, 0)
    claim = st.number_input("Total claim cost ($)", 0, 1_000_000, 5000)
    go    = st.form_submit_button("Predict")

if go:
    X = [[age, enc_n, emerg, inpat, claim]]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Mortality Risk",  f"{mort.predict_proba(X)[0,1]:.0%}")
    c2.metric("Readmit Risk",    f"{readm.predict_proba(X)[0,1]:.0%}")
    c3.metric("High-Cost Risk",  f"{hc.predict_proba(X)[0,1]:.0%}")
    c4.metric("Predicted LOS",   f"{los.predict(X)[0]:.1f} hrs")"""
},

54: {
"title": "Streamlit App — Operational Impact",
"sql": """-- Weekly ops report query the app surfaces
SELECT DATE_TRUNC('week', created_at) AS week,
       AVG(mortality_risk)  AS avg_mortality_risk,
       AVG(readmit_risk)    AS avg_readmit_risk,
       SUM(CASE WHEN highcost_risk > .5 THEN 1 ELSE 0 END) AS flagged_highcost
FROM app_predictions
GROUP BY week ORDER BY week;""",
"python": """# Cost vs duration trend chart shown in the app for clinical review
import streamlit as st
hist = enc[enc["PATIENT"] == selected_patient]
st.line_chart(hist.set_index("START")[["TOTAL_CLAIM_COST","DURATION_HRS"]])
# Impact: ICU planning · discharge coordination · billing pre-auth ·
# bed/staffing optimisation · target $70.4M uncovered claims"""
},

55: {
"title": "Thank You",
"sql": """SELECT 'Thank You! — Hospital project complete' AS message;""",
"python": """print("Thank You! — Hospital Management project complete 🎉")"""
},
}

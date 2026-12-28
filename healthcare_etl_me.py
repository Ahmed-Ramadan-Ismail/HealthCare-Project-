import csv 
import json
from pathlib import Path 

# Helper Functions

def clean_name(raw: str) -> str :
    if raw:
        result = " ".join(raw.split()).title()
        return result
    return None
print(clean_name("    ahmed     ramdan"))

def clean_code(raw :str)-> str :
    if raw:
        code_clean = raw.strip().upper()
        return code_clean
    return None

print(clean_code(""))

def parse_positive_cost(raw :str)-> float | None :

    try:
        cost = float(raw)
    except (ValueError,TypeError):
        return None
    if cost <=0:   
        return None
    return cost
print(parse_positive_cost("457,54"))


def load_policies(json_path: Path):
    active_tiers = {}
    coverage_rates = {}
    max_limit = 0
    try :
        with open(json_path,encoding="Utf-8") as f :
            df = json.load(f)
            policies = df["policies"]
            max_limit = df["max_claim_limit"]
            for key ,value in df["coverage_rates"].items() :
                coverage_rates[key] = value

            for i in policies:
                if i["active"] :
                    active_tiers[i["patient_id"]]=i["tier"]

        return active_tiers , coverage_rates , max_limit
    except FileNotFoundError:
        print("Not file found")
        return None
    except json.JSONDecodeError:
        print("Invalid JSON format")
        return None
path = r"D:\ITI Data\week1\healthcare_etl_project\data\row\insurance_policies.json"
a , c ,v = load_policies(path)
print(a)
print(c)
print(v)



def extract_claims(raw_dir:Path):
    
    path = Path(raw_dir)
    all_claims =[]
    files = path.glob("clinic_*.csv")
    for file in files :
        with open(file,"r",newline="",encoding="utf-8")as f:
            file_name = file.stem.split("_")[1].split("-")[0].title()
            read = csv.DictReader(f)
            for i in read:
                i["clinic"] = file_name
                all_claims.append(i)
                
                
    return all_claims

path1 = r"D:\ITI Data\week1\healthcare_etl_project\data\row"
# print(extract_claimes(path1))

def transform_claims(raw_rows,active_tiers,coverage_rates,max_limit):
    approved = []
    rejected = []
    seen_claims = set()
    
    for row in raw_rows:
        claim_id = row["claim_id"]
        patient_id = row["patient_id"]
        row["patient_name"] = clean_name(row["patient_name"])
        row["test_code"] = clean_code(row["test_code"])
        row["cost"] = parse_positive_cost(row["cost"])
        clinic = row["clinic"]
        date = row["date"]
        if patient_id not in active_tiers:
            rejected.append((claim_id,clinic,"uninsured or inactive policy")) 
            continue
        if row["cost"]  is None :
            rejected.append((claim_id,clinic,"invalid or non-positive cost"))
            continue
        if row["cost"] > max_limit:
            rejected.append((claim_id,clinic,f"exceeds max limit ({max_limit})"))
        else :
            duplicate_key = (patient_id, row["test_code"], date)
            if duplicate_key not in seen_claims :

                tier = active_tiers[patient_id]
                rate = coverage_rates[tier]

                insurer_pays = round(row["cost"] * rate, 2)
                patient_pays = round(row["cost"] - insurer_pays, 2)

                row["insurer_pays"] = insurer_pays
                row["patient_pays"] = patient_pays

                approved.append(row)
                
                seen_claims.add(duplicate_key)
            else :
                rejected.append((claim_id,clinic,"duplicate claim for same test and date"))

    return approved,rejected

active_tiers , coverage_rates , max_limit = load_policies(path)
row1=extract_claims(path1)
t=transform_claims(row1,active_tiers , coverage_rates , max_limit)
print(t)


def load_outputs(approved,rejected,out_dir:Path):

    Path(out_dir).mkdir(parents=True,exist_ok= True) 
    approved_path = Path(out_dir) / "approved_claims.csv"
    rejected_path = Path(out_dir) / "rejected_claims.csv"
    clinic_summary = Path(out_dir) / "clinic_summary.json"

    with open(approved_path,"w",encoding="utf-8",newline="") as f:
        writer_approved =  csv.DictWriter(f,fieldnames=approved[0].keys())
        writer_approved.writeheader()
        writer_approved.writerows(approved)

    with open(rejected_path,"w",encoding="utf-8",newline="") as f:
        writer_rejected = csv.writer(f)
        writer_rejected.writerow(["claim_id", "clinic", "reason"])
        writer_rejected.writerows(rejected)
    summary = {
            "total_approved":len(approved),
            "total_rejected" :len(rejected),
            "unique_tests_performed":sorted({row["test_code"] for row in approved}),
            "insurer_payout_by_clinic":{},
            "total_insurer_payout":sum(row["insurer_pays"] for row in approved)
    }
    for row in approved:
        summary["insurer_payout_by_clinic"][row["clinic"]] =summary["insurer_payout_by_clinic"].get(row["clinic"],0) + row["insurer_pays"] 
    
    with open(clinic_summary,"w",encoding="utf-8") as f:
        json.dump(summary,f,indent=2)
    return summary
    
appr , rej = t
print(load_outputs(appr,rej,"output"))



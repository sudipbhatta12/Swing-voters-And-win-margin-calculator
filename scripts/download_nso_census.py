#!/usr/bin/env python3
"""
Download NSO Census Data for Election Analytics
================================================
Downloads all politically-relevant data from the NSO DataStore API
and saves it as structured JSON ready for constituency integration.

Output: ../website/data/nso_census_data.json
"""

import json
import ssl
import sys
import time
import urllib.request
import urllib.parse
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
API_BASE = "https://data.nsonepal.gov.np/api/3/action"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "website" / "data"
OUTPUT_FILE = OUTPUT_DIR / "nso_census_data.json"

# SSL bypass (NSO has certificate issues)
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# ---------------------------------------------------------------------------
# RESOURCE IDs - organized by category
# ---------------------------------------------------------------------------

# DISTRICT-LEVEL RESOURCES (78 rows = Nepal + 7 provinces + ~70 districts)
DISTRICT_RESOURCES = {
    "population": "1eeae71a-09d1-434d-9db2-0da73fee8e80",        # Total Population by Districts
    "household_size": "887cdf7b-be61-44d0-a0b3-46bff79cd8c4",    # Household Size by districts
    "sex_ratio": "ecdee0e0-5591-4e88-a38c-389e54e30241",         # Sex ratio by districts
    "population_density": "686a4c36-4252-408d-b11a-4e965c90478f", # Population density by districts
    "growth_rate": "54c73ae5-9446-403b-bbe0-b51f56e99062",       # Growth rate by districts
}

# PROVINCE-LEVEL RESOURCES (7-8 rows)
PROVINCE_RESOURCES = {
    "literacy": "2ca03640-54b8-4656-b1ec-080e93f23b22",          # Literacy status by province
    "education": "9254d40b-b2e7-46f3-9f16-bba9644790aa",         # Education attainment by province
    "occupation": "a47c3b55-e7f0-47f7-8eeb-7a0d82f4030b",        # Occupation by province
    "employment_status": "e98d9cda-2184-4fdc-bb0c-bc9ffbcf207e",  # Employment status by province
    "disability": "52760d8c-9d10-435d-847f-3392c1bd10cc",         # Disability by province
    "migration": "3dc1f4ec-6b25-4406-a657-866c24722f7d",          # Migration by province
    "fertility": "2fd98602-2b70-4352-8b62-516f5390f167",          # Fertility by province
    "age_by_province": "1632f6ba-4b62-4dfd-80b5-e07a8e5f6660",   # Pop by age/sex by province
}

# DISTRICT-LEVEL HOUSEHOLD DATA (varies, 10-900 rows with district/province breakdowns)
DISTRICT_HOUSEHOLD_RESOURCES = {
    "absentee_abroad": "77c14506-41ae-43ec-8cce-c4b4f1f72506",   # Absentees abroad
    "absent_by_country": "e9e03001-99de-4baf-9096-9000437a5770",  # Absent by country
    "absent_by_reason": "c0adc928-23cd-43e8-ae94-22ed5573ac34",   # Absent by reason
    "death_causes": "6a9f6393-6220-435a-9622-cef0b3fbd52f",       # Death by cause
    "deaths_age_sex": "83e22355-b538-4ad4-b8b5-9101e6f22bb7",     # Deaths by age/sex
    "maternal_deaths": "de6649ae-95b5-44e0-a642-c4edc57474dd",    # Maternal deaths
    "household_assets": "aaedbb81-1a0a-41a4-ab76-0d751a3612ba",   # Household assets
    "female_assets": "43f92056-c403-49dc-a333-bc5050beb5a3",       # Female asset ownership
    "housing_ownership_dist": "3dce6716-ce1b-48c1-955e-6d72f62b9b32",  # Housing ownership (dist)
    "enterprise_by_sex": "116845a4-3fd6-4cfb-ab42-6aa41758f32d",  # Enterprise by sex of operator
}

# WARD-LEVEL RESOURCES (6,744 rows each)
WARD_RESOURCES = {
    "foundation": "33134d76-f6d7-4142-b559-c381fef8b323",        # Foundation type
    "ownership": "5c4f7598-519d-42a4-9905-dd28ab12f6b8",          # Ownership type
    "roof": "6fa39788-fe1d-4e35-a95b-26274b2fdba5",              # Roof type
    "floor": "3c8343be-e4e6-4dcd-a016-73fa086d70b7",             # Floor type
    "drinking_water": "862de773-9b93-4106-90b9-c3d34b26149e",     # Drinking water source
    "cooking_fuel": "f3ff6897-3879-46f3-a31a-64ec34abd7c0",       # Cooking fuel
    "toilet": "4fc7d34e-be6f-4df6-b75f-d20c1ee5bbc7",            # Toilet facility
}

# NATIONAL-LEVEL DATA (single rows, still useful for benchmarking)
NATIONAL_RESOURCES = {
    "age_national": "7dc1c629-0565-4159-8591-a5b373643c77",       # Pop by age/sex (national)
    "marital_status": "94400a8e-1771-434c-b072-fe18fe61edd0",     # Marital status
    "education_field": "44004973-9ee9-4ce7-aa54-d7f6545cdc26",    # Education by field
    "population_urban_rural": "482b11a7-cf11-43e6-b223-c17bf1f5cdaa",  # Urban/rural pop
}

# Province name → districts mapping (for linking province data to districts)
PROVINCE_DISTRICTS = {
    "Koshi": [
        "Taplejung", "Panchthar", "Ilam", "Jhapa", "Morang", "Sunsari",
        "Dhankuta", "Terhathum", "Sankhuwasabha", "Bhojpur", "Solukhumbu",
        "Okhaldhunga", "Khotang", "Udayapur"
    ],
    "Madhesh": [
        "Saptari", "Siraha", "Dhanusa", "Mahottari", "Sarlahi",
        "Rautahat", "Bara", "Parsa"
    ],
    "Bagmati": [
        "Dolakha", "Sindhupalchok", "Rasuwa", "Dhading", "Nuwakot",
        "Kathmandu", "Bhaktapur", "Lalitpur", "Kavrepalanchok",
        "Ramechhap", "Sindhuli", "Makwanpur", "Chitawan"
    ],
    "Gandaki": [
        "Gorkha", "Lamjung", "Tanahun", "Syangja", "Kaski",
        "Manang", "Mustang", "Myagdi", "Parbat", "Baglung",
        "Nawalpur"
    ],
    "Lumbini": [
        "Pyuthan", "Rolpa", "Eastern Rukum", "Gulmi", "Arghakhanchi",
        "Palpa", "Rupandehi", "Kapilbastu", "Nawalparasi West",
        "Dang", "Banke", "Bardiya", "Parasi"
    ],
    "Karnali": [
        "Western Rukum", "Salyan", "Surkhet", "Dailekh", "Jajarkot",
        "Dolpa", "Jumla", "Kalikot", "Mugu", "Humla"
    ],
    "Sudurpashchim": [
        "Bajura", "Bajhang", "Darchula", "Baitadi", "Dadeldhura",
        "Doti", "Achham", "Kailali", "Kanchanpur"
    ],
}

# Reverse map: district → province
DISTRICT_TO_PROVINCE = {}
for prov, dists in PROVINCE_DISTRICTS.items():
    for d in dists:
        DISTRICT_TO_PROVINCE[d] = prov


# ---------------------------------------------------------------------------
# API HELPER
# ---------------------------------------------------------------------------
def api_get(endpoint, params=None, retries=3, delay=2):
    """Make an API request with retries."""
    url = f"{API_BASE}/{endpoint}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", "NepalCensusDownloader/1.0")
            with urllib.request.urlopen(req, context=ctx, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("success"):
                    return data.get("result", {})
                else:
                    print(f"  API returned success=false for {endpoint}")
                    return None
        except Exception as e:
            if attempt < retries - 1:
                print(f"  Retry {attempt+1}/{retries} for {endpoint}: {e}")
                time.sleep(delay * (attempt + 1))
            else:
                print(f"  FAILED after {retries} attempts: {endpoint} - {e}")
                return None
    return None


def fetch_all_records(resource_id, batch_size=1000):
    """Fetch all records from a resource, paginating if needed."""
    all_records = []
    offset = 0
    while True:
        result = api_get("datastore_search", {
            "resource_id": resource_id,
            "limit": batch_size,
            "offset": offset
        })
        if not result:
            break
        records = result.get("records", [])
        fields = result.get("fields", [])
        total = result.get("total", 0)
        all_records.extend(records)
        if len(all_records) >= total or len(records) == 0:
            break
        offset += batch_size
        time.sleep(0.3)
    return all_records, fields


def clean_record(record):
    """Remove internal _id field and clean BOM characters from keys."""
    cleaned = {}
    for k, v in record.items():
        if k == "_id":
            continue
        # Clean BOM and whitespace from keys
        clean_key = k.replace("\ufeff", "").strip()
        cleaned[clean_key] = v
    return cleaned


# ---------------------------------------------------------------------------
# DOWNLOAD FUNCTIONS
# ---------------------------------------------------------------------------

def download_district_data():
    """Download district-level demographic data."""
    print("\n" + "=" * 60)
    print("PHASE 1: District-level demographic data")
    print("=" * 60)
    
    district_data = {}
    
    for name, rid in DISTRICT_RESOURCES.items():
        print(f"\n  Downloading: {name} ({rid[:8]}...)")
        records, fields = fetch_all_records(rid)
        print(f"    Got {len(records)} records")
        
        for record in records:
            r = clean_record(record)
            area = r.get("Area", "").strip()
            if not area or area in ("Nepal", ""):
                continue
            
            # Skip province-level entries (they appear in some resources)
            if area in PROVINCE_DISTRICTS:
                continue
            
            if area not in district_data:
                district_data[area] = {"district_name": area}
            
            if name == "population":
                district_data[area]["population"] = {
                    "total": r.get("Total", 0),
                    "male": r.get("Male", 0),
                    "female": r.get("Female", 0)
                }
            elif name == "household_size":
                district_data[area]["household"] = {
                    "total_households": r.get("Total Households", 0),
                    "total_population": r.get("Total Population", 0),
                    "average_size": r.get("Average household size", 0)
                }
            elif name == "sex_ratio":
                district_data[area]["sex_ratio"] = r.get("Sex ratio", 0)
            elif name == "population_density":
                district_data[area]["population_density"] = r.get("Population density", 0)
            elif name == "growth_rate":
                val = r.get("Annual  growth rate(%)", r.get("Annual growth rate(%)", 0))
                district_data[area]["annual_growth_rate_pct"] = val
        
        time.sleep(0.5)
    
    # Assign province to each district
    for dist_name, data in district_data.items():
        data["province"] = DISTRICT_TO_PROVINCE.get(dist_name, "Unknown")
    
    print(f"\n  Total districts collected: {len(district_data)}")
    return district_data


def download_province_data():
    """Download province-level data."""
    print("\n" + "=" * 60)
    print("PHASE 2: Province-level data")
    print("=" * 60)
    
    province_data = {}
    
    for name, rid in PROVINCE_RESOURCES.items():
        print(f"\n  Downloading: {name} ({rid[:8]}...)")
        records, fields = fetch_all_records(rid)
        print(f"    Got {len(records)} records")
        
        for record in records:
            r = clean_record(record)
            # Province resources use different key names
            area = r.get("Area", r.get("Province", r.get("province", ""))).strip()
            if not area or area == "Nepal":
                continue
            
            # Normalize province names
            area_norm = area.replace(" Province", "").replace(" province", "").strip()
            # Handle 'Sudur paschim' → 'Sudurpashchim'
            if "Sudur" in area_norm:
                area_norm = "Sudurpashchim"
            
            if area_norm not in province_data:
                province_data[area_norm] = {}
            
            if name == "literacy":
                cat = r.get("Category", "Total")
                if cat == "Total":
                    province_data[area_norm]["literacy"] = {
                        "population_5_plus": r.get("Population aged 5 years & above", 0),
                        "can_read_write": r.get("Can read & write", 0),
                        "can_read_only": r.get("Can read only", 0),
                        "cannot_read_write": r.get("Can't read & write", 0),
                    }
            
            elif name == "education":
                province_data[area_norm]["education"] = {
                    "total_educated": r.get("Total", 0),
                    "early_childhood": r.get("Early childhood", 0),
                    "primary": r.get("Primary", 0),
                    "lower_secondary": r.get("Lower secondary", 0),
                    "upper_secondary": r.get("Upper secondary", 0),
                    "slc_see": r.get("S.L.C./ S.E..E &  equivalent", 0),
                    "intermediate": r.get("Intermediate & equivalent", 0),
                    "graduate": r.get("Graduate & equivalent", 0),
                    "post_graduate": r.get("Post graduate equivalent & above", 0),
                    "no_level": r.get("No level", 0),
                }
            
            elif name == "occupation":
                sex = r.get("sex", r.get("Sex", ""))
                if sex == "Total":
                    province_data[area_norm]["occupation"] = {
                        "total_economically_active": r.get("Total", 0),
                        "armed_forces": r.get("Major Occ_Armed forces", 0),
                        "managers": r.get("Major Occ_Managers", 0),
                        "professionals": r.get("Major Occ_Profe- ssionals", 0),
                        "technicians": r.get("Major Occ_Technicians and associate professional", 0),
                        "office_assistance": r.get("Major Occ_Office assistance", 0),
                        "service_sale": r.get("Major Occ_Service & sale workers", 0),
                        "agriculture_forestry_fishery": r.get("Major Occ_Agriculture,forestry & fishery skilled workers", 0),
                        "craft_trade": r.get("Major Occ_Craft and related trade workers", 0),
                        "plant_machine_operators": r.get("Major Occ_Plants & machines operators & assemblers", 0),
                        "elementary_workers": r.get("Major Occ_Elementary workers", 0),
                    }
            
            elif name == "employment_status":
                sex = r.get("Sex", "")
                if sex == "Total":
                    province_data[area_norm]["employment_status"] = {
                        "total": r.get("Total", 0),
                        "employee": r.get("Status_Employee", 0),
                        "employer": r.get("Status_Employer", 0),
                        "own_account": r.get("Status_Own account worker", 0),
                        "contributing_family": r.get("Status_Contributing family member", 0),
                    }
            
            elif name == "disability":
                cat = r.get("Category", "")
                if cat == "Total":
                    province_data[area_norm]["disability"] = {
                        "total_population": r.get("Total population", 0),
                        "without_disability": r.get("Population without disability", 0),
                        "physical": r.get("Physical", 0),
                        "low_vision": r.get("Low vision", 0),
                        "blind": r.get("Blind", 0),
                        "deaf": r.get("Deaf", 0),
                        "speech_impairment": r.get("Speech impairment", 0),
                        "psychosocial": r.get("Psycho-social disabililty", 0),
                        "intellectual": r.get("Intelle- ctual disability", 0),
                        "multiple": r.get("Multiple disability", 0),
                    }
            
            elif name == "migration":
                cat = r.get("Category", "")
                if cat == "Total":
                    province_data[area_norm]["migration"] = {
                        "total_migrated": r.get("Total", 0),
                        "less_than_1_year": r.get("Less than 1 year", 0),
                        "1_4_years": r.get("1 - 4 years", 0),
                        "5_9_years": r.get("5 - 9 years", 0),
                        "10_24_years": r.get("10 - 24 years", 0),
                        "25_49_years": r.get("25 - 49 years", 0),
                        "more_than_50_years": r.get("More than 50 years", 0),
                    }
            
            elif name == "fertility":
                cat = r.get("Category", "")
                if cat == "Total":
                    province_data[area_norm]["fertility"] = {
                        "ever_married_female_15_49": r.get("Total ever married female", 0),
                        "age_15_19": r.get("15 - 19", 0),
                        "age_20_24": r.get("20 - 24", 0),
                        "age_25_29": r.get("25 - 29", 0),
                        "age_30_34": r.get("30 - 34", 0),
                        "age_35_39": r.get("35 - 39", 0),
                        "age_40_44": r.get("40 - 44", 0),
                        "age_45_49": r.get("45 - 49", 0),
                    }
            
            elif name == "age_by_province":
                cat = r.get("Category", "")
                age = r.get("Area and  five years age group", "")
                if cat == "Total" and age == "All Ages":
                    province_data[area_norm]["population_summary"] = {
                        "total": r.get("Total_Number", 0),
                        "male": r.get("Male_Number", 0),
                        "female": r.get("Female_Number", 0),
                    }
        
        time.sleep(0.5)
    
    print(f"\n  Total provinces collected: {len(province_data)}")
    return province_data


def download_district_household_data():
    """Download district-level household data (absentees, deaths, assets)."""
    print("\n" + "=" * 60)
    print("PHASE 3: District-level household data")
    print("=" * 60)
    
    household_data = {}
    
    for name, rid in DISTRICT_HOUSEHOLD_RESOURCES.items():
        print(f"\n  Downloading: {name} ({rid[:8]}...)")
        records, fields = fetch_all_records(rid)
        print(f"    Got {len(records)} records")
        
        for record in records:
            r = clean_record(record)
            area = r.get("prov_dist", r.get("Prov_dist", r.get("dist", r.get("Area", "")))).strip()
            if not area or area in ("Nepal", ""):
                continue
            
            if area not in household_data:
                household_data[area] = {}
            
            if name == "absentee_abroad":
                household_data[area]["absentee_abroad"] = {
                    "households_with_absentee": r.get("Household with at list one absentee",
                        r.get("Household with at lest one absentee", 0)),
                    "total_absent": r.get("Total", 0),
                    "absent_male": r.get("Abs_pop_Male", r.get("Male", 0)),
                    "absent_female": r.get("Abs_pop_Female", r.get("Female", 0)),
                }
            
            elif name == "absent_by_country":
                sex = r.get("sex", r.get("Sex", ""))
                age = r.get("Age Group", "")
                if str(sex).lower() == "total" and age == "All Ages":
                    household_data[area]["absent_by_country"] = {
                        "total": r.get("Total", 0),
                        "india": r.get("India", 0),
                        "saarc": r.get("SAARC", 0),
                        "asean": r.get("ASEAN", 0),
                        "middle_east": r.get("Middle East", 0),
                        "other_asian": r.get("Other Asian", 0),
                        "european": r.get("European Country", 0),
                        "north_american": r.get("North American", 0),
                    }
            
            elif name == "absent_by_reason":
                sex = r.get("Sex", "")
                age = r.get("Age Group", "")
                if sex == "Total" and age == "All Ages":
                    household_data[area]["absent_by_reason"] = {
                        "total": r.get("Total", 0),
                        "salary_wage": r.get("Salary/wage", 0),
                        "trade_business": r.get("Trade/business", 0),
                        "study_training": r.get("Study/training", 0),
                        "seeking_job": r.get("Seeking job", 0),
                        "dependent": r.get("Dependent", 0),
                    }
            
            elif name == "death_causes":
                sex = r.get("Sex", "")
                age = r.get("Age Group (years)", "")
                if sex == "Total" and age == "All Ages":
                    household_data[area]["death_causes"] = {
                        "total_deaths": r.get("Total", 0),
                        "communicable_disease": r.get("Communicable Disease", 0),
                        "non_communicable_disease": r.get("Non-Communicable disease", 0),
                        "road_accident": r.get("Road Accident", 0),
                        "other_accident": r.get("Other Accident", 0),
                        "pregnancy_related": r.get("Pregnancy Related", 0),
                        "crime": r.get("Crime", 0),
                        "suicide": r.get("Sucide", 0),
                        "natural_disaster": r.get("Natural Disaster", 0),
                    }
            
            elif name == "deaths_age_sex":
                age = r.get("Age Group (years)", "")
                if age == "All Ages":
                    household_data[area]["deaths_by_sex"] = {
                        "male": r.get("Number of Deaths_Male", r.get("Male", 0)),
                        "female": r.get("Number of Deaths_Female", r.get("Female", 0)),
                    }
            
            elif name == "maternal_deaths":
                age = r.get("Age Group", "")
                if age == "Total":
                    household_data[area]["maternal_deaths"] = {
                        "pregnancy": r.get("Status at Death_Pregnancy", r.get("Pregnancy", 0)),
                        "delivery": r.get("Status at Death_Delivery", r.get("Delivery", 0)),
                        "within_6_weeks": r.get("Status at Death_Within 6 weeks of delivery",
                            r.get("Within 6 weeks of delivery", 0)),
                        "other": r.get("Status at Death_Other", r.get("Other", 0)),
                    }
            
            elif name == "household_assets":
                household_data[area]["household_assets"] = {
                    "without_any": r.get("Without any amenities/assets", 0),
                    "at_least_one": r.get("At least one amenity/ asset",
                        r.get("At least one amenity/asset", 0)),
                    "radio": r.get("Radio", 0),
                    "television": r.get("Television", 0),
                    "mobile_ordinary": r.get("Mobile phone (ordinary)", 0),
                    "mobile_smart": r.get("Mobile phone (smart)", 0),
                    "computer_laptop": r.get("Computer/Laptop", r.get("Computer/ Laptop", 0)),
                    "internet": r.get("Internet", 0),
                    "car_jeep": r.get("Car/jeep/van", r.get("Car/jeep/ van", 0)),
                    "motorcycle": r.get("Motor cycle/scooter", 0),
                    "bicycle": r.get("Bicycle", 0),
                    "refrigerator": r.get("Refrigerator", 0),
                }
            
            elif name == "female_assets":
                household_data[area]["female_asset_ownership"] = {
                    "housing_only": r.get("Housing_unit_only", r.get("Housing unit only", 0)),
                    "land_only": r.get("Land_only", r.get("Land only", 0)),
                    "both_housing_land": r.get("Both_housing_ unit_&_land",
                        r.get("Both (housing unit & land)", 0)),
                    "neither": r.get("Neither housing unit nor land", 0),
                }
            
            elif name == "housing_ownership_dist":
                household_data[area]["housing_ownership"] = {
                    "owned": r.get("Owned", 0),
                    "rented": r.get("Rented", 0),
                    "institutional": r.get("Institutional", r.get("Institutional*", 0)),
                    "other": r.get("Other", 0),
                }
            
            elif name == "enterprise_by_sex":
                household_data[area]["small_enterprise"] = {
                    "without_enterprise": r.get("Number_of_households_without_ any_ smal_scale_enterprise",
                        r.get("Number of households without any small scale enterprise", 0)),
                    "cottage_male": r.get("Cottage_industry_Male", r.get("Cott_Male", r.get("cott_ind_Male", 0))),
                    "cottage_female": r.get("Cottage_industry_Female", r.get("Cott_Female", r.get("cott_ind_Female", 0))),
                    "trade_male": r.get("Trade_business_Male", r.get("Trad_Male", 0)),
                    "trade_female": r.get("Trade_business_female", r.get("Trad_Female", 0)),
                    "service_male": r.get("Service_Male", r.get("Ser_Male", 0)),
                    "service_female": r.get("Service_Female", r.get("Ser_Female", 0)),
                }
        
        time.sleep(0.5)
    
    print(f"\n  Total areas collected: {len(household_data)}")
    return household_data


def download_ward_data():
    """Download ward-level housing data (6,744 rows per resource)."""
    print("\n" + "=" * 60)
    print("PHASE 4: Ward-level housing data")
    print("=" * 60)
    
    ward_data = {}
    
    for name, rid in WARD_RESOURCES.items():
        print(f"\n  Downloading: {name} ({rid[:8]}...)")
        records, fields = fetch_all_records(rid)
        print(f"    Got {len(records)} records")
        
        for record in records:
            r = clean_record(record)
            ward_code = str(r.get("Ward Codes", ""))
            local_level = r.get("Local level", "")
            
            if not ward_code:
                continue
            
            if ward_code not in ward_data:
                ward_data[ward_code] = {
                    "local_level": local_level,
                    "ward_code": ward_code,
                    "housing": {}
                }
            
            total = r.get("Total", r.get("Total Household", 0))
            
            if name == "foundation":
                ward_data[ward_code]["housing"]["foundation"] = {
                    "total": total,
                    "mud_bonded": r.get("Mud  bonded bricks/ stone", 0),
                    "cement_bonded": r.get("Cement  bonded bricks/ stone", 0),
                    "rcc_pillars": r.get("Reinforced Cement Concrete with pillars", 0),
                    "wooden_pillars": r.get("Wooden pillars", 0),
                    "other": r.get("Other", 0),
                }
            elif name == "ownership":
                ward_data[ward_code]["housing"]["ownership"] = {
                    "total": total,
                    "owned": r.get("Owned", 0),
                    "rented": r.get("Rented", 0),
                    "institutional": r.get("institutional", r.get("Institutional", 0)),
                    "other": r.get("Other", 0),
                }
            elif name == "roof":
                ward_data[ward_code]["housing"]["roof"] = {
                    "total": total,
                    "mud_bonded": r.get("Mud  bonded bricks/ stone", 0),
                    "cement_bonded": r.get("Cement  bonded bricks/ stone", 0),
                    "rcc_pillars": r.get("Reinforced Cement Concrete with pillars", 0),
                    "wooden_pillars": r.get("Wooden pillars", 0),
                    "other": r.get("Other", 0),
                }
            elif name == "floor":
                ward_data[ward_code]["housing"]["floor"] = {
                    "total": total,
                    "mud": r.get("Mud's Floor", r.get("Mud", 0)),
                    "wooden_bamboo": r.get("Wooden plank/ bamboo Floor", r.get("Wooden plank/bamboo", 0)),
                    "brick_stone": r.get("Bricks/stone Floor", r.get("Bricks/stone", 0)),
                    "ceramic_tile": r.get("Ceramic tile floor", r.get("Ceramic tile", 0)),
                    "cemented": r.get("Cemented Floor", r.get("Cemented", 0)),
                    "other": r.get("Other Type of floor", r.get("Other", 0)),
                }
            elif name == "drinking_water":
                ward_data[ward_code]["housing"]["drinking_water"] = {
                    "total": total,
                    "tap_within": r.get("Use Tap/piped water (within premises) for drinking",
                        r.get("Tap/piped water (within premises)", 0)),
                    "tap_outside": r.get("Use Tap/piped water (outside premises) for drinking",
                        r.get("Tap/piped water (outside premises)", 0)),
                    "tubewell": r.get("Use Tubewell / handpump for drinking",
                        r.get("Tubewell/handpump", 0)),
                    "covered_well": r.get("Use Covered well/kuwa for drinking",
                        r.get("Covered well/kuwa", 0)),
                    "spout_water": r.get("Use Spout water for drinking",
                        r.get("Spout water", 0)),
                    "river_stream": r.get("Use  River /stream for drinking",
                        r.get("River/stream", 0)),
                    "jar_bottle": r.get("Use Jar / bottle for drinking",
                        r.get("Jar/bottle", 0)),
                    "other": r.get("Use Other sources for drinking",
                        r.get("Other", 0)),
                }
            elif name == "cooking_fuel":
                ward_data[ward_code]["housing"]["cooking_fuel"] = {
                    "total": total,
                    "wood": r.get("Wood as a fuel\nfirewood", r.get("Wood", 0)),
                    "lpg": r.get("Liquefied Petroleum gas as a fuel",
                        r.get("Liquefied Petroleum Gas", 0)),
                    "electricity": r.get("Electricity as a fuel",
                        r.get("Electricity", 0)),
                    "cow_dung": r.get("Cow dung as a fuel", r.get("Cow dung", 0)),
                    "biogas": r.get("Bio gas as a fuel", r.get("Bio gas", 0)),
                    "kerosene": r.get("Kerosene as a fuel", r.get("Kerosene", 0)),
                    "other": r.get("Others Sources of Fuel", r.get("Other", 0)),
                }
            elif name == "toilet":
                ward_data[ward_code]["housing"]["toilet"] = {
                    "total": total,
                    "flush_public_sewerage": r.get("Flush toilet (public sewerage)", 0),
                    "flush_septic_tank": r.get("Flush toilet (septic tank)", 0),
                    "pit_toilet": r.get("Pit toilet", 0),
                    "public_toilet": r.get("Public toilet", 0),
                    "without_toilet": r.get("Without toilet facility", 0),
                }
        
        time.sleep(0.5)
    
    print(f"\n  Total wards collected: {len(ward_data)}")
    return ward_data


def download_national_data():
    """Download national-level benchmarking data."""
    print("\n" + "=" * 60)
    print("PHASE 5: National benchmarking data")
    print("=" * 60)
    
    national = {}
    
    for name, rid in NATIONAL_RESOURCES.items():
        print(f"\n  Downloading: {name} ({rid[:8]}...)")
        records, fields = fetch_all_records(rid)
        print(f"    Got {len(records)} records")
        
        if name == "age_national":
            age_groups = {}
            for r in records:
                r = clean_record(r)
                age = r.get("Age Group", "")
                if age and age != "All Ages":
                    age_groups[age] = {
                        "total": r.get("Number", 0),
                        "male": r.get("Male Number", 0),
                        "female": r.get("Female Number", 0),
                    }
            national["age_distribution"] = age_groups
        
        elif name == "marital_status":
            for r in records:
                r = clean_record(r)
                sex = r.get("Sex", "")
                if sex == "Total":
                    national["marital_status"] = {
                        "total": r.get("Total", 0),
                        "never_married": r.get("Never married", 0),
                        "married": r.get("Married", 0),
                        "widow_widower": r.get("Widow/ widower", 0),
                        "divorced": r.get("Divorced", 0),
                        "separated": r.get("Separated", 0),
                    }
        
        elif name == "population_urban_rural":
            for r in records:
                r = clean_record(r)
                area = r.get("Area", "")
                if area == "Nepal":
                    national["total_population"] = {
                        "total": r.get("Total", 0),
                        "male": r.get("Male", 0),
                        "female": r.get("Female", 0),
                    }
                elif "Urban" in area:
                    national["urban_population"] = {
                        "total": r.get("Total", 0),
                        "male": r.get("Male", 0),
                        "female": r.get("Female", 0),
                    }
                elif "Rural" in area:
                    national["rural_population"] = {
                        "total": r.get("Total", 0),
                        "male": r.get("Male", 0),
                        "female": r.get("Female", 0),
                    }
        
        time.sleep(0.5)
    
    return national


# ---------------------------------------------------------------------------
# MERGE & SAVE
# ---------------------------------------------------------------------------

def merge_data(district_data, province_data, household_data, ward_data, national):
    """Merge province data into districts and combine household data."""
    
    # Merge province data into districts
    for dist_name, dist in district_data.items():
        prov = dist.get("province", "Unknown")
        if prov in province_data:
            dist["province_data"] = province_data[prov]
    
    # Merge household data into districts (matching by area name)
    for area_name, hh_data in household_data.items():
        # Try direct match
        if area_name in district_data:
            district_data[area_name]["household_data"] = hh_data
        else:
            # Try matching with province prefix stripped
            for dist_name in district_data:
                if dist_name.lower() == area_name.lower():
                    district_data[dist_name]["household_data"] = hh_data
                    break
    
    # Build final output
    output = {
        "metadata": {
            "source": "NSO DataStore API (data.nsonepal.gov.np)",
            "census": "National Population and Housing Census (NPHC) 2021",
            "downloaded_at": datetime.now().isoformat(),
            "description": "Census data organized for election analytics. District data includes demographics, education, employment, migration, and health. Ward data includes housing indicators."
        },
        "national": national,
        "district_data": district_data,
        "ward_data": ward_data,
    }
    
    return output


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print("NSO Census Data Downloader for Election Analytics")
    print("=" * 60)
    print(f"Output: {OUTPUT_FILE}")
    print(f"Started: {datetime.now()}")
    
    # Phase 1: District demographics
    district_data = download_district_data()
    
    # Phase 2: Province data
    province_data = download_province_data()
    
    # Phase 3: District household data
    household_data = download_district_household_data()
    
    # Phase 4: Ward-level housing
    ward_data = download_ward_data()
    
    # Phase 5: National benchmarks
    national = download_national_data()
    
    # Merge and save
    print("\n" + "=" * 60)
    print("PHASE 6: Merging and saving")
    print("=" * 60)
    
    output = merge_data(district_data, province_data, household_data, ward_data, national)
    
    # Ensure output directory exists
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    file_size = OUTPUT_FILE.stat().st_size
    print(f"\n  Saved to: {OUTPUT_FILE}")
    print(f"  File size: {file_size / 1024:.1f} KB")
    print(f"  Districts: {len(output['district_data'])}")
    print(f"  Wards: {len(output['ward_data'])}")
    print(f"\nCompleted: {datetime.now()}")


if __name__ == "__main__":
    main()

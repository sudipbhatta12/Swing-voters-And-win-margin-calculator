#!/usr/bin/env python3
"""
Census Data Loader & Mapper
============================
Loads 9 ward-level census CSVs (NPHC 2021) and maps local-level names
from constituency JSONs to census data. Provides aggregated SES indicators
per constituency.
"""
import csv
import os
from pathlib import Path

# ─── PATHS ──────────────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
CENSUS_DIR = SCRIPT_DIR.parent.parent / "nepal-census-data"

# ─── LOCAL-LEVEL NAME OVERRIDES ─────────────────────────────────────────────
# Maps constituency short names to census full names for the 212 mismatches
_NAME_OVERRIDES = {
    "Aadarsha": "Aadarsha Gaunpalika",
    "Aadarsha Kotwal": "Aadarshawal Gaunpalika",
    "Aairawati": "Airawati Gaunpalika",
    "Aalital": "Alital Gaunpalika",
    "Aamachhodingmo": "Aamchowk Gaunpalika",
    "Aanbu Khaireni": "Aanbukhaireni Gaunpalika",
    "Aathabisakot": "Aathabis Nagarpalika",
    "Aatharai": "Aathrai Gaunpalika",
    "Aatharai Tribeni": "Aathrai Tribeni Gaunpalika",
    "Aathbis": "Aathbiskot Nagarpalika",
    "Agnisair Krishna Sabaran": "Agnisair Krishna Savaran Gaunpalika",
    "Aiselukharka": "Aiselukhark Gaunpalika",
    "Ajayameru": "Ajayameru Gaunpalika",
    "Arjun Choupari": "Arjunchaupari Gaunpalika",
    "Badi Kedar": "Badikedar Gaunpalika",
    "Bagachour": "Bagchaur Nagarpalika",
    "Baganaskali": "Bakaiya Gaunpalika",
    "Bahrabise": "Bahrabise Nagarpalika",
    "Bahudarmai": "Bahudaramai Nagarpalika",
    "Balan-Bihul": "Balan Bihul Gaunpalika",
    "Balawa": "Balawa Gaunpalika",
    "Balephi": "Balefi Gaunpalika",
    "Banagad Kupinde": "Banagadkupinda Gaunpalika",
    "Bangalachuli": "Bangalachuli Gaunpalika",
    "Banphikot": "Banfikot Gaunpalika",
    "Bansgadhi": "Bansgadhi Nagarpalika",
    "Baraha Pokhari": "Barahapokhari Gaunpalika",
    "Barahachhetra": "Barahachhetra Nagarpalika",
    "Barahatal": "Barahtal Gaunpalika",
    "Barpak Sulikot": "Sulikot Gaunpalika",
    "Baudikali": "Baudikali Gaunpalika",
    "Belouri": "Belauri Nagarpalika",
    "Bensishahar": "Besishahar Nagarpalika",
    "Bhageshwor": "Bhagawatimai Gaunpalika",
    "Bheri Malika": "Bheri Nagarpalika",
    "Bhimsenthapa": "Bhimsen Gaunpalika",
    "Bhokraha Narsingh": "Bhokraha Gaunpalika",
    "Bhoome": "Bhume Gaunpalika",
    "Bhumikasthan": "Bhumekasthan Nagarpalika",
    "Binayi Tribeni": "Binayee Tribeni Gaunpalika",
    "Bitthadchir": "Bithadchir Gaunpalika",
    "Bogatan Phudsil": "Bogtan Phudsiling Gaunpalika",
    "Boudhimai": "Baudhimai Nagarpalika",
    "Brahmapuri": "Bramhapuri Gaunpalika",
    "Budhanilkhantha": "BudhaNilakantha Nagarpalika",
    "Chainapur": "Chainpur Nagarpalika",
    "Chauri Deurali": "Chaurideurali Gaunpalika",
    "Chhabis Pathibhara": "Chabispathivera Gaunpalika",
    "Chhatrakot": "Chatrakot Gaunpalika",
    "Chishankhu Gadhi": "Chisankhugadhi Gaunpalika",
    "Choutara Sangachowkgadhi": "Chautara SangachokGadhi Nagarpalika",
    "Chumanubri": "Chum Nubri Gaunpalika",
    "Dasharathchand": "Dasharathchanda Nagarpalika",
    "Dewahi Gonahi": "Dewahhi Gonahi Nagarpalika",
    "Dewangunj": "Dewanganj Gaunpalika",
    "Dhanakaul": "Dhankaul Gaunpalika",
    "Dhanapalthan": "Dhanpalthan Gaunpalika",
    "Dhangadhimai": "DhangadhiMai Nagarpalika",
    "Dhanushadham": "Dhanusadham Nagarpalika",
    "Dhawalagiri": "Dhaulagiri Gaunpalika",
    "Dhunibenshi": "Dhunibesi Nagarpalika",
    "Diktel Rupakot Majhuwagadhi": "Rupakot Majhuwagadhi Nagarpalika",
    "Dipayal Silgadhi": "Dipayal Silgadi Nagarpalika",
    "Diprung Chuichumma": "Diprung Gaunpalika",
    "Dogada Kedar": "Dogadakedar Gaunpalika",
    "Dudhapokhari": "Dudhpokhari Gaunpalika",
    "Duhun": "Dunhu Gaunpalika",
    "Dupcheshwor": "Dupcheshwar Gaunpalika",
    "Durga Bhagawati": "Durga Bhagwati Gaunpalika",
    "Ekadara": "Ekdanra Gaunpalika",
    "Fakfokathum": "Fakphokthum Gaunpalika",
    "Gadhimai": "GadhiMai Nagarpalika",
    "Galchhi": "Galchi Gaunpalika",
    "Ganga Jamuna": "Gangajamuna Gaunpalika",
    "Gangadev": "Gangadev Gaunpalika",
    "Ganyapdhura": "Ganayapdhura Gaunpalika",
    "Gauradaha": "Gauradhaha Nagarpalika",
    "Gharpajhong": "Gharapjhong Gaunpalika",
    "Ghyanglekha": "Ghanglekh Gaunpalika",
    "Gulmi Durbar": "Gulmidarbar Gaunpalika",
    "Hariharpurgaghi": "Hariharpurgadhi Gaunpalika",
    "Harinagar": "Harinagara Gaunpalika",
    "Hilihan": "Hilihang Gaunpalika",
    "Ichchha Kamana": "Ichchhyakamana Gaunpalika",
    "Indrawoti": "Indrawati Gaunpalika",
    "Jagannath": "Jagarnathpur Gaunpalika",
    "Jaleshwor": "Jaleswor Nagarpalika",
    "Janak Nandini": "Janaknandani Gaunpalika",
    "Janakpurdham": "Janakpur Upamahanagarpalika",
    "Jante Dhunga": "Jantedhunga Gaunpalika",
    "Jayaprithbi": "JayaPrithivi Nagarpalika",
    "Jhimaruk": "Jhimruk Gaunpalika",
    "K.I. Singh": "K I Singh Gaunpalika",
    "Kabilashi": "Kabilasi Nagarpalika",
    "Kachanakawal": "Kachankawal Gaunpalika",
    "Kageshwori Manahara": "Kageshwori Manahora Nagarpalika",
    "Kali Gandaki": "Kaligandaki Gaunpalika",
    "Kalinchowk": "Kalinchok Gaunpalika",
    "Kamal bazar": "Kamalbazar Nagarpalika",
    "Kamalamai": "KamalaMai Nagarpalika",
    "Kanaka Sundari": "Kanakasundari Gaunpalika",
    "Kathekhola": "Kanthekhola Gaunpalika",
    "Kedarsyun": "Kedarseu Gaunpalika",
    "Kepilasgadhi": "Kepilasagadhi Gaunpalika",
    "Khandabari": "Khandbari Nagarpalika",
    "Khandadevi": "Khadadevi Gaunpalika",
    "Khaniyabas": "Khaniyabash Gaunpalika",
    "Khaptad Chhanna": "Khaptadchhanna Gaunpalika",
    "Khaptad Chhededaha": "Chhededaha Gaunpalika",
    "Khiji Demba": "Khijidemba Gaunpalika",
    "Khumbu Pasanglhamu": "Khumbupasanglahmu Gaunpalika",
    "Kumakh": "Kummayak Gaunpalika",
    "Kwhola Sothar": "Kwholasothar Gaunpalika",
    "Lamki Chuha": "Lamkichuha Nagarpalika",
    "Laxminiya": "Lakshminiya Gaunpalika",
    "Lekabeshi": "Lekbeshi Nagarpalika",
    "Likhu Pike": "Likhupike Gaunpalika",
    "Likhu Tamakoshi": "Tamakoshi Gaunpalika",
    "Lisankhu Pakhar": "Lisangkhu Pakhar Gaunpalika",
    "Madhya Bindu": "Madhyabindu Nagarpalika",
    "Madhya Nepal": "MadhyaNepal Nagarpalika",
    "Mahadewa": "Mahadeva Gaunpalika",
    "Mahagadhimai": "MahagadhiMai Nagarpalika",
    "Maharajganj": "Maharajgunj Nagarpalika",
    "Mai Jogmai": "Maijogmai Gaunpalika",
    "Malikarjun": "Malikaarjun Gaunpalika",
    "Manang Ngisyang": "Manang Disyang Gaunpalika",
    "Manara Shisawa": "Manra Siswa Nagarpalika",
    "Mandan Deupur": "Mandandeupur Nagarpalika",
    "Mapya Dudhkoshi": "Dudhkoshi Gaunpalika",
    "Marshyangdi": "Marsyangdi Gaunpalika",
    "Melanchi": "Melamchi Nagarpalika",
    "Menchhayayem": "Menchayam Gaunpalika",
    "Mugumakarmarog": "Mugum Karmarong Gaunpalika",
    "Mukhiyapatti Musaharmiya": "Mukhiyapatti Musarmiya Gaunpalika",
    "Myagang": "Myagde Gaunpalika",
    "Nalgad": "Nalgad Nagarpalika",
    "Narpa Bhumi": "Narphu Gaunpalika",
    "Nason": "Nashong Gaunpalika",
    "Necha Salyan": "Nechasalyan Gaunpalika",
    "Nepalganj": "Nepalgunj Upamahanagarpalika",
    "Netrawati Dabjong": "Netrawati Gaunpalika",
    "Nijagadh": "Nijgadh Nagarpalika",
    "Nilkhantha": "Nilakantha Nagarpalika",
    "Om Satiya": "Omsatiya Gaunpalika",
    "Pachal Jharana": "Pachaljharana Gaunpalika",
    "Paiyu": "Painyu Gaunpalika",
    "Pakaha Mainpur": "Pakahamainpur Gaunpalika",
    "Palhinandan": "Palhi Nandan Gaunpalika",
    "Panchapuri": "Panchpuri Nagarpalika",
    "Panchdebal Binayak": "Panchadewal Binayak Nagarpalika",
    "Pancheshwor": "Pancheshwar Gaunpalika",
    "Parawanipur": "Parwanipur Gaunpalika",
    "Pariwartan": "Pariwartan Gaunpalika",
    "Patarasi": "Patrasi Gaunpalika",
    "Paterwa Sugauli": "Paterwasugauli Gaunpalika",
    "Pathari Shanishchare": "Patahrishanishchare Nagarpalika",
    "Pathivara Yangwarak": "Yangwarak Gaunpalika",
    "Pauwa Dunma": "Pauwadungma Gaunpalika",
    "Phaktanlung": "Phaktanglung Gaunpalika",
    "Pipara": "Pipra Gaunpalika",
    "Pokhara": "Pokhara Lekhnath Mahanagarpalika",
    "Pratapapur": "Pratappur Gaunpalika",
    "Puchaundi": "Purchaudi Nagarpalika",
    "Purbichouki": "Purbichauki Gaunpalika",
    "Putha Uttanganga": "Putha Uttarganga Gaunpalika",
    "Rajgadh": "Rajgadh Gaunpalika",
    "Ram Gopalpur": "Ramgopalpur Nagarpalika",
    "Ratuwamai": "RatuwaMai Nagarpalika",
    "Rawa Besi": "Rawabesi Gaunpalika",
    "Runtigadhi": "Runtigadi Gaunpalika",
    "Sakhuwa Nankarkatti": "Sakhuwanankarkatti Gaunpalika",
    "Sakhuwa Prasauni": "SakhuwaPrasauni Gaunpalika",
    "Salpa Silichho": "Salpasilichho Gaunpalika",
    "Sanibheri": "Sani Bheri Gaunpalika",
    "Satyawoti": "Satyawati Gaunpalika",
    "Shahid Lakhan": "Sahid Lakhan Gaunpalika",
    "Shahidbhumi": "Buddhabhumi Nagarpalika",
    "Shahidnagar": "Sahidnagar Nagarpalika",
    "Shailung": "Sailung Gaunpalika",
    "Shitaganga": "Sitganga Nagarpalika",
    "Shivalaya": "Shiwalaya Gaunpalika",
    "Shivasatakshi": "Shivasataxi Nagarpalika",
    "Shuddhodhan": "Suddhodhan Gaunpalika",
    "Shuva Kalika": "Shuvakalika Gaunpalika",
    "Siddha Kumakh": "Siddhalek Gaunpalika",
    "Simroungadh": "Simraungadh Nagarpalika",
    "Siranchowk": "Siranchok Gaunpalika",
    "Sirijanga": "Sirijangha Gaunpalika",
    "Solu Dhudhakunda": "Solududhakunda Nagarpalika",
    "Subarna": "Suwarna Gaunpalika",
    "Sunawal": "Sunwal Nagarpalika",
    "Sunil Smriti": "Sunilsmriti Gaunpalika",
    "Swamikartik Khapar": "Swami Kartik Gaunpalika",
    "Sworgadwari": "Sworgadwary Nagarpalika",
    "Tamankhola": "Taman Khola Gaunpalika",
    "Tarakhola": "Tara Khola Gaunpalika",
    "Temkemaiyum": "Tyamkemaiyung Gaunpalika",
    "Thulibheri": "Thuli Bheri Nagarpalika",
    "Thulung Dudhkoshi": "Dudhkoshi Gaunpalika",
    "Tilagupha": "Tilagufa Nagarpalika",
    "Tilottama": "Tillotama Nagarpalika",
    "Turmakhand": "Turmakhad Gaunpalika",
    "Urlabari": "Uralabari Nagarpalika",
    "Varagung Muktichhetra": "Barhagaun Muktikhsetra Gaunpalika",
    "Walling": "Waling Nagarpalika",
    "Yamunamai": "Yemunamai Gaunpalika",
    "Yangbarak": "Yangwarak Gaunpalika",
    "Yasodhara": "Yashodhara Gaunpalika",
    "Ruruchhetra": "Ruru Gaunpalika",
    # Limchunbung and Lo Ghekar Damodarkunda are very remote gaunpalikas
    # not separately listed in census ward-level data; will gracefully skip
}

# ─── CENSUS CSV DEFINITIONS ────────────────────────────────────────────────
# Column indices for each CSV type (header is row 2, col 0=Local level, col 1=Ward Code)
CENSUS_FILES = {
    "cooking_fuel": {
        "file": "cooking-fuel.csv",
        "indicators": {
            "total": 2, "wood": 3, "lpg": 4, "electricity": 5,
            "cow_dung": 6, "biogas": 7, "kerosene": 8, "others": 9,
        },
    },
    "roof_type": {
        "file": "roof-type.csv",
        "indicators": {
            # [2]=Total [3]=Mud bonded [4]=Cement bonded [5]=RCC [6]=Wooden [7]=Other
            "total": 2, "mud_bonded": 3, "cement_bonded": 4,
            "rcc": 5, "wooden": 6, "others": 7,
        },
    },
    "lighting": {
        "file": "lighting.csv",
        "indicators": {
            "total": 2, "electricity": 3, "solar": 4, "kerosene": 5,
            "biogas": 6, "others": 7,
        },
    },
    "drinking_water": {
        "file": "drinking-water.csv",
        "indicators": {
            # [2]=Total [3]=Tap within [4]=Tap outside [5]=Tubewell [6]=Covered well
            # [7]=Uncovered well [8]=Spout [9]=River [10]=Jar [11]=Other
            "total": 2, "tap_within": 3, "tap_outside": 4, "tubewell": 5,
            "covered_well": 6, "uncovered_well": 7, "spout": 8,
            "river_stream": 9, "jar_bottle": 10, "others": 11,
        },
    },
    "toilet": {
        "file": "toilet.csv",
        "indicators": {
            # [2]=Total [3]=Flush(sewerage) [4]=Flush(septic) [5]=Pit [6]=Public [7]=No toilet
            "total": 2, "flush_sewerage": 3, "flush_septic": 4,
            "pit": 5, "public": 6, "no_toilet": 7,
        },
    },
    "ownership": {
        "file": "ownership.csv",
        "indicators": {
            "total": 2, "owned": 3, "rented": 4, "institutional": 5,
            "others": 6,
        },
    },
    # outer-walls.csv has incorrect headers (same as ownership), skip for now
    "floor_type": {
        "file": "floor-type.csv",
        "indicators": {
            # [2]=Total [3]=Mud [4]=Wood/bamboo [5]=Brick/stone [6]=Ceramic [7]=Cement [8]=Other
            "total": 2, "mud": 3, "wood_bamboo": 4, "brick_stone": 5,
            "ceramic": 6, "cement": 7, "others": 8,
        },
    },
    "foundation": {
        "file": "foundation.csv",
        "indicators": {
            # [2]=Total [3]=Mud bonded [4]=Cement bonded [5]=RCC [6]=Wooden [7]=Other
            "total": 2, "mud_bonded": 3, "cement_bonded": 4,
            "rcc": 5, "wooden": 6, "others": 7,
        },
    },
}


def _safe_int(s):
    """Parse a string to int, returning 0 on failure."""
    try:
        return int(str(s).replace(",", "").strip())
    except (ValueError, TypeError):
        return 0


def _normalize_ll_name(raw_name):
    """Strip all suffix types (Nepali & English) to get the base local-level name."""
    n = raw_name.strip()
    # Nepali suffixes (Longest to shortest)
    for s in [" Upamahanagarpalika", " Mahanagarpalika", " Nagarpalika", " Gaunpalika"]:
        n = n.replace(s, "")
    # English suffixes (Longest to shortest)
    for s in [" Sub-Metropolitan City", " Sub-Metropolitian City", " Metropolitan City",
              " Metropolitian City", " Rural Municipality", " Municipality"]:
        n = n.replace(s, "")
    return n.strip()


def load_all_census_data():
    """
    Load all ward-level census CSVs and return a nested dict:
       { census_type: { base_ll_name: { ward_num: { indicator: value } } } }

    base_ll_name is normalized (all suffixes stripped).
    Ward numbers are extracted from the ward code column (last 2 digits).
    """
    if not CENSUS_DIR.exists():
        print(f"  ⚠ Census data directory not found: {CENSUS_DIR}")
        return {}

    all_data = {}  # type -> base_name -> ward_num -> {indicator: value}

    for census_type, info in CENSUS_FILES.items():
        filepath = CENSUS_DIR / info["file"]
        if not filepath.exists():
            print(f"  ⚠ Census file not found: {filepath.name}")
            continue

        type_data = {}  # base_name -> ward_num -> {indicator: value}
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader)  # skip title row

            for row in reader:
                if not row or not row[0].strip():
                    continue
                raw_name = row[0].strip()
                # Skip header row that may appear in middle of file
                if raw_name == "Local level":
                    continue
                base_name = _normalize_ll_name(raw_name)

                # Extract ward number from ward code (last 2 digits)
                ward_code = row[1].strip() if len(row) > 1 else ""
                try:
                    ward_num = int(ward_code) % 100
                except (ValueError, TypeError):
                    ward_num = 0

                if base_name not in type_data:
                    type_data[base_name] = {}
                if ward_num not in type_data[base_name]:
                    type_data[base_name][ward_num] = {k: 0 for k in info["indicators"]}

                for ind_name, col_idx in info["indicators"].items():
                    if col_idx < len(row):
                        type_data[base_name][ward_num][ind_name] += _safe_int(row[col_idx])

        all_data[census_type] = type_data

    return all_data


def _resolve_ll_name(const_ll_name):
    """Resolve a constituency local-level name to a normalized base name."""
    # 1. Check overrides first — resolve to base name
    if const_ll_name in _NAME_OVERRIDES:
        return _normalize_ll_name(_NAME_OVERRIDES[const_ll_name])
    # 2. Already a base name — just return it
    return const_ll_name


def get_census_data(local_levels, all_data, ward_filter=None):
    """
    Get aggregated census data for a constituency's local levels.

    Args:
        local_levels: list of English local level names
        all_data: nested dict from load_all_census_data()
        ward_filter: optional dict { eng_ll_name: set_of_ward_nums }
            When provided, only census wards in the set are summed for that LL.
            LLs not in ward_filter have ALL their wards summed.

    Returns a dict with per-type census data plus calculated percentages.
    """
    result = {}
    matched = []
    unmatched = []

    for census_type in CENSUS_FILES:
        result[census_type] = {}
        for ind in CENSUS_FILES[census_type]["indicators"]:
            result[census_type][ind] = 0

    for ll in local_levels:
        if not isinstance(ll, str):
            continue
        base_name = _resolve_ll_name(ll)
        # Determine ward filter for this LL
        allowed_wards = ward_filter.get(ll) if ward_filter else None
        # Check if this base_name exists in any census type
        found = False
        for census_type in CENSUS_FILES:
            type_data = all_data.get(census_type, {})
            if base_name in type_data:
                found = True
                ward_data = type_data[base_name]  # { ward_num: { indicator: value } }
                for ward_num, indicators in ward_data.items():
                    if allowed_wards is not None and ward_num not in allowed_wards:
                        continue  # Skip wards not in this constituency
                    for ind, val in indicators.items():
                        result[census_type][ind] += val
        if found:
            matched.append(ll)
        else:
            unmatched.append(ll)

    result["matched_lls"] = matched
    result["unmatched_lls"] = unmatched

    # Calculate key percentages
    pct = {}
    cf = result.get("cooking_fuel", {})
    cf_total = cf.get("total", 0) or 1
    pct["lpg_pct"] = round(100 * cf.get("lpg", 0) / cf_total, 1)
    pct["wood_pct"] = round(100 * cf.get("wood", 0) / cf_total, 1)
    pct["electricity_fuel_pct"] = round(100 * cf.get("electricity", 0) / cf_total, 1)
    pct["biogas_pct"] = round(100 * cf.get("biogas", 0) / cf_total, 1)

    rt = result.get("roof_type", {})
    rt_total = rt.get("total", 0) or 1
    pct["rcc_roof_pct"] = round(100 * rt.get("rcc", 0) / rt_total, 1)
    pct["cement_roof_pct"] = round(100 * rt.get("cement_bonded", 0) / rt_total, 1)
    pct["modern_roof_pct"] = round(100 * (rt.get("rcc", 0) + rt.get("cement_bonded", 0)) / rt_total, 1)

    lt = result.get("lighting", {})
    lt_total = lt.get("total", 0) or 1
    pct["electricity_light_pct"] = round(100 * lt.get("electricity", 0) / lt_total, 1)
    pct["solar_pct"] = round(100 * lt.get("solar", 0) / lt_total, 1)

    dw = result.get("drinking_water", {})
    dw_total = dw.get("total", 0) or 1
    piped_total = dw.get("tap_within", 0) + dw.get("tap_outside", 0)
    pct["piped_water_pct"] = round(100 * piped_total / dw_total, 1)

    tl = result.get("toilet", {})
    tl_total = tl.get("total", 0) or 1
    flush_total = tl.get("flush_sewerage", 0) + tl.get("flush_septic", 0)
    pct["flush_toilet_pct"] = round(100 * flush_total / tl_total, 1)
    pct["no_toilet_pct"] = round(100 * tl.get("no_toilet", 0) / tl_total, 1)

    ow = result.get("ownership", {})
    ow_total = ow.get("total", 0) or 1
    pct["owned_pct"] = round(100 * ow.get("owned", 0) / ow_total, 1)
    pct["rented_pct"] = round(100 * ow.get("rented", 0) / ow_total, 1)

    fl = result.get("floor_type", {})
    fl_total = fl.get("total", 0) or 1
    pct["cement_floor_pct"] = round(100 * (fl.get("cement", 0) + fl.get("ceramic", 0)) / fl_total, 1)
    pct["mud_floor_pct"] = round(100 * fl.get("mud", 0) / fl_total, 1)

    fn = result.get("foundation", {})
    fn_total = fn.get("total", 0) or 1
    pct["rcc_foundation_pct"] = round(100 * (fn.get("rcc", 0) + fn.get("cement_bonded", 0)) / fn_total, 1)

    # SES classification based on urbanization proxies
    lpg = pct["lpg_pct"]
    modern_roof = pct["modern_roof_pct"]
    elec = pct["electricity_light_pct"]
    flush = pct["flush_toilet_pct"]
    if lpg >= 60 and modern_roof >= 30 and flush >= 40:
        pct["ses_class"] = "Urban"
    elif lpg >= 30 or modern_roof >= 15:
        pct["ses_class"] = "Semi-Urban"
    else:
        pct["ses_class"] = "Rural"

    result["pct"] = pct
    result["households"] = cf_total

    return result


# ─── QUICK TEST ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Loading census data...")
    all_data = load_all_census_data()
    print(f"  Loaded {len(all_data)} census types")
    for t, d in all_data.items():
        print(f"    {t}: {len(d)} local levels")
    print()

    # Test with Chitawan-1 local levels
    test_lls = ["Bharatpur", "Khairahani"]
    result = get_census_data(test_lls, all_data)
    pct = result["pct"]
    print(f"Test: Chitawan-1 ({test_lls})")
    print(f"  Matched: {result['matched_lls']}")
    print(f"  Unmatched: {result['unmatched_lls']}")
    print(f"  Households: {result['households']:,}")
    print(f"  LPG: {pct['lpg_pct']}%, Wood: {pct['wood_pct']}%")
    print(f"  RCC Roof: {pct['rcc_roof_pct']}%, Modern Roof: {pct['modern_roof_pct']}%")
    print(f"  Electricity: {pct['electricity_light_pct']}%")
    print(f"  Piped Water: {pct['piped_water_pct']}%")
    print(f"  Flush Toilet: {pct['flush_toilet_pct']}%, No Toilet: {pct['no_toilet_pct']}%")
    print(f"  Cement/Ceramic Floor: {pct['cement_floor_pct']}%, Mud Floor: {pct['mud_floor_pct']}%")
    print(f"  SES: {pct['ses_class']}")

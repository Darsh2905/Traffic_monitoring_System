"""
Seed database with comprehensive global vehicle data, violations, stolen vehicles,
cameras, and watchlist entries.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import (
    engine, Base, SessionLocal,
    StolenVehicle, Violation, Account, VehicleRecord, Camera, Watchlist
)
from backend.plate_formats import detect_country
from backend.auth import get_password_hash

# ── Vehicle Records ──────────────────────────────────────────────────────────
VEHICLE_RECORDS = [
    # ── India – Karnataka ────────────────────────────────────────────────────
    {"plate": "KA01MF1234", "make": "Maruti Suzuki", "model": "Swift", "variant": "ZXI+",
     "year": 2021, "color": "Pearl Arctic White", "fuel_type": "Petrol", "engine_cc": 1197,
     "body_type": "Hatchback", "transmission": "Manual",
     "owner_name": "Amit Sharma", "owner_phone": "+91-9876543210",
     "owner_email": "amit.sharma@email.com", "owner_address": "12 MG Road, Bengaluru 560001",
     "owner_nid": "KA-DL-0020210045678",
     "insurance_company": "HDFC Ergo", "insurance_policy": "HDR2021001234",
     "insurance_expiry": "2026-06-15", "insurance_valid": True,
     "mot_expiry": "2026-06-15", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2021-06-15", "registration_expiry": "2036-06-14",
     "chassis_number": "MA3FJEB1S00154321", "engine_number": "K12N1234567",
     "country_code": "IN", "country_name": "India"},

    {"plate": "KA05HK4567", "make": "Hyundai", "model": "Creta", "variant": "SX(O)",
     "year": 2022, "color": "Fiery Red", "fuel_type": "Diesel", "engine_cc": 1493,
     "body_type": "SUV", "transmission": "Automatic",
     "owner_name": "Priya Nair", "owner_phone": "+91-9845123456",
     "owner_email": "priya.nair@gmail.com", "owner_address": "45 Indiranagar, Bengaluru 560038",
     "owner_nid": "KA-DL-0020220098765",
     "insurance_company": "ICICI Lombard", "insurance_policy": "ICL2022045678",
     "insurance_expiry": "2025-08-20", "insurance_valid": False,
     "mot_expiry": "2027-08-20", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2022-08-20", "registration_expiry": "2037-08-19",
     "chassis_number": "MALA851CBNM123456", "engine_number": "D15A1234567",
     "country_code": "IN", "country_name": "India"},

    {"plate": "KA04EF7890", "make": "Tata Motors", "model": "Nexon", "variant": "XZ+ Dark",
     "year": 2023, "color": "Pristine White", "fuel_type": "Electric", "engine_cc": 0,
     "body_type": "SUV", "transmission": "Automatic",
     "owner_name": "Rohan Desai", "owner_phone": "+91-9900112233",
     "owner_email": "rohan.desai@tcs.com", "owner_address": "78 HSR Layout, Bengaluru 560102",
     "owner_nid": "KA-DL-0020230156789",
     "insurance_company": "Bajaj Allianz", "insurance_policy": "BAJ2023067890",
     "insurance_expiry": "2027-01-10", "insurance_valid": True,
     "mot_expiry": "2028-01-10", "mot_valid": True,
     "tax_due_date": "2027-03-31", "tax_paid": True, "emission_class": "Zero Emission",
     "registration_date": "2023-01-10", "registration_expiry": "2038-01-09",
     "chassis_number": "MAT618842N1B34567", "engine_number": "EV3PHEV34567",
     "country_code": "IN", "country_name": "India"},

    # ── India – Maharashtra ──────────────────────────────────────────────────
    {"plate": "MH12AB5678", "make": "Honda", "model": "City", "variant": "ZX CVT",
     "year": 2020, "color": "Lunar Silver Metallic", "fuel_type": "Petrol", "engine_cc": 1498,
     "body_type": "Sedan", "transmission": "CVT",
     "owner_name": "Vikram Joshi", "owner_phone": "+91-9823456789",
     "owner_email": "vikram.joshi@infosys.com", "owner_address": "34 Baner, Pune 411045",
     "owner_nid": "MH-DL-0020200023456",
     "insurance_company": "New India Assurance", "insurance_policy": "NIA2020023456",
     "insurance_expiry": "2025-03-22", "insurance_valid": False,
     "mot_expiry": "2025-03-22", "mot_valid": False,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2020-03-22", "registration_expiry": "2035-03-21",
     "chassis_number": "MAKGM665ALM567890", "engine_number": "L15B5A67890",
     "country_code": "IN", "country_name": "India"},

    {"plate": "MH04CD9012", "make": "Mahindra", "model": "Thar", "variant": "LX 4WD Hard Top",
     "year": 2021, "color": "Aquamarine", "fuel_type": "Diesel", "engine_cc": 2184,
     "body_type": "SUV", "transmission": "Manual",
     "owner_name": "Suresh Patil", "owner_phone": "+91-9767890123",
     "owner_email": "suresh.patil@wipro.com", "owner_address": "56 Koregaon Park, Pune 411001",
     "owner_nid": "MH-DL-0020210167890",
     "insurance_company": "United India Insurance", "insurance_policy": "UII2021056789",
     "insurance_expiry": "2026-09-15", "insurance_valid": True,
     "mot_expiry": "2026-09-15", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2021-09-15", "registration_expiry": "2036-09-14",
     "chassis_number": "MA1WD2GCXM1234567", "engine_number": "MHK100T234567",
     "country_code": "IN", "country_name": "India"},

    {"plate": "MH14GH3456", "make": "Toyota", "model": "Innova Crysta", "variant": "2.4 ZX MT",
     "year": 2019, "color": "Avant-Garde Bronze", "fuel_type": "Diesel", "engine_cc": 2393,
     "body_type": "MPV", "transmission": "Manual",
     "owner_name": "Anita Mehta", "owner_phone": "+91-9876012345",
     "owner_email": "anita.mehta@gmail.com", "owner_address": "89 Juhu, Mumbai 400049",
     "owner_nid": "MH-DL-0020190278901",
     "insurance_company": "HDFC Ergo", "insurance_policy": "HDR2019089012",
     "insurance_expiry": "2024-12-10", "insurance_valid": False,
     "mot_expiry": "2024-12-10", "mot_valid": False,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS4",
     "registration_date": "2019-12-10", "registration_expiry": "2034-12-09",
     "chassis_number": "MBJF64800K0012345", "engine_number": "2KD1234567",
     "country_code": "IN", "country_name": "India"},

    # ── India – Delhi ────────────────────────────────────────────────────────
    {"plate": "DL01AB2345", "make": "Kia", "model": "Seltos", "variant": "HTX Plus",
     "year": 2022, "color": "Gravity Grey", "fuel_type": "Petrol", "engine_cc": 1353,
     "body_type": "SUV", "transmission": "DCT",
     "owner_name": "Rajat Kapoor", "owner_phone": "+91-9810012345",
     "owner_email": "rajat.kapoor@amazon.com", "owner_address": "10 Vasant Vihar, New Delhi 110057",
     "owner_nid": "DL-DL-0020220101234",
     "insurance_company": "Bajaj Allianz", "insurance_policy": "BAJ2022101234",
     "insurance_expiry": "2026-04-20", "insurance_valid": True,
     "mot_expiry": "2027-04-20", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2022-04-20", "registration_expiry": "2037-04-19",
     "chassis_number": "MALCM51BXNM567890", "engine_number": "G4FJ1234567",
     "country_code": "IN", "country_name": "India"},

    {"plate": "DL4CAF1234", "make": "Maruti Suzuki", "model": "Baleno", "variant": "Alpha AMT",
     "year": 2020, "color": "Nexa Blue", "fuel_type": "Petrol", "engine_cc": 1197,
     "body_type": "Hatchback", "transmission": "Automatic",
     "owner_name": "Neha Singh", "owner_phone": "+91-9811234567",
     "owner_email": "neha.singh@flipkart.com", "owner_address": "23 Defence Colony, New Delhi 110024",
     "owner_nid": "DL-DL-0020200023456",
     "insurance_company": "ICICI Lombard", "insurance_policy": "ICL2020023456",
     "insurance_expiry": "2025-11-30", "insurance_valid": False,
     "mot_expiry": "2025-11-30", "mot_valid": False,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2020-11-30", "registration_expiry": "2035-11-29",
     "chassis_number": "MA3FWEB1S00234567", "engine_number": "K12N2345678",
     "country_code": "IN", "country_name": "India"},

    {"plate": "DL8CKR5678", "make": "Hyundai", "model": "Verna", "variant": "SX Turbo",
     "year": 2023, "color": "Atlas White", "fuel_type": "Petrol", "engine_cc": 998,
     "body_type": "Sedan", "transmission": "DCT",
     "owner_name": "Arjun Malhotra", "owner_phone": "+91-9987654321",
     "owner_email": "arjun.malhotra@microsoft.com", "owner_address": "67 Hauz Khas, New Delhi 110016",
     "owner_nid": "DL-DL-0020230267890",
     "insurance_company": "New India Assurance", "insurance_policy": "NIA2023067890",
     "insurance_expiry": "2027-07-08", "insurance_valid": True,
     "mot_expiry": "2028-07-08", "mot_valid": True,
     "tax_due_date": "2027-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2023-07-08", "registration_expiry": "2038-07-07",
     "chassis_number": "MALA851XPNM234567", "engine_number": "G3LC1234567",
     "country_code": "IN", "country_name": "India"},

    # ── India – Tamil Nadu ───────────────────────────────────────────────────
    {"plate": "TN09CJ5678", "make": "Toyota", "model": "Camry", "variant": "Hybrid",
     "year": 2021, "color": "Platinum White Pearl", "fuel_type": "Hybrid", "engine_cc": 2487,
     "body_type": "Sedan", "transmission": "CVT",
     "owner_name": "Krishnaswamy Iyer", "owner_phone": "+91-9444123456",
     "owner_email": "k.iyer@tataconsultancy.com", "owner_address": "12 Boat Club, Chennai 600028",
     "owner_nid": "TN-DL-0020210134567",
     "insurance_company": "HDFC Ergo", "insurance_policy": "HDR2021134567",
     "insurance_expiry": "2026-02-14", "insurance_valid": True,
     "mot_expiry": "2026-02-14", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2021-02-14", "registration_expiry": "2036-02-13",
     "chassis_number": "MBJF67800L0345678", "engine_number": "2AR1234567",
     "country_code": "IN", "country_name": "India"},

    {"plate": "TN22BK9012", "make": "Ford", "model": "EcoSport", "variant": "Titanium+ S",
     "year": 2018, "color": "Canyon Ridge", "fuel_type": "Diesel", "engine_cc": 1498,
     "body_type": "SUV", "transmission": "Manual",
     "owner_name": "Lakshmi Rajan", "owner_phone": "+91-9500890123",
     "owner_email": "lakshmi.rajan@hcl.com", "owner_address": "34 Anna Nagar, Chennai 600040",
     "owner_nid": "TN-DL-0020180245678",
     "insurance_company": "Bajaj Allianz", "insurance_policy": "BAJ2018245678",
     "insurance_expiry": "2024-08-30", "insurance_valid": False,
     "mot_expiry": "2024-08-30", "mot_valid": False,
     "tax_due_date": "2026-03-31", "tax_paid": False, "emission_class": "BS4",
     "registration_date": "2018-08-30", "registration_expiry": "2033-08-29",
     "chassis_number": "MAJB2DFE3JBJ12345", "engine_number": "P9J1234567",
     "country_code": "IN", "country_name": "India",
     "notes": "Tax overdue since March 2024. Outstanding dues: ₹4,500."},

    # ── India – Uttar Pradesh ─────────────────────────────────────────────────
    {"plate": "UP32GT1234", "make": "Maruti Suzuki", "model": "WagonR", "variant": "VXI+",
     "year": 2022, "color": "Magma Grey", "fuel_type": "CNG", "engine_cc": 1197,
     "body_type": "Hatchback", "transmission": "Manual",
     "owner_name": "Devendra Pandey", "owner_phone": "+91-9721345678",
     "owner_email": "devendra.pandey@gmail.com", "owner_address": "45 Civil Lines, Lucknow 226001",
     "owner_nid": "UP-DL-0020220312345",
     "insurance_company": "United India Insurance", "insurance_policy": "UII2022312345",
     "insurance_expiry": "2026-05-10", "insurance_valid": True,
     "mot_expiry": "2027-05-10", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2022-05-10", "registration_expiry": "2037-05-09",
     "chassis_number": "MA3EWDE1S00456789", "engine_number": "K12N3456789",
     "country_code": "IN", "country_name": "India"},

    {"plate": "UP14BN5678", "make": "Bajaj", "model": "RE Auto", "variant": "CNG",
     "year": 2019, "color": "Yellow/Black", "fuel_type": "CNG", "engine_cc": 216,
     "body_type": "Three-Wheeler", "transmission": "Manual",
     "owner_name": "Ram Prasad Yadav", "owner_phone": "+91-9415678901",
     "owner_email": "ram.prasad@gmail.com", "owner_address": "23 Hazratganj, Lucknow 226001",
     "owner_nid": "UP-DL-0020190423456",
     "insurance_company": "New India Assurance", "insurance_policy": "NIA2019423456",
     "insurance_expiry": "2024-11-20", "insurance_valid": False,
     "mot_expiry": "2024-11-20", "mot_valid": False,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS4",
     "registration_date": "2019-11-20", "registration_expiry": "2034-11-19",
     "chassis_number": "MD2A21CZ8KCJ56789", "engine_number": "DJMCNGJ56789",
     "country_code": "IN", "country_name": "India"},

    # ── India – Gujarat ───────────────────────────────────────────────────────
    {"plate": "GJ05TK7890", "make": "Honda", "model": "Amaze", "variant": "S CVT",
     "year": 2021, "color": "Radiant Red Metallic", "fuel_type": "Petrol", "engine_cc": 1199,
     "body_type": "Sedan", "transmission": "CVT",
     "owner_name": "Bhavesh Shah", "owner_phone": "+91-9898567890",
     "owner_email": "bhavesh.shah@adani.com", "owner_address": "12 CG Road, Ahmedabad 380009",
     "owner_nid": "GJ-DL-0020210567890",
     "insurance_company": "ICICI Lombard", "insurance_policy": "ICL2021567890",
     "insurance_expiry": "2026-12-01", "insurance_valid": True,
     "mot_expiry": "2026-12-01", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2021-12-01", "registration_expiry": "2036-11-30",
     "chassis_number": "MAKGE888XLM678901", "engine_number": "L12B5B78901",
     "country_code": "IN", "country_name": "India"},

    # ── UK ────────────────────────────────────────────────────────────────────
    {"plate": "AB12CDE", "make": "Ford", "model": "Focus", "variant": "ST-Line X",
     "year": 2021, "color": "Frozen White", "fuel_type": "Petrol", "engine_cc": 1497,
     "body_type": "Hatchback", "transmission": "Automatic",
     "owner_name": "James Harrison", "owner_phone": "+44-7700900123",
     "owner_email": "james.harrison@gmail.com", "owner_address": "14 Baker Street, London W1U 3FB",
     "owner_nid": "HARJM801114JA9IZ",
     "insurance_company": "Direct Line", "insurance_policy": "DL2021123456",
     "insurance_expiry": "2026-03-15", "insurance_valid": True,
     "mot_expiry": "2026-01-20", "mot_valid": True,
     "tax_due_date": "2026-01-01", "tax_paid": True, "emission_class": "Euro 6",
     "registration_date": "2021-01-20", "registration_expiry": "N/A",
     "chassis_number": "WF0DXXGCDD1234567", "engine_number": "D4FA1234567",
     "country_code": "GB", "country_name": "United Kingdom"},

    {"plate": "SW61EAB", "make": "Vauxhall", "model": "Astra", "variant": "SRI",
     "year": 2011, "color": "Arden Blue", "fuel_type": "Diesel", "engine_cc": 1686,
     "body_type": "Hatchback", "transmission": "Manual",
     "owner_name": "Oliver Wright", "owner_phone": "+44-7700900456",
     "owner_email": "oliver.wright@nhs.net", "owner_address": "78 High Street, Bristol BS1 2EJ",
     "owner_nid": "WRIOP802214OL7EF",
     "insurance_company": "Aviva", "insurance_policy": "AV2011456789",
     "insurance_expiry": "2025-09-30", "insurance_valid": False,
     "mot_expiry": "2025-11-14", "mot_valid": False,
     "tax_due_date": "2025-10-01", "tax_paid": False, "emission_class": "Euro 5",
     "registration_date": "2011-09-30", "registration_expiry": "N/A",
     "chassis_number": "W0L000001B2345678", "engine_number": "A17DTJ2345678",
     "country_code": "GB", "country_name": "United Kingdom",
     "notes": "MOT expired. Insurance lapsed. Tax overdue. Multiple outstanding violations."},

    {"plate": "LK71TRF", "make": "BMW", "model": "3 Series", "variant": "320d M Sport",
     "year": 2021, "color": "Mineral Grey Metallic", "fuel_type": "Diesel", "engine_cc": 1995,
     "body_type": "Sedan", "transmission": "Automatic",
     "owner_name": "Sophie Clarke", "owner_phone": "+44-7700900789",
     "owner_email": "sophie.clarke@barclays.com", "owner_address": "34 Canary Wharf, London E14 5AB",
     "owner_nid": "CLASOP901022SO5IZ",
     "insurance_company": "Admiral", "insurance_policy": "ADM2021789012",
     "insurance_expiry": "2026-11-20", "insurance_valid": True,
     "mot_expiry": "2026-10-15", "mot_valid": True,
     "tax_due_date": "2026-11-01", "tax_paid": True, "emission_class": "Euro 6",
     "registration_date": "2021-10-15", "registration_expiry": "N/A",
     "chassis_number": "WBA5R11090G123456", "engine_number": "B47D20A123456",
     "country_code": "GB", "country_name": "United Kingdom"},

    {"plate": "YE20KJH", "make": "Mini", "model": "Cooper", "variant": "S JCW",
     "year": 2020, "color": "Chili Red", "fuel_type": "Petrol", "engine_cc": 1998,
     "body_type": "Hatchback", "transmission": "Manual",
     "owner_name": "Emma Thompson", "owner_phone": "+44-7700901234",
     "owner_email": "emma.thompson@bbc.co.uk", "owner_address": "22 Oxford Street, London W1D 2HN",
     "owner_nid": "THOEMM810315EM3IZ",
     "insurance_company": "LV=", "insurance_policy": "LV2020234567",
     "insurance_expiry": "2026-02-28", "insurance_valid": True,
     "mot_expiry": "2026-03-10", "mot_valid": True,
     "tax_due_date": "2026-03-01", "tax_paid": True, "emission_class": "Euro 6",
     "registration_date": "2020-03-10", "registration_expiry": "N/A",
     "chassis_number": "WMWMF110X01234567", "engine_number": "B48A20A234567",
     "country_code": "GB", "country_name": "United Kingdom"},

    {"plate": "PN19XZQ", "make": "Land Rover", "model": "Defender", "variant": "110 HSE",
     "year": 2019, "color": "Fuji White", "fuel_type": "Diesel", "engine_cc": 2997,
     "body_type": "SUV", "transmission": "Automatic",
     "owner_name": "William Foster", "owner_phone": "+44-7700902345",
     "owner_email": "william.foster@deloitte.com", "owner_address": "15 Grosvenor Square, London W1K 6JP",
     "owner_nid": "FOSWIM700715WI9IZ",
     "insurance_company": "Churchill", "insurance_policy": "CHU2019345678",
     "insurance_expiry": "2026-08-05", "insurance_valid": True,
     "mot_expiry": "2026-07-22", "mot_valid": True,
     "tax_due_date": "2026-08-01", "tax_paid": True, "emission_class": "Euro 6",
     "registration_date": "2019-07-22", "registration_expiry": "N/A",
     "chassis_number": "SALGA2AE8KA123456", "engine_number": "306DT123456",
     "country_code": "GB", "country_name": "United Kingdom"},

    {"plate": "CE72MNX", "make": "Jaguar", "model": "F-Type", "variant": "R-Dynamic P450",
     "year": 2022, "color": "British Racing Green", "fuel_type": "Petrol", "engine_cc": 2995,
     "body_type": "Coupe", "transmission": "Automatic",
     "owner_name": "Harry Pemberton", "owner_phone": "+44-7700903456",
     "owner_email": "h.pemberton@jpmorgan.com", "owner_address": "88 Kensington Palace Gdns, London W8 4QP",
     "owner_nid": "PEMHAL820415HA2IZ",
     "insurance_company": "Ageas", "insurance_policy": "AGA2022456789",
     "insurance_expiry": "2027-04-18", "insurance_valid": True,
     "mot_expiry": "2027-04-18", "mot_valid": True,
     "tax_due_date": "2027-04-01", "tax_paid": True, "emission_class": "Euro 6",
     "registration_date": "2022-04-18", "registration_expiry": "N/A",
     "chassis_number": "SAJAC4BF5NMK23456", "engine_number": "AJ200P1A23456",
     "country_code": "GB", "country_name": "United Kingdom"},

    # ── US ────────────────────────────────────────────────────────────────────
    {"plate": "7ABC234", "make": "Ford", "model": "F-150", "variant": "Lariat 4WD",
     "year": 2022, "color": "Carbonized Gray Metallic", "fuel_type": "Petrol", "engine_cc": 3497,
     "body_type": "Truck", "transmission": "Automatic",
     "owner_name": "James Kowalski", "owner_phone": "+1-310-555-0123",
     "owner_email": "james.kowalski@gmail.com", "owner_address": "1234 Sunset Blvd, Los Angeles, CA 90028",
     "owner_nid": "CA-DL-B9876543",
     "insurance_company": "State Farm", "insurance_policy": "SF2022123456789",
     "insurance_expiry": "2026-09-01", "insurance_valid": True,
     "mot_expiry": "2026-11-30", "mot_valid": True,
     "tax_due_date": "2026-09-01", "tax_paid": True, "emission_class": "SULEV",
     "registration_date": "2022-11-30", "registration_expiry": "2026-11-30",
     "chassis_number": "1FTFW1E83NFC12345", "engine_number": "EE3DW12345",
     "country_code": "US", "country_name": "United States"},

    {"plate": "ABC1234", "make": "Tesla", "model": "Model 3", "variant": "Long Range AWD",
     "year": 2023, "color": "Pearl White Multi-Coat", "fuel_type": "Electric", "engine_cc": 0,
     "body_type": "Sedan", "transmission": "Automatic",
     "owner_name": "Sarah Mitchell", "owner_phone": "+1-212-555-0187",
     "owner_email": "sarah.mitchell@google.com", "owner_address": "350 5th Ave, New York, NY 10118",
     "owner_nid": "NY-DL-123456789",
     "insurance_company": "Geico", "insurance_policy": "GEI2023234567890",
     "insurance_expiry": "2027-03-20", "insurance_valid": True,
     "mot_expiry": "2027-05-10", "mot_valid": True,
     "tax_due_date": "2026-05-01", "tax_paid": True, "emission_class": "Zero Emission",
     "registration_date": "2023-05-10", "registration_expiry": "2026-05-10",
     "chassis_number": "5YJ3E1EA0PF123456", "engine_number": "ELEC1234567",
     "country_code": "US", "country_name": "United States"},

    {"plate": "XY12345", "make": "Toyota", "model": "Camry", "variant": "SE Hybrid",
     "year": 2021, "color": "Midnight Black Metallic", "fuel_type": "Hybrid", "engine_cc": 2487,
     "body_type": "Sedan", "transmission": "CVT",
     "owner_name": "Michael Chen", "owner_phone": "+1-415-555-0192",
     "owner_email": "michael.chen@apple.com", "owner_address": "1 Infinite Loop, Cupertino, CA 95014",
     "owner_nid": "CA-DL-D4567890",
     "insurance_company": "Progressive", "insurance_policy": "PRO2021345678901",
     "insurance_expiry": "2025-07-15", "insurance_valid": False,
     "mot_expiry": "2026-04-30", "mot_valid": True,
     "tax_due_date": "2026-07-01", "tax_paid": True, "emission_class": "AT-PZEV",
     "registration_date": "2021-04-30", "registration_expiry": "2026-04-30",
     "chassis_number": "4T1C11BK7MU123456", "engine_number": "2AR1234567",
     "country_code": "US", "country_name": "United States"},

    # ── Germany ───────────────────────────────────────────────────────────────
    {"plate": "MUCXY23", "make": "BMW", "model": "5 Series", "variant": "530d xDrive",
     "year": 2021, "color": "Sophisto Grey Metallic", "fuel_type": "Diesel", "engine_cc": 2993,
     "body_type": "Sedan", "transmission": "Automatic",
     "owner_name": "Klaus Weber", "owner_phone": "+49-89-123456789",
     "owner_email": "k.weber@bmw.de", "owner_address": "Petuelring 130, 80788 München",
     "owner_nid": "DE-DL-B123456789",
     "insurance_company": "Allianz", "insurance_policy": "ALZ2021567890123",
     "insurance_expiry": "2026-12-31", "insurance_valid": True,
     "mot_expiry": "2026-10-15", "mot_valid": True,
     "tax_due_date": "2026-12-01", "tax_paid": True, "emission_class": "Euro 6",
     "registration_date": "2021-10-15", "registration_expiry": "N/A",
     "chassis_number": "WBAJS510000K23456", "engine_number": "B57D30A234567",
     "country_code": "DE", "country_name": "Germany"},

    {"plate": "BAB1234", "make": "Mercedes-Benz", "model": "C-Class", "variant": "C 300 AMG",
     "year": 2022, "color": "Obsidian Black Metallic", "fuel_type": "Petrol", "engine_cc": 1991,
     "body_type": "Sedan", "transmission": "Automatic",
     "owner_name": "Anna Müller", "owner_phone": "+49-30-987654321",
     "owner_email": "anna.mueller@siemens.com", "owner_address": "Siemensstadt, 13629 Berlin",
     "owner_nid": "DE-DL-C987654321",
     "insurance_company": "HUK-COBURG", "insurance_policy": "HUK2022678901234",
     "insurance_expiry": "2027-01-31", "insurance_valid": True,
     "mot_expiry": "2026-09-20", "mot_valid": True,
     "tax_due_date": "2027-01-01", "tax_paid": True, "emission_class": "Euro 6",
     "registration_date": "2022-09-20", "registration_expiry": "N/A",
     "chassis_number": "WDD2050452R345678", "engine_number": "M264E20123456",
     "country_code": "DE", "country_name": "Germany"},

    # ── Australia ─────────────────────────────────────────────────────────────
    {"plate": "AB12CD", "make": "Toyota", "model": "HiLux", "variant": "SR5 4x4",
     "year": 2020, "color": "Eclipse Black", "fuel_type": "Diesel", "engine_cc": 2755,
     "body_type": "Truck", "transmission": "Automatic",
     "owner_name": "Bruce Anderson", "owner_phone": "+61-4-00123456",
     "owner_email": "bruce.anderson@gmail.com.au", "owner_address": "24 George St, Sydney NSW 2000",
     "owner_nid": "NSW-DL-123456789",
     "insurance_company": "NRMA", "insurance_policy": "NRM2020789012345",
     "insurance_expiry": "2026-02-28", "insurance_valid": True,
     "mot_expiry": "2026-02-28", "mot_valid": True,
     "tax_due_date": "2026-01-01", "tax_paid": True, "emission_class": "Euro 5",
     "registration_date": "2020-02-28", "registration_expiry": "2026-02-28",
     "chassis_number": "MR0GX3ZG200123456", "engine_number": "1GD1234567",
     "country_code": "AU", "country_name": "Australia"},

    # ── Rajasthan ────────────────────────────────────────────────────────────
    {"plate": "RJ14DC3456", "make": "Maruti Suzuki", "model": "Ertiga", "variant": "ZXI Plus AT",
     "year": 2022, "color": "Prime Auburn Silver", "fuel_type": "CNG", "engine_cc": 1462,
     "body_type": "MPV", "transmission": "Automatic",
     "owner_name": "Vijay Singhvi", "owner_phone": "+91-9414567890",
     "owner_email": "vijay.singhvi@gmail.com", "owner_address": "56 Malviya Nagar, Jaipur 302017",
     "owner_nid": "RJ-DL-0020220456789",
     "insurance_company": "HDFC Ergo", "insurance_policy": "HDR2022456789",
     "insurance_expiry": "2026-07-25", "insurance_valid": True,
     "mot_expiry": "2027-07-25", "mot_valid": True,
     "tax_due_date": "2026-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2022-07-25", "registration_expiry": "2037-07-24",
     "chassis_number": "MA3FJHB1S00567890", "engine_number": "K15B5A67890",
     "country_code": "IN", "country_name": "India"},

    # ── West Bengal ───────────────────────────────────────────────────────────
    {"plate": "WB06AC7890", "make": "Tata Motors", "model": "Punch", "variant": "Accomplished AT",
     "year": 2023, "color": "Tornado Blue", "fuel_type": "Petrol", "engine_cc": 1199,
     "body_type": "Hatchback", "transmission": "Automatic",
     "owner_name": "Sanjay Bose", "owner_phone": "+91-9830678901",
     "owner_email": "sanjay.bose@gmail.com", "owner_address": "23 Park Street, Kolkata 700016",
     "owner_nid": "WB-DL-0020230678901",
     "insurance_company": "Bajaj Allianz", "insurance_policy": "BAJ2023678901",
     "insurance_expiry": "2027-03-18", "insurance_valid": True,
     "mot_expiry": "2028-03-18", "mot_valid": True,
     "tax_due_date": "2027-03-31", "tax_paid": True, "emission_class": "BS6",
     "registration_date": "2023-03-18", "registration_expiry": "2038-03-17",
     "chassis_number": "MAT616822P1B67890", "engine_number": "N12A1234567",
     "country_code": "IN", "country_name": "India"},
]

# ── Stolen Vehicles ──────────────────────────────────────────────────────────
STOLEN_VEHICLES = [
    # India
    {"plate": "KA01AB1234", "owner": "Rajesh Kumar", "phone": "+91-9844112233",
     "address": "45 Jayanagar, Bengaluru 560041",
     "case_id": "FIR-IN-KA-2024-001", "police_station": "Jayanagar PS, Bengaluru",
     "report_date": "2024-01-15", "vehicle_description": "Honda City Silver 2020",
     "reward_amount": 25000},
    {"plate": "MH02CD5678", "owner": "Priya Sharma", "phone": "+91-9823456780",
     "address": "12 Andheri West, Mumbai 400053",
     "case_id": "FIR-IN-MH-2024-002", "police_station": "Andheri (W) PS, Mumbai",
     "report_date": "2024-02-20", "vehicle_description": "Maruti Swift Red 2019",
     "reward_amount": 10000},
    {"plate": "DL7CKA4321", "owner": "Sunil Gupta", "phone": "+91-9811987654",
     "address": "78 Rohini Sector 3, New Delhi 110085",
     "case_id": "FIR-IN-DL-2024-003", "police_station": "Rohini PS, New Delhi",
     "report_date": "2024-03-10", "vehicle_description": "Hyundai i20 White 2021",
     "reward_amount": 15000},
    {"plate": "TN10AC2468", "owner": "Murugan Subramanian", "phone": "+91-9445678901",
     "address": "34 T Nagar, Chennai 600017",
     "case_id": "FIR-IN-TN-2024-004", "police_station": "T Nagar PS, Chennai",
     "report_date": "2024-01-28", "vehicle_description": "Hyundai Creta Blue 2022",
     "reward_amount": 20000},
    {"plate": "GJ01BP1357", "owner": "Jayesh Patel", "phone": "+91-9898123456",
     "address": "67 Navrangpura, Ahmedabad 380009",
     "case_id": "FIR-IN-GJ-2024-005", "police_station": "Navrangpura PS, Ahmedabad",
     "report_date": "2024-04-05", "vehicle_description": "Tata Nexon Black 2023",
     "reward_amount": 30000},
    {"plate": "KA03BD9876", "owner": "Meera Reddy", "phone": "+91-9845098765",
     "address": "23 Koramangala 5th Block, Bengaluru 560095",
     "case_id": "FIR-IN-KA-2024-006", "police_station": "Koramangala PS, Bengaluru",
     "report_date": "2024-05-12", "vehicle_description": "Maruti Baleno Blue 2021",
     "reward_amount": 12000},
    {"plate": "MH20EF3456", "owner": "Ashok Thakur", "phone": "+91-9767012345",
     "address": "90 Pimpri, Pune 411017",
     "case_id": "FIR-IN-MH-2024-007", "police_station": "Pimpri PS, Pune",
     "report_date": "2024-06-08", "vehicle_description": "Mahindra XUV700 White 2022",
     "reward_amount": 50000},
    {"plate": "UP16KM7654", "owner": "Rakesh Tiwari", "phone": "+91-9415234567",
     "address": "12 Gomti Nagar, Lucknow 226010",
     "case_id": "FIR-IN-UP-2024-008", "police_station": "Gomti Nagar PS, Lucknow",
     "report_date": "2024-07-22", "vehicle_description": "Kia Seltos Grey 2021",
     "reward_amount": 25000},
    # UK
    {"plate": "AB12CDE", "owner": "Oliver Twist", "phone": "+44-7700900321",
     "address": "78 High Street, Bristol BS1 2EJ",
     "case_id": "FIR-GB-2024-001", "police_station": "Met Police, London",
     "report_date": "2024-02-14", "vehicle_description": "Ford Focus White 2021",
     "reward_amount": 2000},
    {"plate": "MN14KRZ", "owner": "James Bond", "phone": "+44-7700900654",
     "address": "10 Downing Street, London SW1A 2AA",
     "case_id": "FIR-GB-2024-002", "police_station": "Westminster Police, London",
     "report_date": "2024-03-01", "vehicle_description": "Aston Martin DB11 Silver 2022",
     "reward_amount": 50000},
    {"plate": "RP65ZKJ", "owner": "Charlotte Evans", "phone": "+44-7700900987",
     "address": "34 Clifton, Bristol BS8 1NA",
     "case_id": "FIR-GB-2024-003", "police_station": "Avon & Somerset Police",
     "report_date": "2024-04-20", "vehicle_description": "Audi A4 Black 2020",
     "reward_amount": 3000},
    # US
    {"plate": "ABC1234", "owner": "John Doe", "phone": "+1-555-0123",
     "address": "555 Park Ave, New York, NY 10022",
     "case_id": "FIR-US-2024-001", "police_station": "NYPD 19th Precinct",
     "report_date": "2024-01-05", "vehicle_description": "Tesla Model 3 White 2023",
     "reward_amount": 5000},
    {"plate": "XY98765", "owner": "Maria Garcia", "phone": "+1-323-555-0187",
     "address": "1234 Hollywood Blvd, Los Angeles, CA 90028",
     "case_id": "FIR-US-2024-002", "police_station": "LAPD Hollywood Division",
     "report_date": "2024-02-28", "vehicle_description": "BMW M5 Black 2022",
     "reward_amount": 10000},
    # Germany
    {"plate": "MUCXY23", "owner": "Hans Müller", "phone": "+49-89-123456",
     "address": "Kaufingerstrasse 10, 80331 München",
     "case_id": "FIR-DE-2024-001", "police_station": "Polizeipräsidium München",
     "report_date": "2024-03-15", "vehicle_description": "BMW 5 Series Grey 2021",
     "reward_amount": 5000},
    # France
    {"plate": "AB123CD", "owner": "Pierre Dupont", "phone": "+33-1-23456789",
     "address": "10 Rue de Rivoli, 75001 Paris",
     "case_id": "FIR-FR-2024-001", "police_station": "Police Nationale Paris",
     "report_date": "2024-04-10", "vehicle_description": "Peugeot 508 Blue 2021",
     "reward_amount": 2000},
    # UAE
    {"plate": "12345", "owner": "Mohammed Al-Rashid", "phone": "+971-50-1234567",
     "address": "Sheikh Zayed Rd, Dubai",
     "case_id": "FIR-AE-2024-001", "police_station": "Dubai Police HQ",
     "report_date": "2024-05-01", "vehicle_description": "Lamborghini Urus Yellow 2023",
     "reward_amount": 100000},
    # South Africa
    {"plate": "CA123456", "owner": "Thabo Nkosi", "phone": "+27-21-5551234",
     "address": "Long Street, Cape Town 8001",
     "case_id": "FIR-ZA-2024-001", "police_station": "Cape Town Central Police",
     "report_date": "2024-06-15", "vehicle_description": "Toyota Land Cruiser White 2022",
     "reward_amount": 15000},
    # Australia
    {"plate": "AB12CD", "owner": "Bruce Davidson", "phone": "+61-2-55551234",
     "address": "123 George St, Sydney NSW 2000",
     "case_id": "FIR-AU-2024-001", "police_station": "NSW Police, Sydney City",
     "report_date": "2024-07-01", "vehicle_description": "Toyota HiLux Black 2020",
     "reward_amount": 5000},
    # More Indian plates
    {"plate": "RJ14EB5555", "owner": "Shankar Sharma", "phone": "+91-9414987654",
     "address": "89 Vaishali Nagar, Jaipur 302021",
     "case_id": "FIR-IN-RJ-2024-001", "police_station": "Vaishali Nagar PS, Jaipur",
     "report_date": "2024-08-10", "vehicle_description": "Maruti Ertiga Silver 2021",
     "reward_amount": 18000},
    {"plate": "WB02MK6789", "owner": "Dipankar Chatterjee", "phone": "+91-9830987654",
     "address": "56 Salt Lake, Kolkata 700064",
     "case_id": "FIR-IN-WB-2024-001", "police_station": "Salt Lake PS, Kolkata",
     "report_date": "2024-09-05", "vehicle_description": "Honda Jazz Blue 2020",
     "reward_amount": 14000},
]

# ── Violations ───────────────────────────────────────────────────────────────
VIOLATIONS = [
    {"type": "Speeding",               "section": "Sec 183 MVA",  "fine_amount": 2000,  "severity": 7,  "points": 3,  "description": "Driving beyond the prescribed speed limit for the road type.",                   "repeat_fine": 4000},
    {"type": "Signal Jumping",         "section": "Sec 119 MVA",  "fine_amount": 5000,  "severity": 8,  "points": 4,  "description": "Driving through a red traffic signal.",                                        "repeat_fine": 10000},
    {"type": "Wrong Lane Driving",     "section": "Sec 184 MVA",  "fine_amount": 1000,  "severity": 5,  "points": 2,  "description": "Driving in the wrong lane or against traffic.",                               "repeat_fine": 2000},
    {"type": "No Helmet",              "section": "Sec 129 MVA",  "fine_amount": 1500,  "severity": 6,  "points": 1,  "description": "Two-wheeler rider or pillion not wearing an approved helmet.",                  "repeat_fine": 3000},
    {"type": "Drunk Driving",          "section": "Sec 185 MVA",  "fine_amount": 10000, "severity": 10, "points": 8,  "description": "Driving under the influence of alcohol (BAC > 30mg/100ml).",                   "repeat_fine": 15000},
    {"type": "Using Mobile Phone",     "section": "Sec 177 MVA",  "fine_amount": 2000,  "severity": 7,  "points": 3,  "description": "Using a handheld mobile device while driving.",                              "repeat_fine": 5000},
    {"type": "No Seatbelt",            "section": "Sec 138(3) MVA","fine_amount": 1000, "severity": 5,  "points": 1,  "description": "Driver or front passenger not wearing a seatbelt.",                          "repeat_fine": 2000},
    {"type": "Expired Insurance",      "section": "Sec 196 MVA",  "fine_amount": 2000,  "severity": 8,  "points": 5,  "description": "Driving a vehicle without valid third-party insurance.",                       "repeat_fine": 4000},
    {"type": "No Registration",        "section": "Sec 39 MVA",   "fine_amount": 5000,  "severity": 7,  "points": 3,  "description": "Driving without a valid registration certificate.",                           "repeat_fine": 10000},
    {"type": "Expired Pollution Cert", "section": "Sec 190(2) MVA","fine_amount": 1000, "severity": 5,  "points": 1,  "description": "Driving without a valid Pollution Under Control (PUC) certificate.",          "repeat_fine": 2000},
    {"type": "Triple Riding",          "section": "Sec 128(1) MVA","fine_amount": 1000, "severity": 5,  "points": 2,  "description": "More than two persons riding a two-wheeler simultaneously.",                  "repeat_fine": 2000},
    {"type": "Overloading",            "section": "Sec 194 MVA",  "fine_amount": 20000, "severity": 8,  "points": 4,  "description": "Carrying load/passengers beyond vehicle's permitted capacity.",               "repeat_fine": 25000},
    {"type": "No Parking",             "section": "Sec 122 MVA",  "fine_amount": 500,   "severity": 3,  "points": 0,  "description": "Parking in a no-parking zone, obstructing traffic or emergency access.",       "repeat_fine": 1000},
    {"type": "Expired Driving Licence","section": "Sec 3 MVA",    "fine_amount": 5000,  "severity": 7,  "points": 3,  "description": "Driving with an expired or invalid driving licence.",                         "repeat_fine": 10000},
    {"type": "Rash Driving",           "section": "Sec 184 MVA",  "fine_amount": 5000,  "severity": 9,  "points": 6,  "description": "Reckless, negligent, or dangerous driving endangering public safety.",         "repeat_fine": 10000},
]

# ── Cameras ──────────────────────────────────────────────────────────────────
CAMERAS = [
    {"name": "NH-48 Highway Checkpoint",
     "location": "National Highway 48 Entry", "street_address": "NH-48, Bengaluru Bypass Rd",
     "latitude": 12.9716, "longitude": 77.5946, "camera_type": "fixed",
     "status": "online", "direction": "NE", "speed_limit": 100,
     "installed_at": "2022-06-01",
     "notes": "High-speed ANPR camera at highway entry. 24x7 operation."},
    {"name": "City Centre Junction",
     "location": "MG Road & Brigade Road Junction", "street_address": "MG Road, Bengaluru 560001",
     "latitude": 12.9752, "longitude": 77.6072, "camera_type": "fixed",
     "status": "online", "direction": "S", "speed_limit": 40,
     "installed_at": "2021-03-15",
     "notes": "High-traffic urban intersection. Average 2000+ vehicles/hour peak."},
    {"name": "Airport Entry Gate",
     "location": "KIAL Airport Access Road", "street_address": "Kempegowda Intl Airport, Bengaluru",
     "latitude": 13.1986, "longitude": 77.7066, "camera_type": "fixed",
     "status": "online", "direction": "W", "speed_limit": 30,
     "installed_at": "2020-11-01",
     "notes": "Security checkpoint — all vehicles logged."},
    {"name": "Industrial Zone Gate",
     "location": "Electronic City Phase 1", "street_address": "Electronics City, Bengaluru 560100",
     "latitude": 12.8456, "longitude": 77.6603, "camera_type": "fixed",
     "status": "maintenance", "direction": "N", "speed_limit": 30,
     "installed_at": "2023-01-10",
     "notes": "Camera undergoing scheduled maintenance. Back online 2026-04-15."},
    {"name": "Railway Station Plaza",
     "location": "Bengaluru City Railway Station", "street_address": "Basvangudi, Bengaluru 560023",
     "latitude": 12.9772, "longitude": 77.5733, "camera_type": "fixed",
     "status": "online", "direction": "E", "speed_limit": 20,
     "installed_at": "2022-09-20",
     "notes": "Monitors vehicles outside KSR railway station drop zone."},
]

# ── Watchlist ─────────────────────────────────────────────────────────────────
WATCHLIST = [
    {"plate": "KA09XY9999", "reason": "Suspected vehicle in armed robbery investigation",
     "category": "wanted", "added_by": "admin", "priority": 1,
     "notes": "Case # CR-2024-0892. Contact DCP if spotted."},
    {"plate": "MH01ZZ4321", "reason": "Vehicle linked to drug trafficking network",
     "category": "suspicious", "added_by": "admin", "priority": 2,
     "notes": "Narcotics Bureau Case #NCB-2024-112. DO NOT INTERCEPT — surveillance only."},
    {"plate": "DL3ABX8765", "reason": "Multiple toll evasion offences (12 incidents)",
     "category": "suspicious", "added_by": "admin", "priority": 5,
     "notes": "NHAI flagged for systematic toll evasion."},
    {"plate": "TN07CP1111", "reason": "Licence plate cloned — original owner cleared",
     "category": "suspicious", "added_by": "admin", "priority": 3,
     "notes": "Real plate belongs to legitimate owner. Cloned plate reported 2024-06-10."},
    {"plate": "LK71TRF", "reason": "Vehicle of interest — financial fraud investigation",
     "category": "wanted", "added_by": "admin", "priority": 2,
     "notes": "Met Police Case #MP-2024-00892. Approach with caution."},
    {"plate": "PN19XZQ", "reason": "VIP protection detail",
     "category": "VIP", "added_by": "admin", "priority": 8,
     "notes": "Authorised government vehicle. Expedite clearance, notify escort team."},
    {"plate": "GJ12CD3333", "reason": "Outstanding arrest warrant for owner",
     "category": "wanted", "added_by": "admin", "priority": 1,
     "notes": "Court warrant # CW-2024-5678. Detain and contact duty officer immediately."},
    {"plate": "UP18AK0007", "reason": "Diplomatic vehicle",
     "category": "diplomatic", "added_by": "admin", "priority": 9,
     "notes": "Embassy of France. Diplomatic immunity applies."},
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # ── Violations ─────────────────────────────────────────────────────────
        if db.query(Violation).count() == 0:
            for v in VIOLATIONS:
                db.add(Violation(**v))
            db.commit()
            print(f"✅ Seeded {len(VIOLATIONS)} violation types")
        else:
            print("ℹ️  Violations already present — skipping")

        # ── Stolen vehicles ────────────────────────────────────────────────────
        if db.query(StolenVehicle).count() == 0:
            for sv in STOLEN_VEHICLES:
                fmt = detect_country(sv["plate"])
                if fmt:
                    sv["country_code"] = sv.get("country_code") or fmt.country_code
                    sv["country_name"] = sv.get("country_name") or fmt.country_name
                    sv["continent"]    = fmt.continent
                db.add(StolenVehicle(**sv))
            db.commit()
            print(f"✅ Seeded {len(STOLEN_VEHICLES)} stolen vehicles")
        else:
            print("ℹ️  Stolen vehicles already present — skipping")

        # ── Vehicle records ────────────────────────────────────────────────────
        if db.query(VehicleRecord).count() == 0:
            for vr in VEHICLE_RECORDS:
                db.add(VehicleRecord(**vr))
            db.commit()
            print(f"✅ Seeded {len(VEHICLE_RECORDS)} vehicle records")
        else:
            print("ℹ️  Vehicle records already present — skipping")

        # ── Cameras ────────────────────────────────────────────────────────────
        if db.query(Camera).count() == 0:
            from datetime import datetime
            for cam in CAMERAS:
                db.add(Camera(**cam, last_heartbeat=datetime.utcnow()))
            db.commit()
            print(f"✅ Seeded {len(CAMERAS)} cameras")
        else:
            print("ℹ️  Cameras already present — skipping")

        # ── Watchlist ──────────────────────────────────────────────────────────
        if db.query(Watchlist).count() == 0:
            for w in WATCHLIST:
                db.add(Watchlist(**w))
            db.commit()
            print(f"✅ Seeded {len(WATCHLIST)} watchlist entries")
        else:
            print("ℹ️  Watchlist already present — skipping")

        # ── Accounts ───────────────────────────────────────────────────────────
        if db.query(Account).count() == 0:
            accounts = [
                Account(username="admin",   pwd_hash=get_password_hash("password123"),
                        role="admin",   full_name="System Administrator",
                        email="admin@anpr.gov.in", badge_number="ADM-001"),
                Account(username="officer1", pwd_hash=get_password_hash("officer123"),
                        role="officer", full_name="Inspector Arjun Verma",
                        email="arjun.verma@anpr.gov.in", badge_number="KA-INS-1042"),
                Account(username="officer2", pwd_hash=get_password_hash("officer123"),
                        role="officer", full_name="Sub-Inspector Pooja Rao",
                        email="pooja.rao@anpr.gov.in", badge_number="KA-SI-2218"),
            ]
            for acc in accounts:
                db.add(acc)
            db.commit()
            print(f"✅ Seeded {len(accounts)} user accounts")
        else:
            print("ℹ️  Accounts already present — skipping")

        print("✅ Database fully seeded and ready")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

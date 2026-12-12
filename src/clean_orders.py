"""Data cleaning and structural validation pipeline for retail_orders_raw.csv."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Optional

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_PATH = PROJECT_ROOT / "data" / "raw" / "retail_orders_raw.csv"
DEFAULT_CLEAN_PATH = PROJECT_ROOT / "data" / "clean" / "retail_orders_clean.csv"
DEFAULT_LOG_PATH = PROJECT_ROOT / "outputs" / "cleaning_log.csv"
DEFAULT_VALIDATION_PATH = PROJECT_ROOT / "outputs" / "validation_report.csv"


CITY_MAP: dict[str, str] = {
    "ahmedabad": "Ahmedabad",
    "bangalore": "Bengaluru",
    "baroda": "Vadodara",
    "bengaluru": "Bengaluru",
    "bhubaneswar": "Bhubaneswar",
    "bombay": "Mumbai",
    "calcutta": "Kolkata",
    "chandigarh": "Chandigarh",
    "chennai": "Chennai",
    "cochin": "Kochi",
    "coimbatore": "Coimbatore",
    "delhi": "Delhi",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyderabad": "Hyderabad",
    "indore": "Indore",
    "jaipur": "Jaipur",
    "kochi": "Kochi",
    "kolkata": "Kolkata",
    "lucknow": "Lucknow",
    "madras": "Chennai",
    "mumbai": "Mumbai",
    "mysore": "Mysuru",
    "mysuru": "Mysuru",
    "nagpur": "Nagpur",
    "new delhi": "Delhi",
    "pune": "Pune",
    "thiruvananthapuram": "Thiruvananthapuram",
    "trivandrum": "Thiruvananthapuram",
    "vadodara": "Vadodara",
}

CITY_TO_STATE: dict[str, str] = {
    "Ahmedabad": "Gujarat",
    "Bengaluru": "Karnataka",
    "Bhubaneswar": "Odisha",
    "Chandigarh": "Chandigarh",
    "Chennai": "Tamil Nadu",
    "Coimbatore": "Tamil Nadu",
    "Delhi": "Delhi",
    "Gurugram": "Haryana",
    "Hyderabad": "Telangana",
    "Indore": "Madhya Pradesh",
    "Jaipur": "Rajasthan",
    "Kochi": "Kerala",
    "Kolkata": "West Bengal",
    "Lucknow": "Uttar Pradesh",
    "Mumbai": "Maharashtra",
    "Mysuru": "Karnataka",
    "Nagpur": "Maharashtra",
    "Pune": "Maharashtra",
    "Thiruvananthapuram": "Kerala",
    "Vadodara": "Gujarat",
}

SINGLE_CITY_STATES: dict[str, str] = {
    "Delhi": "Delhi",
    "Chandigarh": "Chandigarh",
}

CATEGORY_MAP: dict[str, str] = {
    "beauty": "Beauty",
    "books": "Books",
    "electronics": "Electronics",
    "fashion": "Fashion",
    "home & kitchen": "Home & Kitchen",
    "home and kitchen": "Home & Kitchen",
    "sport": "Sports",
    "sports": "Sports",
}

PAYMENT_MAP: dict[str, str] = {
    "card": "Card",
    "cash on delivery": "Cash on Delivery",
    "cod": "Cash on Delivery",
    "credit card": "Card",
    "debit card": "Card",
    "net banking": "Net Banking",
    "upi": "UPI",
}

DELIVERY_STATUS_MAP: dict[str, str] = {
    "cancelled": "Cancelled",
    "delivered": "Delivered",
    "in transit": "In transit",
    "returned": "Returned",
}

DATE_FORMATS: tuple[tuple[str, str], ...] = (
    (r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d"),
    (r"^\d{2}/\d{2}/\d{4}$", "%d/%m/%Y"),
    (r"^\d{2}-[A-Za-z]{3}-\d{4}$", "%d-%b-%Y"),
    (r"^[A-Za-z]+ \d{2}, \d{4}$", "%B %d, %Y"),
)


@dataclass
class CleaningStepRecord:
    """Represents one row in the cleaning audit log."""

    step: int
    column: str
    problem_found: str
    rule_applied: str
    rows_changed: int
    why_this_rule: str


def parse_order_date(value: str) -> pd.Timestamp:
    """Parse mixed 2025 date strings (Indian day-first slash dates) to Timestamp."""
    text = str(value).strip()
    if not text:
        return pd.NaT
    for pattern, fmt in DATE_FORMATS:
        if re.match(pattern, text):
            return pd.to_datetime(text, format=fmt, errors="coerce")
    return pd.to_datetime(text, dayfirst=True, errors="coerce")


def normalize_customer_name(value: str) -> str:
    """Trim whitespace, collapse internal spaces, and apply Title Case."""
    return " ".join(str(value).strip().split()).title()


def normalize_city(value: str) -> str:
    """Map city spelling/case/alias variants to canonical names; keep blanks empty."""
    cleaned = " ".join(str(value).strip().split()).lower()
    if not cleaned:
        return ""
    if cleaned not in CITY_MAP:
        raise ValueError(f"Unrecognized city value: {value!r}")
    return CITY_MAP[cleaned]


def normalize_category(value: str) -> str:
    """Standardize category casing and wording to the 6 canonical categories."""
    cleaned = " ".join(str(value).strip().split()).lower()
    if cleaned not in CATEGORY_MAP:
        raise ValueError(f"Unrecognized category value: {value!r}")
    return CATEGORY_MAP[cleaned]


def parse_price(value: str) -> Optional[float]:
    """Convert '₹1,299', 'Rs. 1299', '1299.00' to float; return None for blanks."""
    text = str(value).strip()
    if not text:
        return None
    cleaned = text.replace("₹", "").replace("Rs.", "").replace(",", "").strip()
    return round(float(cleaned), 2)


def parse_discount(value: str) -> Optional[float]:
    """Convert '10%', '0.10', or '10' into a [0, 1] ratio; return None for blanks."""
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("%"):
        ratio = float(text[:-1].strip()) / 100.0
    else:
        num = float(text)
        ratio = num / 100.0 if num > 1.0 else num
    return round(ratio, 4)


def normalize_payment_method(value: str) -> str:
    """Map payment method variants to canonical names; label blanks 'Unknown'."""
    cleaned = " ".join(str(value).strip().split()).lower()
    if not cleaned:
        return "Unknown"
    if cleaned not in PAYMENT_MAP:
        raise ValueError(f"Unrecognized payment_method value: {value!r}")
    return PAYMENT_MAP[cleaned]


def normalize_delivery_status(value: str) -> str:
    """Map delivery status casing variants to the 4 canonical values."""
    cleaned = " ".join(str(value).strip().split()).lower()
    if cleaned not in DELIVERY_STATUS_MAP:
        raise ValueError(f"Unrecognized delivery_status value: {value!r}")
    return DELIVERY_STATUS_MAP[cleaned]


def parse_rating(value: str) -> object:
    """Keep integer ratings 1-5; return pd.NA for blanks or invalid values (0, 6)."""
    text = str(value).strip()
    if not text:
        return pd.NA
    num = int(float(text))
    if 1 <= num <= 5:
        return num
    return pd.NA


def clean_retail_orders(
    raw: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Run the full cleaning pipeline on a copy of raw and return (clean_df, log_df, counts)."""
    df = raw.copy()
    raw_rows = len(df)
    steps: list[CleaningStepRecord] = []

    # Step 1: Exact duplicate rows
    before = len(df)
    df = df.drop_duplicates(keep="first").reset_index(drop=True)
    exact_dups_removed = before - len(df)
    steps.append(
        CleaningStepRecord(
            step=1,
            column="all columns",
            problem_found="Exact duplicate rows across all 13 columns",
            rule_applied="Kept the first copy and removed exact duplicate rows",
            rows_changed=exact_dups_removed,
            why_this_rule="Exact duplicates would count the same order and revenue twice",
        )
    )

    # Step 2: Duplicate order_id collisions
    before = len(df)
    df = df.drop_duplicates(subset=["order_id"], keep="first").reset_index(drop=True)
    dup_id_removed = before - len(df)
    steps.append(
        CleaningStepRecord(
            step=2,
            column="order_id",
            problem_found="Non-exact rows sharing duplicate order_id values (ORD-106083, ORD-106171, ORD-107544)",
            rule_applied="Kept the first record per order_id and removed colliding duplicate IDs",
            rows_changed=dup_id_removed,
            why_this_rule="order_id is the primary key and must be unique across cleaned orders",
        )
    )

    # Step 3: Impossible quantities (< 1)
    before = len(df)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="raise").astype(int)
    df = df[df["quantity"] >= 1].reset_index(drop=True)
    invalid_qty_removed = before - len(df)
    steps.append(
        CleaningStepRecord(
            step=3,
            column="quantity",
            problem_found="Zero (0) and negative (-1, -2) order quantities",
            rule_applied="Converted quantity to integer and removed rows with quantity < 1",
            rows_changed=invalid_qty_removed,
            why_this_rule="Units ordered below 1 are impossible and cannot be reliably guessed",
        )
    )

    # Step 4: Mixed order_date formats
    parsed_dates = df["order_date"].apply(parse_order_date)
    if parsed_dates.isna().any():
        bad = df.loc[parsed_dates.isna(), "order_date"].tolist()
        raise ValueError(f"Unparsed order_date values: {bad}")
    iso_dates = parsed_dates.dt.strftime("%Y-%m-%d")
    date_changed = int((df["order_date"] != iso_dates).sum())
    df["order_date"] = iso_dates
    steps.append(
        CleaningStepRecord(
            step=4,
            column="order_date",
            problem_found="Mixed formats: YYYY-MM-DD, DD/MM/YYYY (Indian), DD-Mon-YYYY, Month DD, YYYY",
            rule_applied="Parsed each format explicitly with dayfirst for slash dates and standardized to YYYY-MM-DD",
            rows_changed=date_changed,
            why_this_rule="Consistent ISO-8601 dates enable accurate chronological sorting and 2025 range checks",
        )
    )

    # Step 5: Customer name spacing and casing
    clean_names = df["customer_name"].apply(normalize_customer_name)
    names_changed = int((df["customer_name"] != clean_names).sum())
    df["customer_name"] = clean_names
    steps.append(
        CleaningStepRecord(
            step=5,
            column="customer_name",
            problem_found="Leading/multiple spaces and inconsistent casing (ALL CAPS, lowercase)",
            rule_applied="Stripped extra spaces, collapsed internal spaces, and applied Title Case",
            rows_changed=names_changed,
            why_this_rule="Prevents splitting the same customer across spacing or casing variants",
        )
    )

    # Step 6: City spellings, aliases, and missing cities
    orig_city = df["city"].copy()
    df["city"] = df["city"].apply(normalize_city)
    blank_city_mask = df["city"] == ""
    df.loc[blank_city_mask, "city"] = (
        df.loc[blank_city_mask, "state"].map(SINGLE_CITY_STATES).fillna("Unknown")
    )
    city_changed = int((orig_city != df["city"]).sum())
    steps.append(
        CleaningStepRecord(
            step=6,
            column="city",
            problem_found="Leading spaces, casing variants, city aliases (Bombay/Madras/Calcutta/Bangalore/Gurgaon/Mysore/Cochin/Trivandrum/Baroda/New Delhi), and blanks",
            rule_applied="Mapped aliases/casing to canonical spellings; imputed single-city states (Delhi, Chandigarh) and set remaining multi-city blanks to 'Unknown'",
            rows_changed=city_changed,
            why_this_rule="Guarantees one canonical spelling per city without guessing cities in multi-city states",
        )
    )

    # Step 7: Blank states
    orig_state = df["state"].copy()
    blank_state_mask = df["state"].str.strip() == ""
    df.loc[blank_state_mask, "state"] = df.loc[blank_state_mask, "city"].map(CITY_TO_STATE)
    if (df["state"].isna() | (df["state"].str.strip() == "")).any():
        raise ValueError("Some state values remain blank or unmapped after city lookup.")
    state_changed = int((orig_state != df["state"]).sum())
    steps.append(
        CleaningStepRecord(
            step=7,
            column="state",
            problem_found="Blank state values on rows where delivery city is known",
            rule_applied="Filled blank states deterministically from the 1-to-1 canonical city-to-state lookup",
            rows_changed=state_changed,
            why_this_rule="Every canonical city in the dataset maps uniquely to a single Indian state/UT",
        )
    )

    # Step 8: Category casing and wording
    clean_cats = df["category"].apply(normalize_category)
    cats_changed = int((df["category"] != clean_cats).sum())
    df["category"] = clean_cats
    steps.append(
        CleaningStepRecord(
            step=8,
            column="category",
            problem_found="Inconsistent casing and wording ('fashion', 'ELECTRONICS', 'Home and Kitchen', 'Sport', etc.)",
            rule_applied="Mapped all variants to the 6 canonical categories (Electronics, Fashion, Home & Kitchen, Beauty, Sports, Books)",
            rows_changed=cats_changed,
            why_this_rule="Avoids fragmented category totals in aggregations and pivot tables",
        )
    )

    # Step 9: Unit price formatting and blanks
    orig_price = df["unit_price"].copy()
    parsed_prices = df["unit_price"].apply(parse_price)
    blank_price_mask = parsed_prices.isna()
    product_medians = parsed_prices.groupby(df["product"]).transform("median")
    df["unit_price"] = parsed_prices.fillna(product_medians).astype(float).round(2)
    # Count rows whose string format changed or value was imputed
    price_changed = int(
        (blank_price_mask | (orig_price.astype(str) != df["unit_price"].map(lambda x: f"{x:g}"))).sum()
    )
    steps.append(
        CleaningStepRecord(
            step=9,
            column="unit_price",
            problem_found="Currency prefixes ('₹', 'Rs. '), thousand commas, decimal strings, and blank unit prices",
            rule_applied="Stripped currency symbols/commas to float and imputed blanks using each product's median catalog unit price",
            rows_changed=price_changed,
            why_this_rule="Numeric unit_price > 0 is required for revenue math and ISNUMBER validation; product medians preserve valid orders",
        )
    )

    # Step 10: Discount formats
    orig_discount = df["discount"].copy()
    parsed_discounts = df["discount"].apply(parse_discount)
    # Count non-blank values whose representation changed (e.g., '10%' or '10' -> 0.1)
    non_blank_disc = orig_discount.str.strip() != ""
    disc_changed = int(
        (
            non_blank_disc
            & (orig_discount.str.strip() != parsed_discounts.map(lambda v: "" if pd.isna(v) else f"{v:g}"))
        ).sum()
    )
    df["discount"] = parsed_discounts.astype(float)
    steps.append(
        CleaningStepRecord(
            step=10,
            column="discount",
            problem_found="Mixed representations ('10%', '0.10', '10') and unrecorded blanks",
            rule_applied="Converted percentages and >1 integers to [0, 1] decimals; preserved blanks as NaN (not recorded)",
            rows_changed=disc_changed,
            why_this_rule="Unifies discount math on [0, 1] without falsely turning unrecorded discounts into 0%",
        )
    )

    # Step 11: Payment method variants and blanks
    clean_payments = df["payment_method"].apply(normalize_payment_method)
    payments_changed = int((df["payment_method"] != clean_payments).sum())
    df["payment_method"] = clean_payments
    steps.append(
        CleaningStepRecord(
            step=11,
            column="payment_method",
            problem_found="Casing/abbreviation variants ('upi', 'COD', 'cod', 'Credit Card', 'Debit Card') and blanks",
            rule_applied="Standardized to UPI, Card, Cash on Delivery, Net Banking; labeled blanks as 'Unknown'",
            rows_changed=payments_changed,
            why_this_rule="Aligns with data dictionary categories and makes missing payment methods explicit",
        )
    )

    # Step 12: Delivery status casing
    clean_status = df["delivery_status"].apply(normalize_delivery_status)
    status_changed = int((df["delivery_status"] != clean_status).sum())
    df["delivery_status"] = clean_status
    steps.append(
        CleaningStepRecord(
            step=12,
            column="delivery_status",
            problem_found="Lowercase status values ('delivered', 'cancelled', 'in transit', 'returned')",
            rule_applied="Standardized to Delivered, Returned, Cancelled, In transit",
            rows_changed=status_changed,
            why_this_rule="Prevents duplicate status buckets when filtering or summarizing fulfillment",
        )
    )

    # Step 13: Invalid ratings (0 and 6)
    orig_rating = df["rating"].copy()
    df["rating"] = pd.array(df["rating"].apply(parse_rating).tolist(), dtype="Int64")
    invalid_rating_mask = (orig_rating.str.strip() != "") & df["rating"].isna()
    ratings_changed = int(invalid_rating_mask.sum())
    steps.append(
        CleaningStepRecord(
            step=13,
            column="rating",
            problem_found="Out-of-range ratings (0 and 6) outside the valid 1-5 scale",
            rule_applied="Converted valid 1-5 ratings to nullable Int64 and replaced 0 and 6 with blank (pd.NA)",
            rows_changed=ratings_changed,
            why_this_rule="0 and 6 are invalid per data dictionary; blank means unrated and avoids skewing rating averages",
        )
    )

    log_df = pd.DataFrame(
        [
            {
                "Step": s.step,
                "Column": s.column,
                "Problem found": s.problem_found,
                "Rule applied": s.rule_applied,
                "Rows changed": s.rows_changed,
                "Why this rule": s.why_this_rule,
            }
            for s in steps
        ]
    )

    counts = {
        "raw_rows": raw_rows,
        "removed_exact_duplicates": exact_dups_removed,
        "removed_duplicate_order_ids": dup_id_removed,
        "removed_invalid_quantities": invalid_qty_removed,
        "total_removed_rows": exact_dups_removed + dup_id_removed + invalid_qty_removed,
        "clean_rows": len(df),
    }

    return df, log_df, counts


def validate_clean_orders(df: pd.DataFrame, counts: dict[str, int]) -> pd.DataFrame:
    """Run all structural validation checks and return a report DataFrame."""
    exact_dups = int(df.duplicated().sum())
    dup_order_ids = int(df["order_id"].duplicated().sum())

    parsed_dates = pd.to_datetime(df["order_date"], format="%Y-%m-%d", errors="coerce")
    min_date = parsed_dates.min()
    max_date = parsed_dates.max()
    all_2025 = bool(
        parsed_dates.notna().all() and min_date.year == 2025 and max_date.year == 2025
    )

    city_counts = df["city"].value_counts()
    canonical_cities_expected = set(CITY_TO_STATE.keys()) | {"Unknown"}
    one_spelling_per_city = set(city_counts.index).issubset(canonical_cities_expected)

    min_qty = int(df["quantity"].min())
    numeric_prices = pd.to_numeric(df["unit_price"], errors="coerce")
    prices_valid = bool(numeric_prices.notna().all() and (numeric_prices > 0).all())

    disc_non_null = df["discount"].dropna()
    disc_min = float(disc_non_null.min())
    disc_max = float(disc_non_null.max())
    disc_valid = bool(
        pd.api.types.is_numeric_dtype(df["discount"]) and 0.0 <= disc_min and disc_max <= 1.0
    )

    rating_non_null = df["rating"].dropna()
    invalid_ratings = int(((rating_non_null < 1) | (rating_non_null > 5)).sum())

    expected_clean_rows = counts["raw_rows"] - counts["total_removed_rows"]
    row_count_matches = len(df) == expected_clean_rows

    checks = [
        {
            "Check": "No exact duplicate rows",
            "How to test it": "df.duplicated().sum() == 0",
            "Result": f"{exact_dups} exact duplicates",
            "Pass?": "Pass" if exact_dups == 0 else "Fail",
        },
        {
            "Check": "order_id is unique",
            "How to test it": "df['order_id'].duplicated().sum() == 0",
            "Result": f"{dup_order_ids} duplicate order_ids ({len(df)} unique)",
            "Pass?": "Pass" if dup_order_ids == 0 else "Fail",
        },
        {
            "Check": "Every date is in 2025",
            "How to test it": "MIN and MAX of cleaned order_date column",
            "Result": f"MIN={min_date.strftime('%Y-%m-%d')}, MAX={max_date.strftime('%Y-%m-%d')}",
            "Pass?": "Pass" if all_2025 else "Fail",
        },
        {
            "Check": "One spelling per city",
            "How to test it": "df['city'].value_counts()",
            "Result": f"{len(city_counts)} canonical labels (20 cities + Unknown)",
            "Pass?": "Pass" if one_spelling_per_city else "Fail",
        },
        {
            "Check": "quantity is 1 or more",
            "How to test it": "df['quantity'].min() >= 1",
            "Result": f"MIN={min_qty}, MAX={int(df['quantity'].max())}",
            "Pass?": "Pass" if min_qty >= 1 else "Fail",
        },
        {
            "Check": "unit_price is a number above 0",
            "How to test it": "pd.to_numeric(df['unit_price']).notna().all() and (df['unit_price'] > 0).all()",
            "Result": f"MIN={numeric_prices.min():.2f}, MAX={numeric_prices.max():.2f}, nulls={int(numeric_prices.isna().sum())}",
            "Pass?": "Pass" if prices_valid else "Fail",
        },
        {
            "Check": "discount is between 0 and 1 (or 0-100%)",
            "How to test it": "MIN and MAX of cleaned discount column (excluding blanks)",
            "Result": f"MIN={disc_min:.2f}, MAX={disc_max:.2f}, blanks={int(df['discount'].isna().sum())}",
            "Pass?": "Pass" if disc_valid else "Fail",
        },
        {
            "Check": "rating is 1-5 or blank",
            "How to test it": "Count non-blank ratings outside [1, 5]",
            "Result": f"{invalid_ratings} invalid ratings (valid 1-5: {len(rating_non_null)}, blanks: {int(df['rating'].isna().sum())})",
            "Pass?": "Pass" if invalid_ratings == 0 else "Fail",
        },
        {
            "Check": "Row count adds up",
            "How to test it": "raw rows - removed rows = clean rows",
            "Result": f"{counts['raw_rows']} - {counts['total_removed_rows']} = {len(df)}",
            "Pass?": "Pass" if row_count_matches else "Fail",
        },
    ]

    report_df = pd.DataFrame(checks)
    if (report_df["Pass?"] != "Pass").any():
        failed = report_df[report_df["Pass?"] != "Pass"].to_dict(orient="records")
        raise AssertionError(f"Structural validation failed: {failed}")

    return report_df


def run_pipeline(
    raw_path: Path = DEFAULT_RAW_PATH,
    clean_path: Path = DEFAULT_CLEAN_PATH,
    log_path: Path = DEFAULT_LOG_PATH,
    validation_path: Path = DEFAULT_VALIDATION_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Load raw CSV, clean, validate, and write output artifacts."""
    raw = pd.read_csv(raw_path, dtype=str, keep_default_na=False)
    clean_df, log_df, counts = clean_retail_orders(raw)
    report_df = validate_clean_orders(clean_df, counts)

    clean_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    validation_path.parent.mkdir(parents=True, exist_ok=True)

    clean_df.to_csv(clean_path, index=False)
    log_df.to_csv(log_path, index=False)
    report_df.to_csv(validation_path, index=False)

    return clean_df, log_df, report_df, counts


if __name__ == "__main__":
    clean_df, log_df, report_df, counts = run_pipeline()
    print("=== Row Accounting ===")
    for k, v in counts.items():
        print(f"  {k}: {v}")
    print("\n=== Cleaning Log ===")
    print(log_df[["Step", "Column", "Rows changed"]].to_string(index=False))
    print("\n=== Validation Report ===")
    print(report_df[["Check", "Result", "Pass?"]].to_string(index=False))

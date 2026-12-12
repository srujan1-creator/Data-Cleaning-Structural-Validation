# Data Cleaning & Structural Validation (`retail_orders_raw.csv`)

End-to-end Python data cleaning, audit logging, and structural validation for the VirtualWorks synthetic 2025 retail orders dataset (`1,251` raw rows -> `1,193` validated clean rows).

## Repository Structure

```text
├── data/
│   ├── raw/retail_orders_raw.csv         # Untouched raw input (1,251 rows, 13 columns)
│   └── clean/retail_orders_clean.csv     # Validated clean output (1,193 rows, 13 columns)
├── notebooks/
│   └── retail_orders_cleaning.ipynb      # Executed profiling, cleaning & validation notebook
├── outputs/
│   ├── cleaning_log.csv                  # 13-step audit log with counts & rationale
│   └── validation_report.csv             # Structural validation checklist (9/9 Pass)
├── src/
│   └── clean_orders.py                   # Reusable cleaning & validation pipeline
├── tests/
│   └── test_validation.py                # Unit & structural validation test suite
└── requirements.txt
```

## Cleaning Log Summary

| Step | Column | Problem Found | Rule Applied | Rows Changed |
| --- | --- | --- | --- | ---: |
| 1 | `all columns` | Exact duplicate rows across all 13 columns | Kept first copy, removed exact duplicates | 37 |
| 2 | `order_id` | Colliding `order_id`s (`ORD-106083`, `ORD-106171`, `ORD-107544`) | Kept first record per `order_id`, removed duplicates | 3 |
| 3 | `quantity` | Zero (`0`) and negative (`-1`, `-2`) quantities | Converted to int and removed rows with `quantity < 1` | 18 |
| 4 | `order_date` | Mixed `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-Mon-YYYY`, `Month DD, YYYY` | Parsed explicitly (`dayfirst=True` for slash dates) to `YYYY-MM-DD` | 510 |
| 5 | `customer_name` | Leading/multiple spaces, ALL CAPS, lowercase | Stripped/collapsed whitespace and applied Title Case | 191 |
| 6 | `city` | Leading spaces, casing, aliases (`Bombay`, `Madras`, `Calcutta`, `Bangalore`, `Gurgaon`, `Mysore`, `Cochin`, `Trivandrum`, `Baroda`, `New Delhi`), blanks | Mapped to canonical city spellings; imputed `Delhi`/`Chandigarh` from state and set remaining blanks to `Unknown` | 272 |
| 7 | `state` | Blank `state` where `city` is known | Imputed deterministically from 1-to-1 `city -> state` lookup | 22 |
| 8 | `category` | Casing/wording variants (`fashion`, `ELECTRONICS`, `Home and Kitchen`, `Sport`) | Standardized to 6 canonical categories | 137 |
| 9 | `unit_price` | Currency symbols (`₹`, `Rs. `), commas, decimal strings, blanks | Parsed to float `> 0`; imputed blanks with product median price | 478 |
| 10 | `discount` | Mixed `10%`, `0.10`, `10`, and unrecorded blanks | Normalized to `[0, 1]` decimal ratio; preserved blanks as `NaN` | 966 |
| 11 | `payment_method` | Variants (`upi`, `COD`, `Credit Card`, `Debit Card`) and blanks | Standardized to `UPI`, `Card`, `Cash on Delivery`, `Net Banking`, `Unknown` | 260 |
| 12 | `delivery_status` | Lowercase variants (`delivered`, `cancelled`, `in transit`, `returned`) | Standardized to `Delivered`, `Returned`, `Cancelled`, `In transit` | 51 |
| 13 | `rating` | Invalid `0` and `6` values outside `1–5` | Converted `1–5` to nullable `Int64`; replaced `0` and `6` with blank (`pd.NA`) | 15 |

## Validation Checklist Results

| Check | Result | Status |
| --- | --- | --- |
| No exact duplicate rows | `0` exact duplicates | Pass |
| `order_id` is unique | `0` duplicate `order_id`s (`1,193` unique) | Pass |
| Every date is in 2025 | `MIN=2025-01-01`, `MAX=2025-12-31` | Pass |
| One spelling per city | `21` canonical labels (`20` cities + `Unknown`) | Pass |
| `quantity` is 1 or more | `MIN=1`, `MAX=5` | Pass |
| `unit_price` is a number above 0 | `MIN=134.00`, `MAX=2499.00`, `nulls=0` | Pass |
| `discount` is between 0 and 1 | `MIN=0.00`, `MAX=0.25`, `blanks=45` | Pass |
| `rating` is 1–5 or blank | `0` invalid (`842` valid `1–5`, `351` blanks) | Pass |
| Row count adds up | `1251 - 58 = 1193` | Pass |

## Usage

```bash
pip install -r requirements.txt
python src/clean_orders.py
python -m unittest discover -s tests -v
```

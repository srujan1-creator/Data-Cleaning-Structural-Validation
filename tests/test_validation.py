"""Unit and structural validation tests for the retail orders cleaning pipeline."""

from pathlib import Path
import sys
import unittest

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from clean_orders import (  # noqa: E402
    CITY_TO_STATE,
    DEFAULT_RAW_PATH,
    clean_retail_orders,
    normalize_category,
    normalize_city,
    normalize_customer_name,
    normalize_delivery_status,
    normalize_payment_method,
    parse_discount,
    parse_order_date,
    parse_price,
    parse_rating,
    validate_clean_orders,
)


class TestCleaningHelpers(unittest.TestCase):
    """Test individual normalization and parsing helpers."""

    def test_parse_price(self) -> None:
        self.assertEqual(parse_price("₹1,299"), 1299.0)
        self.assertEqual(parse_price("Rs. 1299"), 1299.0)
        self.assertEqual(parse_price("1299.00"), 1299.0)
        self.assertIsNone(parse_price(""))
        self.assertIsNone(parse_price("   "))

    def test_parse_discount(self) -> None:
        self.assertEqual(parse_discount("10%"), 0.10)
        self.assertEqual(parse_discount("0.10"), 0.10)
        self.assertEqual(parse_discount("10"), 0.10)
        self.assertEqual(parse_discount("0"), 0.0)
        self.assertEqual(parse_discount("0%"), 0.0)
        self.assertIsNone(parse_discount(""))

    def test_parse_order_date(self) -> None:
        self.assertEqual(parse_order_date("13/08/2025").strftime("%Y-%m-%d"), "2025-08-13")
        self.assertEqual(parse_order_date("2025-06-13").strftime("%Y-%m-%d"), "2025-06-13")
        self.assertEqual(parse_order_date("19-Jan-2025").strftime("%Y-%m-%d"), "2025-01-19")
        self.assertEqual(parse_order_date("March 20, 2025").strftime("%Y-%m-%d"), "2025-03-20")

    def test_text_normalizers(self) -> None:
        self.assertEqual(normalize_customer_name("  ABHISHEK   SHARMA "), "Abhishek Sharma")
        self.assertEqual(normalize_city(" Bengaluru"), "Bengaluru")
        self.assertEqual(normalize_city("Bombay"), "Mumbai")
        self.assertEqual(normalize_city("New Delhi"), "Delhi")
        self.assertEqual(normalize_category("Home and Kitchen"), "Home & Kitchen")
        self.assertEqual(normalize_category("Sport"), "Sports")
        self.assertEqual(normalize_payment_method("COD"), "Cash on Delivery")
        self.assertEqual(normalize_payment_method("Credit Card"), "Card")
        self.assertEqual(normalize_payment_method(""), "Unknown")
        self.assertEqual(normalize_delivery_status("in transit"), "In transit")

    def test_parse_rating(self) -> None:
        self.assertEqual(parse_rating("5"), 5)
        self.assertTrue(pd.isna(parse_rating("0")))
        self.assertTrue(pd.isna(parse_rating("6")))
        self.assertTrue(pd.isna(parse_rating("")))


class TestPipelineValidation(unittest.TestCase):
    """End-to-end structural validation on retail_orders_raw.csv."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = pd.read_csv(DEFAULT_RAW_PATH, dtype=str, keep_default_na=False)
        cls.clean_df, cls.log_df, cls.counts = clean_retail_orders(cls.raw)
        cls.report_df = validate_clean_orders(cls.clean_df, cls.counts)

    def test_row_accounting(self) -> None:
        self.assertEqual(self.counts["raw_rows"], 1251)
        self.assertEqual(self.counts["removed_exact_duplicates"], 37)
        self.assertEqual(self.counts["removed_duplicate_order_ids"], 3)
        self.assertEqual(self.counts["removed_invalid_quantities"], 18)
        self.assertEqual(self.counts["clean_rows"], 1193)
        self.assertEqual(
            len(self.clean_df),
            self.counts["raw_rows"] - self.counts["total_removed_rows"],
        )

    def test_all_validation_checks_pass(self) -> None:
        self.assertTrue((self.report_df["Pass?"] == "Pass").all())
        self.assertEqual(len(self.report_df), 9)

    def test_structural_invariants(self) -> None:
        df = self.clean_df
        self.assertEqual(df.duplicated().sum(), 0)
        self.assertTrue(df["order_id"].is_unique)
        self.assertTrue((df["quantity"] >= 1).all())
        self.assertTrue((df["unit_price"] > 0).all())
        self.assertTrue(set(df["city"].unique()).issubset(set(CITY_TO_STATE.keys()) | {"Unknown"}))
        self.assertEqual((df["state"].str.strip() == "").sum(), 0)


if __name__ == "__main__":
    unittest.main()

import unittest
from decimal import Decimal
from banking_monitor.money import Money, convert, to_usd, check_currency
from banking_monitor.validation import *
from banking_monitor.utils import luhn_valid, mask_account, name_similarity, normalize_name
from banking_monitor.errors import ValidationError

class MoneyTests(unittest.TestCase):
    def test_add(self): self.assertEqual((Money("10.10")+Money("0.20")).amount, Decimal("10.30"))
    def test_sub(self): self.assertEqual((Money("10")-Money("3.5")).amount, Decimal("6.50"))
    def test_currency_mismatch(self):
        with self.assertRaises(ValidationError): Money("1","USD")+Money("1","EUR")
    def test_convert_same(self): self.assertEqual(convert("100","USD","USD"), Decimal("100.00"))
    def test_convert_eur_usd(self): self.assertGreater(convert("92","EUR","USD"), Decimal("99"))
    def test_to_usd_gbp(self): self.assertGreater(to_usd("79","GBP"), Decimal("99"))
    def test_bad_currency(self):
        with self.assertRaises(ValidationError): check_currency("XXX")
    def test_format(self): self.assertEqual(Money("1234.5").format(),"USD 1,234.50")
    def test_rounding(self): self.assertEqual(Money("1.005").amount, Decimal("1.01"))
class ValidationTests(unittest.TestCase):
    def test_email_ok(self): self.assertEqual(valid_email("A@B.com"),"a@b.com")
    def test_email_bad(self):
        with self.assertRaises(ValidationError): valid_email("nope")
    def test_country(self): self.assertEqual(valid_country("eg"),"EG")
    def test_country_bad(self):
        with self.assertRaises(ValidationError): valid_country("EGY")
    def test_amount_positive(self):
        with self.assertRaises(ValidationError): valid_amount("0")
    def test_amount_zero_allowed(self): self.assertEqual(valid_amount("0",allow_zero=True),Decimal("0.00"))
    def test_category(self): self.assertEqual(valid_category("CRYPTO"),"crypto")
    def test_category_bad(self):
        with self.assertRaises(ValidationError): valid_category("unknown-cat")
    def test_account_number_roundtrip(self):
        n=make_account_number("100200300"); self.assertTrue(luhn_valid(n)); self.assertEqual(valid_account_number(n),n)
    def test_account_number_bad_check(self):
        n=make_account_number("100200300"); bad=n[:-1]+str((int(n[-1])+1)%10)
        with self.assertRaises(ValidationError): valid_account_number(bad)
    def test_mask(self): self.assertTrue(mask_account("123456789").endswith("6789"))
    def test_name_similarity_exact(self): self.assertEqual(name_similarity("John Smith","john smith"),1.0)
    def test_normalize(self): self.assertEqual(normalize_name("  José   García "),"jose garcia")
if __name__=="__main__": unittest.main()

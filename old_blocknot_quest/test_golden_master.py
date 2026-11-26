import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
import blocknot
from blocknot import Condition, Inventory, Item, load_from_csv


class TestBlocknot(unittest.TestCase):
    def test_golden_master(self):
        with open("golden_output.txt", encoding="utf-8") as f:
            expected = f.read()

        buf = io.StringIO()
        with redirect_stdout(buf):
            blocknot.zvit("barakhlo.csv")

        self.assertEqual(buf.getvalue(), expected)

    def test_double_run_no_duplication(self):
        buf1 = io.StringIO()
        with redirect_stdout(buf1):
            blocknot.zvit("barakhlo.csv")

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            blocknot.zvit("barakhlo.csv")

        self.assertEqual(buf1.getvalue(), buf2.getvalue())

    def test_item_str_and_ordering(self):
        i1 = Item(
            name="Гаєчний ключ",
            category="інструменти",
            quantity=3,
            value=15.0,
            condition=Condition.USED,
            location="Гараж",
        )
        i2 = Item(
            name="Дриль Bosch",
            category="електроніка",
            quantity=1,
            value=1200.0,
            condition=Condition.BROKEN,
            location="Комора",
        )
        self.assertEqual(
            str(i1),
            "[інструменти] Гаєчний ключ (3 шт.) - 15.0 грн/шт, стан: уживаний",
        )
        self.assertTrue(i2 < i1)

        copy_i1 = Item(
            name="Гаєчний ключ",
            category="інструменти",
            quantity=3,
            value=15.0,
            condition=Condition.USED,
            location="Гараж",
        )
        self.assertEqual(i1, copy_i1)

    def test_inventory_operations_and_csv(self):
        inv = load_from_csv("barakhlo.csv")
        self.assertEqual(len(inv.items), 7)

        with self.assertRaises(ValueError):
            inv.add_item(inv.items[0])

        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
            tmp_path = tmp.name
        try:
            inv.save_to_csv(tmp_path)
            reloaded = load_from_csv(tmp_path)
            self.assertEqual(reloaded.items, inv.items)
        finally:
            os.remove(tmp_path)

        summary = inv.export_summary()
        self.assertEqual(summary, {"інструменти": 11, "електроніка": 5, "матеріали": 13})


if __name__ == "__main__":
    unittest.main()
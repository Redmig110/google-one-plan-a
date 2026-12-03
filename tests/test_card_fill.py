import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import card_fill as cf
import plan_a_menu as pm


XML = """
<hierarchy>
  <node class="android.widget.EditText" text="卡号" enabled="true" bounds="[10,100][500,180]" />
  <node class="android.widget.EditText" text="失效日期" enabled="true" bounds="[10,200][250,280]" />
  <node class="android.widget.EditText" text="CVV" enabled="true" bounds="[260,200][500,280]" />
  <node class="android.widget.Button" text="保存卡" enabled="true" bounds="[10,400][500,500]" />
</hierarchy>
"""


class CardFillTests(unittest.TestCase):
    def test_card_number_is_normalized_and_luhn_checked(self):
        self.assertEqual(cf.normalize_card_number("4111-1111-1111-1111"), "4111111111111111")
        with self.assertRaises(ValueError):
            cf.normalize_card_number("4111111111111112")

    def test_expiry_and_cvv_are_validated(self):
        self.assertEqual(cf.normalize_expiry("01/30"), "0130")
        self.assertEqual(cf.normalize_cvv("123"), "123")
        with self.assertRaises(ValueError):
            cf.normalize_expiry("13/30")
        with self.assertRaises(ValueError):
            cf.normalize_cvv("12")

    def test_form_fields_do_not_include_save_button(self):
        fields = cf.form_fields(ET.fromstring(XML))
        self.assertEqual(len(fields), 3)
        self.assertEqual([node.attrib["text"] for node in fields], ["卡号", "失效日期", "CVV"])

    def test_fill_uses_only_fields_and_tab_never_save(self):
        fields = cf.form_fields(ET.fromstring(XML))
        with patch("card_fill.device.sh") as sh:
            cf.fill_card_form(fields, "4111111111111111", "0130", "123")
        commands = [call.args for call in sh.call_args_list]
        self.assertIn(("shell", "input text 4111111111111111"), commands)
        self.assertIn(("shell", "input text 0130"), commands)
        self.assertIn(("shell", "input text 123"), commands)
        self.assertEqual(commands.count(("shell", "input keyevent 61")), 2)
        self.assertFalse(any("保存卡" in " ".join(args) for args in commands))

    def test_menu_card_fill_launches_helper_without_order_state(self):
        records = [{
            "alias": "8", "account": "current@example.com",
            "last_stage": "initial", "mtime": 1,
        }]
        with patch.object(pm, "load_state_index", return_value=records), \
                patch.object(pm, "detect_current_account", return_value="current@example.com"), \
                patch.object(pm, "watch_account_changes"), \
                patch("builtins.input", return_value="6"), \
                patch("subprocess.call", return_value=0) as run:
            self.assertIsNone(pm.menu_iteration(Path(".")))
        command = run.call_args.args[0]
        self.assertTrue(command[1].endswith("card_fill.py"))
        self.assertNotIn("--state", command)
        self.assertNotIn("--stage", command)


if __name__ == "__main__":
    unittest.main()

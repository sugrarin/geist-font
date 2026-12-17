import unittest

from case_punctuation import calt_code, case_name, is_lining, raise_offset


class CaseNameTest(unittest.TestCase):
    def test_case_goes_before_other_suffixes(self):
        self.assertEqual(case_name('colon'), 'colon.case')
        self.assertEqual(case_name('colon.ss08'), 'colon.case.ss08')


class RaiseOffsetTest(unittest.TestCase):
    def test_centers_the_sign_on_the_cap_height(self):
        self.assertEqual(raise_offset(center=252, cap_height=710, italic_angle=0), (0, 103))

    def test_follows_the_italic_slant(self):
        self.assertEqual(raise_offset(center=252, cap_height=710, italic_angle=12), (22, 103))


class IsLiningTest(unittest.TestCase):
    unicodes = {'A': 0x41, 'a': 0x61, 'Be-cy': 0x411, 'zero': 0x30, 'one': 0x31, 'G': 0x47}

    def test_capitals_with_any_variant(self):
        self.assertTrue(is_lining('A', self.unicodes))
        self.assertTrue(is_lining('Be-cy', self.unicodes))
        self.assertTrue(is_lining('G.ss06', self.unicodes))

    def test_lowercase_is_not_lining(self):
        self.assertFalse(is_lining('a', self.unicodes))

    def test_full_size_figures_only(self):
        self.assertTrue(is_lining('zero', self.unicodes))
        self.assertTrue(is_lining('one.tf', self.unicodes))
        self.assertTrue(is_lining('one.ss09', self.unicodes))
        self.assertFalse(is_lining('one.numr', self.unicodes))
        self.assertFalse(is_lining('one.circled', self.unicodes))


class CaltCodeTest(unittest.TestCase):
    def test_sign_between_lining_glyphs_with_optional_spaces(self):
        code = calt_code(['A', 'one'], {'hyphen': 'hyphen.case'}, ['space'])
        self.assertIn('@LiningGlyphs = [A one];', code)
        self.assertIn("sub @LiningGlyphs @LiningSigns' @LiningGlyphs by @LiningSignsCase;", code)
        self.assertIn("sub @LiningGlyphs @LiningSpaces @LiningSigns' @LiningSpaces @LiningGlyphs by @LiningSignsCase;", code)
        self.assertIn('@LiningSigns = [hyphen];', code)
        self.assertIn('@LiningSignsCase = [hyphen.case];', code)


if __name__ == '__main__':
    unittest.main()

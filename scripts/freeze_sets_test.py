import unittest

from freeze_sets import feature_maps, rename_tokens, select_names, toggle_map


class ToggleMapTest(unittest.TestCase):
    def test_single_set_swaps_default_and_alternate(self):
        mapping = toggle_map({'a', 'a.ss01', 'b'}, {'ss01'})
        self.assertEqual(mapping, {'a': 'a.ss01', 'a.ss01': 'a'})

    def test_combined_sets_swap_to_the_opposite_combination(self):
        names = {'adieresis', 'adieresis.ss01', 'adieresis.ss08', 'adieresis.ss01.ss08'}
        mapping = toggle_map(names, {'ss01', 'ss08'})
        self.assertEqual(mapping['adieresis'], 'adieresis.ss01.ss08')
        self.assertEqual(mapping['adieresis.ss01'], 'adieresis.ss08')

    def test_other_suffixes_are_kept(self):
        names = {'Idieresis.ss05', 'Idieresis.ss05.ss08', 'periodcentered.loclCAT.case', 'periodcentered.loclCAT.case.ss08'}
        mapping = toggle_map(names, {'ss08'})
        self.assertEqual(mapping['Idieresis.ss05'], 'Idieresis.ss05.ss08')
        self.assertEqual(mapping['periodcentered.loclCAT.case.ss08'], 'periodcentered.loclCAT.case')

    def test_mapping_is_an_involution(self):
        names = {'a', 'a.ss01', 'adieresis', 'adieresis.ss01', 'adieresis.ss08', 'adieresis.ss01.ss08', 'i', 'i.ss08', 'zero', 'zero.ss09'}
        mapping = toggle_map(names, {'ss01', 'ss08', 'ss09'})
        for name, other in mapping.items():
            self.assertEqual(mapping[other], name)

    def test_incomplete_combination_is_rejected(self):
        with self.assertRaises(ValueError):
            toggle_map({'adieresis', 'adieresis.ss01', 'adieresis.ss08'}, {'ss01', 'ss08'})


class SelectNamesTest(unittest.TestCase):
    names = {'zero', 'zero.ss09', 'zero.tf', 'one', 'one.ss09'}

    def test_all_names_without_a_filter(self):
        self.assertEqual(select_names(self.names, None), self.names)

    def test_only_the_given_glyphs_are_swapped(self):
        mapping = toggle_map(select_names(self.names, {'zero'}), {'ss09'})
        self.assertEqual(mapping, {'zero': 'zero.ss09', 'zero.ss09': 'zero'})

    def test_unknown_glyph_is_rejected(self):
        with self.assertRaises(ValueError):
            select_names(self.names, {'nul'})


class FeatureMapsTest(unittest.TestCase):
    names = {'a', 'a.ss01', 'a.ss02', 'zero', 'zero.ss09', 'zero.tf'}

    def test_feature_before_frozen_sets_keeps_its_names(self):
        maps = feature_maps(['tnum', 'ss01', 'ss02', 'ss09'], self.names, {'ss01', 'ss09'})
        self.assertEqual(maps['tnum'], {})

    def test_feature_between_frozen_sets_follows_only_earlier_ones(self):
        maps = feature_maps(['tnum', 'ss01', 'ss02', 'ss09'], self.names, {'ss01', 'ss09'})
        self.assertEqual(maps['ss02'], {'a': 'a.ss01', 'a.ss01': 'a'})

    def test_frozen_features_keep_their_names(self):
        maps = feature_maps(['tnum', 'ss01', 'ss02', 'ss09'], self.names, {'ss01', 'ss09'})
        self.assertEqual(maps['ss01'], {})
        self.assertEqual(maps['ss09'], {})


class RenameTokensTest(unittest.TestCase):
    def test_renames_whole_glyph_names_only(self):
        code = 'sub a by a.ss01;\nsub [a aacute] by a.alt;\npos a-cy 10;'
        self.assertEqual(
            rename_tokens(code, {'a': 'a.ss01', 'a.ss01': 'a'}),
            'sub a.ss01 by a;\nsub [a.ss01 aacute] by a.alt;\npos a-cy 10;',
        )

    def test_renames_metric_keys(self):
        self.assertEqual(rename_tokens('=a+10', {'a': 'a.ss01'}), '=a.ss01+10')


if __name__ == '__main__':
    unittest.main()

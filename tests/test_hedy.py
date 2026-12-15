import unittest

import hedy
from hedy import external, is_quoted, find_unquoted_segments
from hedy.error import get_error_text
from hedy.exceptions import ParseException
from parameterized import parameterized


class TestHedy(unittest.TestCase):
    @parameterized.expand([
        '',
        ' ',
        '"',
        "'",
        'Words',
        '"OpenDouble',
        'CloseDouble"',
        "'OpenSingle",
        "CloseSingle'",
        "'Middle'Single",
        '"Middle"Double',
        '»Resersed«',
        '\'Mismatch single and double"',
        '«Mismatch french and cyrillic“'
    ])
    def test_not_is_quoted(self, s):
        result = is_quoted(s)
        self.assertFalse(result)

    @parameterized.expand([
        "''",
        '""',
        "‘’",
        '„“',
        '«»',
        "'single'",
        '"double"',
        "‘correctly quoted’",
        '„cyrillic quoted“',
        '«correctly quoted»',
    ])
    def test_is_quoted(self, s):
        result = is_quoted(s)
        self.assertTrue(result)

    @parameterized.expand([
        ('', ''),
        ('""', ''),
        ("‘correctly quoted’", ''),
        ('"no closing quote', '"no closing quote'),
        ('no opening quote"', 'no opening quote"'),
        ("'single' 5", ' 5'),
        ('5 \\ 5 "double"', '5 \\ 5 '),
        ("'quoted' unquoted «quoted»", ' unquoted '),
        ("un'quoted'quot«quoted»ed", 'unquoted'),
        ("'quoted' unquoted «quoted» this is not", ' unquoted  this is not'),
        ("'quoted' unquoted «quoted» this is not \"again", ' unquoted  this is not \"again')
    ])
    def test_find_unquoted_segments(self, s, expected):
        result = find_unquoted_segments(s)
        self.assertEqual(expected, result)


class TestParseExceptionLocation(unittest.TestCase):
    def setUp(self):
        self._previous_gettext = external.THE_GETTEXT

    def tearDown(self):
        external.initialize_gettext(self._previous_gettext)

    @parameterized.expand([
        ('en_single_line', 'forward - 50', 1, 'en', [1, 9]),
        ('nl_single_line', 'vooruit - 50', 1, 'nl', [1, 9]),
        ('en_second_line', 'print hi\nforward - 50', 1, 'en', [2, 9]),
    ])
    def test_invalid_number_parse_exception_has_line_and_column(
        self, _name, code, level, lang, expected_location
    ):
        template = "Parse error on line {location[0]} at position {location[1]}: '{found}'"
        external.initialize_gettext(lambda s: template if s == 'Parse' else s)

        with self.assertRaises(ParseException) as ctx:
            hedy.transpile(code, level, lang)

        ex = ctx.exception
        self.assertEqual(ex.error_location, expected_location)

        error_text = get_error_text(ex, lang)
        self.assertIn(f'line {expected_location[0]}', error_text)
        self.assertIn(f'position {expected_location[1]}', error_text)
        self.assertIn('- 50', error_text)

    @parameterized.expand([
        ('empty_string', ''),
        ('two_char_string', '12'),
        ('none', None),
        ('single_int_list', [1]),
        ('three_int_list', [1, 2, 3]),
        ('string_coords', ['1', '2']),
        ('bool_coord', [True, 1]),
    ])
    def test_parse_exception_rejects_invalid_location(self, _name, invalid_location):
        with self.assertRaises(ValueError):
            ParseException(level=1, location=invalid_location, found='- 50')

    @parameterized.expand([
        ('list', [1, 9]),
        ('tuple', (1, 9)),
    ])
    def test_parse_exception_accepts_two_int_sequence(self, _name, valid_location):
        ex = ParseException(level=1, location=valid_location, found='- 50')
        self.assertEqual(ex.error_location, valid_location)

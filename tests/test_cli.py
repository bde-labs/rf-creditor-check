import unittest
from unittest import mock
import subprocess
import os
import sys
import random
import hashlib

from rf_creditor_check.cli import classify, main


class Tests(unittest.TestCase):
    def command(self, *args, data=None, module='rf_creditor_check', env=None):
        return subprocess.run([sys.executable, '-B', '-m', module, *args], input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)

    def assert_command(self, args, code, out=b'', err=b'', data=None, module='rf_creditor_check'):
        result = self.command(*args, data=data, module=module)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (code, out, err))

    def test_no_args_usage(self):
        self.assert_command([], 2, err=b'usage: rf-creditor-check FILE\n')

    def test_two_args_usage(self):
        self.assert_command(['a', 'b', 'c'], 2, err=b'usage: rf-creditor-check FILE\n')

    def test_unknown_flag_usage(self):
        self.assert_command(['--bogus'], 2, err=b'usage: rf-creditor-check FILE\n')

    def test_newline_argument_one_stderr_line(self):
        self.assert_command(['x\nsecret'], 2, err=b'usage: rf-creditor-check FILE\n')

    def test_dash_prefixed_name_is_usage(self):
        self.assert_command(['-n'], 2, err=b'usage: rf-creditor-check FILE\n')

    def test_help_h(self):
        self.assert_command(['-h'], 0, b'usage: rf-creditor-check FILE\nCheck one saved ISO 11649 RF creditor reference.\n')

    def test_help_long(self):
        self.assert_command(['--help'], 0, b'usage: rf-creditor-check FILE\nCheck one saved ISO 11649 RF creditor reference.\n')

    def test_help_columns(self):
        outputs = []
        for columns in ('40', '80', '120'):
            env = {'COLUMNS': columns}
            outputs.append(self.command('--help', env=env).stdout.split())
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(outputs[1], outputs[2])

    def test_help_with_file_is_usage(self):
        self.assert_command(['-h', 'samples/clean.txt'], 2, err=b'usage: rf-creditor-check FILE\n')

    def test_module_cli_no_args(self):
        self.assert_command([], 2, err=b'usage: rf-creditor-check FILE\n', module='rf_creditor_check.cli')

    def test_module_package_clean_sample(self):
        self.assert_command(['samples/clean.txt'], 0, b'rf-creditor-check RF712348231\n')

    def test_import_main_does_not_exit(self):
        import rf_creditor_check.__main__

    def test_clean_sample(self):
        self.assert_command(['samples/clean.txt'], 0, b'rf-creditor-check RF712348231\n')

    def test_fail_sample(self):
        self.assert_command(['samples/fail.txt'], 1, b'error bad-check\n')

    def test_stdin_clean(self):
        self.assert_command(['-'], 0, b'rf-creditor-check RF712348231\n', data=b'RF712348231\n')

    def test_missing_file_unreadable(self):
        self.assert_command(['missing-file'], 1, b'error unreadable\n')

    def test_directory_unreadable(self):
        self.assert_command(['samples'], 1, b'error unreadable\n')

    def test_too_large_65(self):
        self.assert_command(['-'], 1, b'error too-large\n', data=b'A' * 65)

    def test_exactly_64_bad_length(self):
        self.assert_command(['-'], 1, b'error bad-length\n', data=b'A' * 64)

    def test_too_large_beats_bad_char(self):
        self.assert_command(['-'], 1, b'error too-large\n', data=b'-' * 65)

    def test_success_preserves_case(self):
        self.assertEqual(classify(b'RF25a'), (0, 'rf-creditor-check RF25a\n'))

    def test_failure_omits_input(self):
        self.assertEqual(classify(b'RF712348232'), (1, 'error bad-check\n'))

    def test_recursion_error_unreadable(self):
        with mock.patch('os.read', side_effect=RecursionError), mock.patch('sys.stdout', new_callable=mock.Mock) as out:
            self.assertEqual(main(['-']), 1)
            out.write.assert_called_once_with('error unreadable\n')

    def test_fuzz_no_crash(self):
        rng = random.Random(11649)
        results = []
        for _ in range(200):
            raw = bytes(rng.randrange(256) for _ in range(rng.randrange(70)))
            code, output = classify(raw)
            self.assertIn(code, (0, 1))
            self.assertEqual(output.count('\n'), 1)
            results.append(str(code) + output)
        for _ in range(200):
            raw = bytes(rng.choice(b'RFabcdefABCDEF0123456789 -') for _ in range(rng.randrange(40)))
            if rng.choice((False, True)):
                raw += b'\n'
            code, output = classify(raw)
            self.assertIn(code, (0, 1))
            self.assertEqual(output.count('\n'), 1)
            results.append(str(code) + output)
        self.assertEqual(hashlib.md5(''.join(results).encode()).hexdigest(), '21e9879eeca7349658580208d3a785f1')


CASES = {
    'hyphen_bad_char': (b'RF71-2348231', 'bad-char'),
    'tab_bad_char': (b'RF\t712348231', 'bad-char'),
    'crlf_bad_char': (b'RF712348231\r\n', 'bad-char'),
    'two_lf_bad_char': (b'RF712348231\n\n', 'bad-char'),
    'internal_lf_bad_char': (b'RF71234823\n1', 'bad-char'),
    'nul_bad_char': (b'RF71' + chr(0).encode(), 'bad-char'),
    'fullwidth_digit_bad_char': ('RF71１'.encode(), 'bad-char'),
    'high_byte_bad_char': (b'RF71' + bytes([128]), 'bad-char'),
    'short_hyphen_is_bad_char': (b'RF-', 'bad-char'),
    'empty_bad_length': (b'', 'bad-length'),
    'lone_lf_bad_length': (b'\n', 'bad-length'),
    'spaces_only_bad_length': (b'   ', 'bad-length'),
    'length_3_bad_length': (b'RF7', 'bad-length'),
    'length_26_bad_length': (b'RF00' + b'A' * 22, 'bad-length'),
    'length_25_upper_passes': (b'RF47' + b'A' * 21, None),
    'length_25_lower_passes': (b'RF47' + b'a' * 21, None),
    'bad_prefix_lower_rf': (b'rf712348231', 'bad-prefix'),
    'bad_prefix_other': (b'AB712348231', 'bad-prefix'),
    'bad_prefix_before_digits': (b'rfXA', 'bad-prefix'),
    'bad_digits_first': (b'RFXA', 'bad-digits'),
    'bad_digits_second': (b'RF2A', 'bad-digits'),
    'bad_digits_lower': (b'RF2a', 'bad-digits'),
    'annex_b': (b'RF712348231', None),
    'annex_b_print': (b'RF71 2348 231', None),
    'space_inside_prefix': (b'R F712348231', None),
    'irregular_spaces': (b'RF7123 48231', None),
    'repeated_spaces': (b'RF71  2348  231', None),
    'annex_b_bad_digit': (b'RF712348232', 'bad-check'),
    'annex_a': (b'RF68539007547034', 'bad-check'),
    'annex_a_print': (b'RF68 5390 0754 7034', 'bad-check'),
    'body54_98': (b'RF9854', None),
    'body54_01': (b'RF0154', None),
    'body54_00': (b'RF0054', 'bad-check'),
    'body54_99': (b'RF9954', 'bad-check'),
    'body72_97': (b'RF9772', None),
    'body72_00': (b'RF0072', None),
    'body72_01': (b'RF0172', 'bad-check'),
    'body36_02': (b'RF0236', None),
    'body36_99': (b'RF9936', None),
    'body36_00': (b'RF0036', 'bad-check'),
    'letter_a_upper': (b'RF25A', None),
    'letter_a_lower': (b'RF25a', None),
    'letter_z_upper': (b'RF29Z', None),
    'letter_z_lower': (b'RF29z', None),
    'middle_letter': (b'RF652A3', None),
    'empty_reference': (b'RF04', None),
    'trailing_lf_kept_out': (b'RF712348231\n', None),
}


def make_case(raw, error):
    def test(self):
        if error:
            expected = (1, 'error ' + error + '\n')
        else:
            expected = (0, 'rf-creditor-check ' + raw.rstrip(b'\n').replace(b' ', b'').decode('ascii') + '\n')
        self.assertEqual(classify(raw), expected)
    return test


for name, (raw, error) in CASES.items():
    setattr(Tests, 'test_' + name, make_case(raw, error))

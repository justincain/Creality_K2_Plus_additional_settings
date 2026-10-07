import importlib.util
import json
from pathlib import Path
import re
import shlex
import tempfile
import unittest
from types import SimpleNamespace as NS

spec = importlib.util.spec_from_file_location("candidate", Path(__file__).with_name("k2_profile_bed.py"))
candidate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, text, name="PCTG benchy #1.gcode"):
        p = self.root / name
        p.write_text(text)
        return p

    def test_profile_and_quoted_filename(self):
        p = self.file('; ignored\nSTART_PRINT EXTRUDER_TEMP=270 BED_TEMP=85 ; test\n')
        self.assertEqual(candidate.read_bed_target(str(p), str(self.root)), 85)

    def test_no_profile_uses_stock(self):
        self.assertIsNone(candidate.read_bed_target(str(self.file('G28\n')), str(self.root)))

    def test_invalid_values_stop_before_preparation(self):
        for value in ('nan', 'inf', '-1', '121', 'bad'):
            with self.subTest(value=value):
                p = self.file('START_PRINT BED_TEMP=' + value)
                with self.assertRaises(ValueError):
                    candidate.read_bed_target(str(p), str(self.root))

    def test_outside_path_rejected(self):
        with self.assertRaises(ValueError):
            candidate.read_bed_target('/etc/passwd', str(self.root))

    def test_commented_and_partial_commands_ignored(self):
        p = self.file('; START_PRINT BED_TEMP=99\nSTART_PRINT_EXTRA BED_TEMP=99\nSTART_PRINT BED_TEMP=80\n')
        self.assertEqual(candidate.read_bed_target(str(p), str(self.root)), 80)

    def test_truncated_last_line_ignored(self):
        p = self.file(';' + 'x' * (candidate.HEADER_LIMIT - 20) + '\nSTART_PRINT BED_TEMP=85')
        self.assertIsNone(candidate.read_bed_target(str(p), str(self.root)))

    def test_original_handler_receives_new_target_and_unchanged_other_params(self):
        p = self.file('START_PRINT BED_TEMP=85 EXTRUDER_TEMP=270\n')
        received = []
        # Reproduce stock handler's reparse of the command line.
        def original(gcmd):
            received.append(dict(part.split('=', 1) for part in shlex.split(gcmd.get_commandline())[1:]))
        create = lambda command, line, params: NS(get_commandline=lambda: line)
        obj = candidate.ProfileBedPreparation.__new__(candidate.ProfileBedPreparation)
        obj.gcode_root = str(self.root)
        obj.gcode = NS(create_gcode_command=create)
        obj.original = original
        obj.last_result = {}
        params = {'GCODE_FILE': str(p), 'PROBE_COUNT': '9,9'}
        gcmd = NS(get_command_parameters=lambda: params, respond_info=lambda text: None, error=ValueError)
        obj.cmd_prepare(gcmd)
        self.assertEqual(received, [dict(params, BED_TEMP='85.000')])
        self.assertNotIn('BED_TEMP', params)

    def test_explicit_target_preserved(self):
        obj = candidate.ProfileBedPreparation.__new__(candidate.ProfileBedPreparation)
        received = []
        obj.original = received.append
        gcmd = NS(get_command_parameters=lambda: {'BED_TEMP': '90', 'GCODE_FILE': '/not/read.gcode'})
        obj.cmd_prepare(gcmd)
        self.assertEqual(received, [gcmd])

    def test_missing_file_prevents_original_call(self):
        obj = candidate.ProfileBedPreparation.__new__(candidate.ProfileBedPreparation)
        obj.gcode_root = str(self.root)
        received = []
        obj.original = received.append
        gcmd = NS(get_command_parameters=lambda: {'GCODE_FILE': str(self.root/'absent.gcode')}, error=ValueError)
        with self.assertRaises(ValueError):
            obj.cmd_prepare(gcmd)
        self.assertEqual(received, [])


if __name__ == '__main__':
    unittest.main()

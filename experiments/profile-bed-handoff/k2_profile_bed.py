"""Supply a file's bed target to stock early print preparation.

K2 firmware 1.1.6.1 integration: retain the existing preparation handler.
No mesh/probe/CFS handler or thermal protection is replaced.
"""
import math
import os
import re
import shlex

COMMAND = "BED_MESH_CALIBRATE_START_PRINT"
HEADER_LIMIT = 262144


def read_bed_target(filename, gcode_root):
    root = os.path.realpath(gcode_root)
    path = os.path.realpath(filename if os.path.isabs(filename)
                            else os.path.join(root, filename))
    if os.path.commonpath([root, path]) != root:
        raise ValueError("Print file is outside the configured G-code directory")
    if not path.lower().endswith(".gcode"):
        return None
    with open(path, "rb") as handle:
        data = handle.read(HEADER_LIMIT)
    # A truncated final line cannot supply a temperature.
    lines = data.split(b"\n")
    if len(data) == HEADER_LIMIT:
        lines.pop()
    for raw in lines:
        line = raw.decode("utf-8", "replace").split(";", 1)[0].strip()
        if not re.match(r"^START_PRINT(?:\s|$)", line, re.I):
            continue
        args = dict(part.split("=", 1) for part in shlex.split(line)[1:])
        args = {key.upper(): value for key, value in args.items()}
        if "BED_TEMP" not in args:
            return None
        value = float(args["BED_TEMP"])
        if not math.isfinite(value) or not 0 <= value <= 120:
            raise ValueError("START_PRINT bed temperature must be between 0 and 120 C")
        return value
    return None


class ProfileBedPreparation:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.gcode = self.printer.lookup_object("gcode")
        self.original = None
        self.last_result = {"state": "not_used"}
        self.printer.register_event_handler("klippy:ready", self._ready)
        self.gcode.register_command("K2_PROFILE_BED_CHECK", self.cmd_check,
                                    desc="Read file bed target without preparing or heating")

    def _ready(self):
        self.gcode_root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname
        self.original = self.gcode.register_command(COMMAND, None)
        if self.original is None:
            raise self.printer.config_error("Stock print preparation handler is missing")
        self.gcode.register_command(COMMAND, self.cmd_prepare)

    def get_status(self, eventtime):
        return dict(self.last_result)

    def _target(self, gcmd, filename):
        try:
            return read_bed_target(filename, self.gcode_root)
        except (OSError, ValueError) as error:
            raise gcmd.error("K2 profile bed: %s" % error)

    def cmd_check(self, gcmd):
        target = self._target(gcmd, gcmd.get("FILENAME"))
        gcmd.respond_info("K2 profile bed: file target=%s; no preparation performed" % target)

    def cmd_prepare(self, gcmd):
        params = dict(gcmd.get_command_parameters())
        if "BED_TEMP" in params or not params.get("GCODE_FILE"):
            self.last_result = {"state": "stock_explicit_or_manual"}
            return self.original(gcmd)
        target = self._target(gcmd, params["GCODE_FILE"])
        if target is None:
            self.last_result = {"state": "stock_no_header_target"}
            gcmd.respond_info("K2 profile bed: no header target; retaining stock preparation")
            return self.original(gcmd)
        params["BED_TEMP"] = "%.3f" % target
        # The stock registered handler reparses the command line; passing only
        # modified params would silently discard the new target on this fork.
        commandline = COMMAND + " " + " ".join(
            "%s=%s" % (key, shlex.quote(str(value)))
            for key, value in params.items())
        forwarded = self.gcode.create_gcode_command(COMMAND, commandline, params)
        self.last_result = {"state": "file_target_forwarded", "bed_target": target}
        gcmd.respond_info("K2 profile bed: forwarding file bed target %.1f C to stock preparation" % target)
        return self.original(forwarded)


def load_config(config):
    return ProfileBedPreparation(config)

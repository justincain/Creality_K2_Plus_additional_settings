"""Minimal shell-command bridge for trusted, installer-owned K2 macros."""

import logging
import os
import shlex
from subprocess import PIPE, Popen


class ShellCommand:
    def __init__(self, config):
        self.name = config.get_name().split()[-1]
        self.reactor = config.get_printer().get_reactor()
        self.gcode = config.get_printer().lookup_object("gcode")
        self.command = config.get("command")
        self.timeout = config.getfloat("timeout", 2.0, above=0.0)
        self.verbose = config.getboolean("verbose", True)
        self.gcode.register_mux_command(
            "RUN_SHELL_COMMAND",
            "CMD",
            self.name,
            self.cmd_RUN_SHELL_COMMAND,
            desc="Run a registered shell command",
        )

    cmd_RUN_SHELL_COMMAND_help = "Run a registered shell command"

    def cmd_RUN_SHELL_COMMAND(self, gcmd):
        params = gcmd.get("PARAMS", default="")
        try:
            argv = shlex.split(self.command)
            if params:
                argv.extend(shlex.split(params))
        except ValueError as exc:
            raise gcmd.error("Bad shell command: %s" % (exc,))

        try:
            process = Popen(argv, stdout=PIPE, stderr=PIPE)
        except Exception as exc:
            raise gcmd.error("Unable to start shell command: %s" % (exc,))

        # Waiting here must yield to Klipper: camera startup includes sleeps.
        # Bound both captured output and pipe reads on each reactor iteration.
        chunks = {process.stdout: bytearray(), process.stderr: bytearray()}
        deadline = self.reactor.monotonic() + self.timeout
        timed_out = False
        try:
            for stream in chunks:
                os.set_blocking(stream.fileno(), False)
            while True:
                # Sample exit before draining to include the child's final output.
                finished = process.poll() is not None
                drained = True
                for stream, data in chunks.items():
                    for _ in range(16):
                        try:
                            chunk = os.read(stream.fileno(), 4096)
                        except BlockingIOError:
                            break
                        if not chunk:
                            break
                        room = 65536 - len(data)
                        if room > 0:
                            data.extend(chunk[:room])
                    else:
                        drained = False
                if finished and drained:
                    break
                if (not finished and not timed_out
                        and self.reactor.monotonic() >= deadline):
                    try:
                        process.kill()
                    except ProcessLookupError:
                        pass
                    timed_out = True
                self.reactor.pause(self.reactor.monotonic() + 0.05)
        finally:
            if process.poll() is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
            for stream in chunks:
                stream.close()
        stdout, stderr = chunks[process.stdout], chunks[process.stderr]
        if timed_out:
            raise gcmd.error("Shell command timed out after %.1f seconds" % self.timeout)

        out = (stdout or b"").decode("utf-8", errors="replace").strip()
        err = (stderr or b"").decode("utf-8", errors="replace").strip()
        if self.verbose and out:
            gcmd.respond_info(out)
        if self.verbose and err:
            gcmd.respond_info(err)
        if process.returncode:
            logging.warning(
                "shell command %s exited with %d", self.name, process.returncode
            )
            raise gcmd.error(
                "Shell command %s failed with exit code %d"
                % (self.name, process.returncode)
            )


def load_config_prefix(config):
    return ShellCommand(config)

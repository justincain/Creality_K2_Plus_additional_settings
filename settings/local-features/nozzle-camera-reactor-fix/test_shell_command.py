import importlib.util
import pathlib
import shlex
import sys
import time
import unittest

spec = importlib.util.spec_from_file_location('helper', pathlib.Path(__file__).with_name('gcode_shell_command.py'))
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)

class Reactor:
    def __init__(self): self.ticks = 0
    def monotonic(self): return time.monotonic()
    def pause(self, until):
        self.ticks += 1
        time.sleep(max(0, until-time.monotonic()))

class Gcmd:
    def __init__(self, params=''): self.params, self.output = params, []
    def get(self, name, default=''): return self.params
    def error(self, msg): return RuntimeError(msg)
    def respond_info(self, msg): self.output.append(msg)

class Tests(unittest.TestCase):
    def run_child(self, code, timeout=2, params=''):
        obj = helper.ShellCommand.__new__(helper.ShellCommand)
        obj.reactor, obj.name, obj.timeout, obj.verbose = Reactor(), 'test', timeout, True
        obj.command = shlex.join([sys.executable, '-c', code])
        g = Gcmd(params)
        return obj, g
    def test_yields_during_wait_and_captures_final_output(self):
        o,g = self.run_child('import time; time.sleep(.25); print("final",flush=True)')
        o.cmd_RUN_SHELL_COMMAND(g)
        self.assertGreaterEqual(o.reactor.ticks,4)
        self.assertEqual(g.output,['final'])
    def test_drains_both_pipes_without_deadlock_and_bounds_capture(self):
        o,g = self.run_child('import sys; sys.stdout.write("a"*300000); sys.stderr.write("b"*300000)')
        o.cmd_RUN_SHELL_COMMAND(g)
        self.assertEqual([len(x) for x in g.output],[65536,65536])
        self.assertGreater(o.reactor.ticks,0)
    def test_timeout_yields_and_kills(self):
        o,g = self.run_child('import time; time.sleep(30)',timeout=.15)
        start=time.monotonic()
        with self.assertRaisesRegex(RuntimeError,'timed out'): o.cmd_RUN_SHELL_COMMAND(g)
        self.assertLess(time.monotonic()-start,1)
        self.assertGreaterEqual(o.reactor.ticks,3)
    def test_nonzero_reports_diagnostics(self):
        o,g=self.run_child('import sys; print("failure",file=sys.stderr); sys.exit(3)')
        with self.assertRaisesRegex(RuntimeError,'exit code 3'): o.cmd_RUN_SHELL_COMMAND(g)
        self.assertEqual(g.output,['failure'])
    def test_literal_params_no_shell_expansion(self):
        o,g=self.run_child('import sys; print(sys.argv[1])',params=shlex.quote('$(touch /tmp/should-not-exist); literal'))
        o.cmd_RUN_SHELL_COMMAND(g)
        self.assertEqual(g.output,['$(touch /tmp/should-not-exist); literal'])
    def test_invalid_quotes(self):
        o,g=self.run_child('pass',params='"')
        with self.assertRaisesRegex(RuntimeError,'Bad shell command'): o.cmd_RUN_SHELL_COMMAND(g)
    def test_missing_executable(self):
        o,g=self.run_child('pass'); o.command='/nonexistent-k2-test'
        with self.assertRaisesRegex(RuntimeError,'Unable to start'): o.cmd_RUN_SHELL_COMMAND(g)

if __name__=='__main__': unittest.main(verbosity=2)

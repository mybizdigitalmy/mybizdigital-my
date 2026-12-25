"""Exercise the prompt in a real Linux pseudo-terminal using synthetic values."""
import pexpect
import sys
import unittest
from pathlib import Path

class Masked(unittest.TestCase):
    def start(self,expected):
        code="""import runpy, termios, sys
f=runpy.run_path('mbd-020e.py')['masked']
old=termios.tcgetattr(0)
try:
    result=f('Example',2048)
    assert result==sys.argv[1]
except KeyboardInterrupt:
    print('cancelled')
assert termios.tcgetattr(0)==old
print('restored')
"""
        p=pexpect.spawn(sys.executable,['-c',code,expected],cwd=str(Path(__file__).parent),encoding='utf8',timeout=5)
        self.addCleanup(p.close)
        p.expect_exact('0 chars')
        return p
    def test_edit(self):
        p=self.start('a@b.test')
        p.sendline('')
        p.expect_exact('No input received')
        p.send('mistake')
        p.expect_exact('7 chars')
        self.assertNotIn('mistake',p.before)
        p.sendcontrol('u')
        p.expect_exact('0 chars')
        p.send('ax\x7f@b.test')
        p.expect_exact('8 chars')
        self.assertNotIn('@b.test',p.before)
        p.sendline('')
        p.expect_exact('restored')
    def test_long_paste(self):
        p=self.start('x'*2048)
        p.send('x'*2048)
        p.expect_exact('2048 chars')
        self.assertNotIn('xxxx',p.before)
        p.sendline('')
        p.expect_exact('restored')
    def test_cancel(self):
        p=self.start('')
        p.sendcontrol('c')
        p.expect_exact('cancelled')
        p.expect_exact('restored')
unittest.main()

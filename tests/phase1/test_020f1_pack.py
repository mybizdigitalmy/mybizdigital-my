import contextlib, io, shutil, sys, tempfile, unittest
from pathlib import Path
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'infra'/'020f1'))
from prepare import ROOT, stage

class BuildContext(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)
        shutil.copytree(ROOT/'functions',self.path/'functions',ignore=shutil.ignore_patterns('node_modules'))
        shutil.copytree(ROOT/'infra'/'020f',self.path/'infra'/'020f')
        self.zip=self.path/'package.zip'

    def test_exclusions_and_identities(self):
        for name in ['.env','private.key','extra.mjs']:
            (self.path/'functions'/name).write_text('excluded fixture')
        with contextlib.redirect_stdout(io.StringIO()) as out:stage(self.zip,self.path)
        with ZipFile(self.zip) as z:
            self.assertEqual(len(z.namelist()),7)
            self.assertFalse(any(b'excluded fixture' in z.read(p) for p in z.namelist()))
        self.assertIn('--build-service-account=projects/mybizdigital-staging/serviceAccounts/mbd-staging-builder@mybizdigital-staging.iam.gserviceaccount.com',out.getvalue())
        self.assertIn('--service-account=mbd-newsletter@',out.getvalue())
        self.assertIn('--no-allow-unauthenticated',out.getvalue())
        self.assertRaises(FileExistsError,stage,self.zip,self.path)

    def test_hash_drift(self):
        (self.path/'functions'/'website-020f.mjs').write_text('changed')
        self.assertRaises(ValueError,stage,self.zip,self.path)
        self.assertFalse(self.zip.exists())

if __name__=='__main__':unittest.main()

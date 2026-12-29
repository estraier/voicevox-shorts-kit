"""Regression checks in isolated directories. No engine or network needed."""
import unittest, tempfile, subprocess, sys, zipfile, shutil, json
from pathlib import Path
from distribution import public_files,PREFIX
from workspace import DEFAULTS,WORK,ROOT
from speech import parse_story
from subtitles import make_cues

class KitTest(unittest.TestCase):
    def test_story(self):
        scenes=parse_story(ROOT/'examples/story.md')
        self.assertEqual([len(lines) for n,lines in scenes],[2]*4)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'story.md'
            p.write_text('## シーン2\n### 音声\nずんだもん：テスト')
            with self.assertRaises(ValueError): parse_story(p)

    def test_subtitles(self):
        cfg=json.loads((ROOT/'defaults/config.json').read_text())
        rows=[dict(who='ずんだもん',text='雨の公園を歩いていると、'*7+'晴れた。',start=0,end=18)]
        srt=make_cues(rows,cfg,fmt='srt')
        ass=make_cues(rows,cfg)
        self.assertEqual(len(srt),1)
        self.assertTrue(srt[0].lines[0].startswith('ずんだもん：'))
        self.assertGreater(len(ass),1)
        self.assertNotIn('ずんだもん',ass[0].lines[0])

    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'kit with space'
            for name,src in public_files().items():
                dest=p/name
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,dest)
            def run(*args):
                subprocess.run([sys.executable,*args],cwd=p,check=True,stdout=subprocess.PIPE)
            run('generate.py','--estimate')
            run('release.py')
            z=p/'dist/voicevox-shorts-kit.zip'
            original=z.read_bytes()
            secret=b'private-sentinel-002'
            for f in ('story.md','images/01.png','materials/input.jpg','audio/music.wav','output/temp','cache/temp','unknown.txt','.env'):
                (p/f).write_bytes(secret)
            (p/'.git').mkdir()
            (p/'.git/HEAD').write_bytes(secret)
            run('package.py')
            with zipfile.ZipFile(next((p/'dist').glob('project-*.zip'))) as a:
                self.assertEqual(a.read(PREFIX+'story.md'),secret)
                self.assertNotIn(PREFIX+'materials/input.jpg',a.namelist())
            run('release.py')
            self.assertEqual(original,z.read_bytes())
            run('reset.py')
            self.assertEqual((p/'story.md').read_bytes(),secret)
            run('reset.py','--apply')
            backup=next(Path(tmp).glob('shorts-kit-backup-*'))
            for f in ('story.md','images/01.png','materials/input.jpg'):
                self.assertEqual((backup/f).read_bytes(),secret)
            for f in ('unknown.txt','.env','.git/HEAD'):
                self.assertEqual((p/f).read_bytes(),secret)
            for f in DEFAULTS:
                self.assertEqual((p/f).read_bytes(),(p/'defaults'/f).read_bytes())
            for d in WORK: self.assertFalse(list((p/d).iterdir()))
            run('release.py')
            self.assertEqual(original,z.read_bytes())

    def test_old_script_and_bubbles(self):
        from panels import fit
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'story.md'
            p.write_text('## シーン1\nずんだもん：ひとつ。\n四国めたん：ふたつ。')
            self.assertEqual(len(parse_story(p)[0][1]),2)
        self.assertEqual(fit('前半|後半')[0],['前半','後半'])
        with self.assertRaises(ValueError): fit('こ'*400)

    def test_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for name in ('clean.py','distribution.py','workspace.py'): shutil.copyfile(ROOT/name,p/name)
            for d in ('output/sample','output/samples','examples','output','images'):
                (p/d).mkdir(parents=True,exist_ok=True)
                (p/d/'keep').touch()
            subprocess.run([sys.executable,'clean.py'],cwd=p,check=True,stdout=subprocess.PIPE)
            self.assertTrue((p/'output/sample/keep').exists())
            subprocess.run([sys.executable,'clean.py','--apply'],cwd=p,check=True,stdout=subprocess.PIPE)
            for d in ('output/sample','output/samples'): self.assertFalse((p/d).exists())
            for d in ('examples','output','images'): self.assertTrue((p/d/'keep').exists())

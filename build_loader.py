"""Export a verified local soundtrack installation as an AOT3 file mod."""
from pathlib import Path, PureWindowsPath
import sys, hashlib, json, os, re, tempfile, zipfile

GAME = Path(sys.argv[1]).resolve()
OUT = Path(__file__).resolve().parent
PREFIX = 'aot3mods/files/Anime Soundtrack/'
RELEASE = OUT/'AOT3-Anime-Soundtrack-R30-ModLoader.zip'

def require(value, why):
    if not value:
        raise RuntimeError(why)

def sha(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def build():
    manifest = (GAME.parents[1]/'appmanifest_2916700.acf').read_text()
    require(re.search(r'"buildid"\s+"26917873"',manifest),'Steam build mismatch')
    db = json.loads((OUT/'revisao.json').read_text())
    files = {PureWindowsPath(k).as_posix():v for k,v in db.items()}
    require(len(files)==8,'incomplete reference')
    for key,meta in files.items():
        path = GAME/key
        require(path.resolve().is_relative_to((GAME/'asset').resolve()),key)
        require(path.suffix in {'.arc','.rdb','.file','.fdata'},key)
        require(path.stat().st_size==meta['size'],key)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        stage = Path(tmp)/'build.zip'
        with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for key in files:
                print('Packing',key,flush=True)
                z.write(GAME/key,PREFIX+key)
        with zipfile.ZipFile(stage) as z:
            require(z.namelist()==[PREFIX+k for k in files],'Unexpected paths')
            z.extractall(tmp)
        for key,meta in files.items():
            path = Path(tmp)/PREFIX/key
            require(path.stat().st_size==meta['size'] and sha(path)==meta['new'],key)
            print('Verified',key,flush=True)
        digest = sha(stage)
        os.replace(stage,RELEASE)
        RELEASE.with_suffix('.sha256').write_text(digest+'  '+RELEASE.name+'\n',encoding='ascii')
        print('Verified archive',digest,RELEASE.stat().st_size,flush=True)

if __name__=='__main__':
    build()

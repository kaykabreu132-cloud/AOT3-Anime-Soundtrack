import ctypes
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import winreg
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.executable).parent if getattr(sys,'frozen',False) else HERE
CONFIG = json.loads((HERE/'revisao.json').read_text(encoding='utf8'))
HEADER = struct.Struct('<QII')
NONE = 2**64 - 1
CHUNK = 65536

def check(ok, message):
    if not ok:
        raise ValueError(message)

def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()

def locate():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
            steam = Path(winreg.QueryValueEx(key,'SteamPath')[0])
    except OSError:
        steam = Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Steam'
    roots = [steam]
    vdf = steam/'steamapps/libraryfolders.vdf'
    if vdf.is_file():
        roots += [Path(p.replace('\\\\','\\')) for p in re.findall(r'"path"\s+"([^"]+)"',vdf.read_text(errors='replace'))]
    for root in roots:
        manifest = root/'steamapps/appmanifest_2916700.acf'
        if manifest.is_file():
            for name in re.findall(r'"installdir"\s+"([^"]+)"',manifest.read_text(errors='replace')):
                game = manifest.parent/'common'/name
                if (game/'AOT3.exe').is_file():
                    return str(game)
    return ''

def closed():
    cmd = Path(os.environ['SystemRoot'])/'System32/tasklist.exe'
    listing = subprocess.check_output([str(cmd),'/FI','IMAGENAME eq AOT3.exe','/NH'],creationflags=0x08000000)
    check(b'aot3.exe' not in listing.lower(),'Feche o A.O.T. 3 para continuar.')

def inspect(game):
    check((game/'AOT3.exe').is_file(),'Escolha a pasta que contém AOT3.exe.')
    manifest = game.parents[1]/'appmanifest_2916700.acf'
    check(manifest.is_file() and re.search(r'"buildid"\s+"26917873"',manifest.read_text(errors='replace')),
          'Esta beta é para a build Steam 26917873.')

def patch(source, delta, target, info):
    remaining = info['size']
    with source.open('rb') as src, delta.open('rb') as edits, target.open('xb') as out:
        while remaining:
            header = edits.read(HEADER.size)
            check(len(header)==HEADER.size,'Pacote musical incompleto.')
            offset, length, count = HEADER.unpack(header)
            check(0 < length <= min(CHUNK,remaining) and count <= CHUNK+128,'Pacote musical inválido.')
            if offset != NONE:
                check(offset+length <= info['old_size'],'Posição fora do arquivo original.')
                src.seek(offset)
                data = src.read(length)
                check(len(data)==length,'Arquivo original incompleto.')
            else:
                check(count,'Trecho musical ausente.')
            if count:
                blob = edits.read(count)
                dec = zlib.decompressobj()
                decoded = dec.decompress(blob,length+1)
                check(len(blob)==count and len(decoded)==length and dec.eof and not dec.unused_data,'Dados musicais inválidos.')
                if offset == NONE:
                    data = decoded
                else:
                    data = (int.from_bytes(data,'little') ^ int.from_bytes(decoded,'little')).to_bytes(length,'little')
            out.write(data)
            remaining -= length
        check(not edits.read(1),'Pacote musical com dados adicionais.')

def run(game, mode, folder, log=print, progress=lambda n:None, approve=lambda s:True):
    game = Path(game).resolve()
    inspect(game)
    check(mode in {'install','restore','check'},'Operação desconhecida.')
    base = game/'AOT3-Mods/Trilha-Anime-Beta-R30'
    state = base/'estado.json'
    paths = {key:game/key for key in CONFIG}
    backups = {key:base/(info['patch']+'.original') for key,info in CONFIG.items()}
    for path in [base,state,*paths.values(),*backups.values()]:
        check(path.resolve()==path,'Pasta ou arquivo redirecionado. Operação cancelada.')
    check(all(p.is_file() for p in paths.values()),'Arquivos do jogo incompletos.')
    log('Conferindo a build e os oito arquivos…')
    verified = {key:sha(file) for key,file in paths.items()}
    original = all(verified[key]==info['old'] for key,info in CONFIG.items())
    patched = all(verified[key]==info['new'] for key,info in CONFIG.items())
    if mode=='check':
        if patched:
            progress(100)
            return 'Os oito arquivos correspondem à revisão 30.'
        if original and not state.exists():
            progress(100)
            return 'Os oito arquivos estão originais.'
        raise ValueError('Os arquivos diferem da revisão 30. Se uma instalação foi interrompida, use Restaurar.')
    closed()
    if mode=='install':
        check(not base.exists(),'Já existe um backup desta beta. Use Restaurar primeiro.')
        conflicts = [Path(key).name for key,info in CONFIG.items() if verified[key]!=info['old']]
        check(original,'Arquivos diferentes dos originais. Confira outros mods de áudio: '+', '.join(conflicts))
        folder = Path(folder).resolve()
        for info in CONFIG.values():
            delta = folder/info['patch']
            check(delta.is_file() and sha(delta)==info['patch_hash'],'Pasta Musicas incompleta ou alterada. Extraia o ZIP inteiro.')
        need = sum(info['old_size']+info['size'] for info in CONFIG.values())
        prompt = 'Instalar a beta experimental da revisão 30 e guardar uma cópia dos oito arquivos originais?'
    else:
        check(state.is_file() and state.read_text(encoding='utf8')=='Revisão 30\n','Backup desta beta ausente ou inválido.')
        check(set(base.iterdir())=={state,*backups.values()},'Existem arquivos inesperados na pasta do backup.')
        for key,info in CONFIG.items():
            check(verified[key] in {info['old'],info['new']},'Outro mod alterou '+paths[key].name+'.')
            check(backups[key].is_file() and sha(backups[key])==info['old'],'Backup ausente ou alterado.')
        need = sum(info['old_size'] for key,info in CONFIG.items() if verified[key]!=info['old'])
        prompt = 'Restaurar os arquivos originais guardados pela beta?'
    check(shutil.disk_usage(game).free>need+64*1024*1024,
          f'Libere pelo menos {(need+64*1024*1024)/1e9:.1f} GB na unidade do jogo.')
    if not approve(prompt):
        return 'Operação cancelada.'
    with tempfile.TemporaryDirectory(prefix='TrilhaR30-',dir=game) as td:
        tmp = Path(td)
        stage = {}
        if mode=='install':
            copy = tmp/'backup'
            copy.mkdir()
        for i,(key,info) in enumerate(CONFIG.items()):
            target = tmp/(info['patch']+'.stage')
            source = paths[key]
            log(f'Preparando {i+1}/{len(CONFIG)} • {source.name}')
            if mode=='install':
                backup = copy/backups[key].name
                shutil.copyfile(source,backup)
                check(sha(backup)==info['old'],'Arquivo original mudou durante a preparação.')
                patch(backup,folder/info['patch'],target,info)
                check(sha(target)==info['new'],'O arquivo preparado diverge da revisão 30.')
            elif verified[key]!=info['old']:
                shutil.copyfile(backups[key],target)
                check(sha(target)==info['old'],'O backup mudou durante a preparação.')
            else:
                continue
            stage[key] = target
            progress(75*(i+1)/len(CONFIG))
        if mode=='install':
            base.parent.mkdir(exist_ok=True)
            (copy/state.name).write_text('Revisão 30\n',encoding='utf8',newline='\n')
            copy.rename(base)
        for key,target in stage.items():
            closed()
            check(sha(paths[key])==verified[key],'Arquivo alterado durante a instalação. Confira a pasta e use Restaurar.')
            log('Aplicando '+paths[key].name+'…')
            os.replace(target,paths[key])
        field = 'new' if mode=='install' else 'old'
        for key,path in paths.items():
            check(sha(path)==CONFIG[key][field],'Falha de verificação. O backup foi preservado.')
        if mode=='restore':
            base.rename(tmp/'restaurado')
    progress(100)
    return 'Revisão 30 instalada e conferida. Pode abrir o jogo.' if mode=='install' else 'Os oito arquivos originais foram restaurados e conferidos.'


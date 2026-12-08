"""Añade el placeholder E9 a copias actuales de TAB/nonchat; conserva prefijos y títulos."""
import argparse
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]
TOKEN='%astralclan_tag%'


def tab_patch(data):
    count=0
    for group,value in data.items():
        if not isinstance(value,dict):continue
        for key in ('tabprefix','tagprefix'):
            if key in value:
                if not isinstance(value[key],str):raise ValueError('Prefijo TAB no es texto: '+group)
                if TOKEN not in value[key]:value[key]=TOKEN+value[key]
                count+=1
    if not count:raise ValueError('No se encontraron prefijos TAB; revisar archivo actual')
    return data


def chat_patch(data,paths):
    for path in paths:
        parts=path.split('/');node=data
        for part in parts[:-1]:node=node[part]
        old=node[parts[-1]]
        if not isinstance(old,str):raise ValueError('El formato elegido no es texto: '+path)
        if TOKEN not in old:node[parts[-1]]=TOKEN+old
    return data


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tab',type=Path,required=True);ap.add_argument('--nonchat',type=Path,required=True)
    ap.add_argument('--chat-path',action='append',required=True,help='Ruta YAML del formato por /; repetir por canal público')
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out.resolve()
    if not out.is_relative_to((ROOT/'.local').resolve()):raise ValueError('Las configs del servidor deben quedar en .local/')
    out.mkdir(parents=True,exist_ok=False)
    tab=tab_patch(yaml.safe_load(a.tab.read_text(encoding='utf8')))
    chat=chat_patch(yaml.safe_load(a.nonchat.read_text(encoding='utf8')),a.chat_path)
    (out/'groups.yml').write_text(yaml.safe_dump(tab,allow_unicode=True,sort_keys=False),encoding='utf8')
    (out/a.nonchat.name).write_text(yaml.safe_dump(chat,allow_unicode=True,sort_keys=False),encoding='utf8')
    print('Copias privadas preparadas. Revisar formatos, luego tab reload y recarga de nonchat vigente.')

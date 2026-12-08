"""E15: conexiones de animaciones existentes. No genera arte ni abre contenido."""
CLIPS=('attack','hurt','spawn','death','enrage','tinta','descarga','pinza','enroscar','pulso','tridente','mordida','fuego','golpe','latigo','eco_astral','tajo','rugido_astral','coletazo','torbellino')

def skills(plugin):
    return {f'e15_{plugin.lower()}_{clip}':{'Skills':[f'state{{s={clip}}} @self']} for clip in CLIPS}

def cazas_skills():
    animations={'colmena':['telarana','enjambre','salto_colmena','trepar'],
                'eclipse':['aullido','aullido','zarpazo_eclipse','embestida'],
                'brasas':['golpe_magma','escudo_brasas','lluvia_magma','golpe_magma'],
                'vacio':['teletransporte','clones_vacio','pulso_vacio','pulso_vacio']}
    result={f'e4_{k}_{n}':{'Skills':[f'state{{s={state}}} @self']} for k,states in animations.items() for n,state in enumerate(states)}
    result.update({f'e4_{clip}':{'Skills':[f'state{{s={clip}}} @self']} for clip in ('attack','hurt','enrage')})
    return result

def puzzle_art(source, navigation=False):
    """Copia los bytes de Antigravity, incluyendo texturas animadas y sus metadatos."""
    import zipfile
    with zipfile.ZipFile(source) as z:
        return {n:z.read(n) for n in z.namelist() if n.startswith('assets/astral/') and
                ('/acertijo_' in n or navigation and '/lore_' in n)}

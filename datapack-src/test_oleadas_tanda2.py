"""Interpreta los comandos generados para probar la cola real, sin Paper ni red."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import unittest
import yaml
import zipfile
from mobs.mazmorra import MINA, mob_yml, skill_yml, commands
from mobs.mazmorras_data import catalog
from mobs.tanda2 import generate, path, tag, expanded, WAVES
from mobs.terreno import clear, get, solid
from escala import VIDA_JEFE, VIDA_REF, EZ_JEFE, TIER_MAZMORRA

class VM:
    def __init__(self,files,players):
        self.files=files; self.players=players; self.scores={}; self.queue=[]
        self.alive=[]; self.spawned=[]; self.tags=set(); self.calls=0
        self.player_tags=set()

    def score(self,h,o): return self.scores.get((h,o),0)
    @property
    def queue(self):
        # Cola por indices en el controlador (una por copia): pendientes = ad.qm - ad.q.
        return max(0,self.score('@s','ad.qm')-self.score('@s','ad.q'))
    @queue.setter
    def queue(self,value): pass
    def match(self,val,ran):
        if '..' not in ran: return val==int(ran)
        a,b=ran.split('..'); return (not a or val>=int(a)) and (not b or val<=int(b))
    def count(self,selector):
        if selector.startswith('@a'):
            for raw in re.findall(r'tag=([^,\]]+)',selector):
                if (raw.removeprefix('!') in self.player_tags)==raw.startswith('!'):return 0
            return self.players
        wanted=re.search(r'tag=([^,\]]+)',selector)[1]
        return sum(wanted in e['tags'] for e in self.alive)
    def function(self,name):
        self.calls+=1
        if self.calls>100000: raise AssertionError('Cola sin fin')
        if name=='mob/roll': return
        for line in self.files['data/astral/function/'+name+'.mcfunction'].splitlines():
            if self.line(line): break
    def line(self,line):
        if not line or line.startswith('#'): return False
        m=re.fullmatch(r'execute store success score (\S+) (\S+) run (summon .+)',line)
        if m:
            self.line(m[3]); self.scores[m[1],m[2]]=1
            return False
        m=re.fullmatch(r'execute unless entity @s\[tag=([^]]+)\] as @e\[(.+)\] run tag @s add (\S+)',line)
        if m:
            if m[1] not in self.tags:
                excluded=re.findall(r'tag=!([^,]+)',m[2])
                radius=float(re.search(r'distance=\.\.([\d.]+)',m[2])[1])
                for e in self.alive:
                    if (e['type']=='ZOMBIE' and not set(excluded).intersection(e['tags'])
                            and not any(e.get(k) for k in ('BukkitValues','PersistenceRequired','Invulnerable'))
                            and e.get('distance',0)<=radius):
                        e['tags'].append(m[3])
            return False
        # La VM no modela posiciones. Forja ya no tiene fallback lejano: representar
        # un punto valido, igual que el guard de piso de las otras mazmorras.
        m=re.fullmatch(r'execute positioned [-\d.]+ [-\d.]+ [-\d.]+ if entity @a\[distance=8\.\.18,.*run return run function astral:(\S+)',line)
        if m:
            self.function(m[1]); return True
        # Cumbre (28/11): primer intento cerca de un jugador. La VM no tiene posiciones: sigue al punto de siempre.
        if re.fullmatch(r'execute positioned [-\d.]+ [-\d.]+ [-\d.]+ if entity @a\[distance=.*run return run function astral:\S+',line):
            return False
        m=re.fullmatch(r'execute positioned [-\d.]+ [-\d.]+ [-\d.]+ if block .* run return run function astral:(\S+)',line)
        if m:
            # Esta VM comprueba cantidades/cola. El terreno y el fallback se
            # ensayan aparte, con regiones y con Paper real.
            self.function(m[1]); return True
        m=re.fullmatch(r'execute (if|unless) score (\S+) (\S+) matches (\S+) run (.+)',line)
        if m:
            yes=self.match(self.score(m[2],m[3]),m[4])
            return self.line(m[5]) if yes==(m[1]=='if') else False
        # Condiciones encadenadas: `execute <cond1> <cond2> run X` = `execute <cond1> run execute <cond2> run X`.
        m=re.fullmatch(r'execute ((?:if|unless) score \S+ \S+ (?:<|>|<=|>=|=) \S+ \S+) ((?:if|unless) .+)',line)
        if m: return self.line(f'execute {m[1]} run execute {m[2]}')
        m=re.fullmatch(r'execute (if|unless) score (\S+) (\S+) (<|>|<=|>=|=) (\S+) (\S+) run (.+)',line)
        if m:
            a,b=self.score(m[2],m[3]),self.score(m[5],m[6])
            yes={'<':a<b,'>':a>b,'<=':a<=b,'>=':a>=b,'=':a==b}[m[4]]
            return self.line(m[7]) if yes==(m[1]=='if') else False
        m=re.fullmatch(r'execute (if|unless) entity (.+) run (.+)',line)
        if m:
            present=(re.search(r'tag=([^\]]+)',m[2])[1] in self.tags) if m[2].startswith('@s') else self.count(m[2])>0
            return self.line(m[3]) if present==(m[1]=='if') else False
        m=re.fullmatch(r'execute store result score (\S+) (\S+) run execute if entity (.+)',line)
        if m: self.scores[m[1],m[2]]=self.count(m[3]); return False
        m=re.fullmatch(r'execute store result score (\S+) (\S+) run data get storage \S+ queue',line)
        if m: self.scores[m[1],m[2]]=len(self.queue); return False
        if line.startswith('execute as @e'): return False  # mob/roll, testeado por separado
        m=re.fullmatch(r'scoreboard players (set|add|remove) (\S+) (\S+) (-?\d+)',line)
        if m:
            old=self.score(m[2],m[3]); n=int(m[4]); self.scores[m[2],m[3]]=n if m[1]=='set' else old+n*(1 if m[1]=='add' else -1)
            return False
        m=re.fullmatch(r'scoreboard players operation (\S+) (\S+) (=|\*=|/=|\+=|-=|%=) (\S+) (\S+)',line)
        if m:
            a=self.score(m[1],m[2]); b=self.score(m[4],m[5])
            self.scores[m[1],m[2]]={'=':b,'*=':a*b,'+=':a+b,'-=':a-b,'/=':a//b if b else a,'%=':a%b if b else a}[m[3]]
            return False
        m=re.fullmatch(r'return run (.+)',line)
        if m: self.line(m[1]); return True
        m=re.fullmatch(r'data modify storage \S+ queue (set|append) value (.+)',line)
        if m:
            value=json.loads(m[2]); self.queue=deepcopy(value) if m[1]=='set' else self.queue+[value]; return False
        if line.startswith('data remove storage'):
            if 'queue[0]' in line: self.queue.pop(0)
            else: self.queue=[]
            return False
        if line.startswith('function astral:'):
            name=line.split()[1].removeprefix('astral:')
            if 'with storage' in line: self.function(self.queue[0]['fn'].removeprefix('astral:'))
            else: self.function(name)
            return False
        m=re.fullmatch(r'summon minecraft:(\S+) .* (\{.*\})',line)
        if m:
            tags=json.loads(re.search(r'Tags:(\[[^]]*\])',m[2])[1])
            # La reserva vanilla ocupa la misma plaza que su relevo Mythic.
            kind='ASTRAL_GOLEM' if any(t.startswith('ad.golem.') for t in tags) else m[1].upper()
            entity={'type':kind,'tags':tags}; self.alive.append(entity); self.spawned.append(entity); return False
        if line.startswith('tag @s '):
            _,_,op,t=line.split(); self.tags.add(t) if op=='add' else self.tags.discard(t); return False
        if line.startswith('effect '): return False
        if line.startswith('kill @e'):
            wanted=re.search(r'tag=([^,\]]+)',line)[1]
            self.alive=[e for e in self.alive if wanted not in e['tags']]; return False
        if line.startswith('return '): return True
        raise AssertionError('Comando sin interpretar: '+line)

class OleadasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds=[MINA]+[d for d in catalog() if d['key']!='santuario']
        cls.files={'data/astral/function/load.mcfunction':''}; generate(cls.files)

    def test_enjambre_requires_tag_and_adds_thirty_percent_before_pop(self):
        for d in self.ds:
            for room in d['rooms'][:-1]:
                for number,wave in enumerate(room['oleadas'],1):
                    for players in (1,2,5):
                        base=len(expanded(wave,players))
                        for active in (False,True):
                            vm=VM(self.files,players)
                            if active:vm.player_tags.add('astral.e8.enjambre')
                            vm.function(path(d,room)+f'/wave{number}')
                            self.assertEqual(vm.score('@s','ad.qm'),math.ceil(base*1.3) if active else base)

    def test_quantities_caps_arrivals_queue_and_reset_from_commands(self):
        for d in self.ds:
            cap=12 if d['key']=='forja' else 11 if d['key']=='cumbre' else 6
            for r in d['rooms'][:-1]:
                p=path(d,r); t=tag(d,r)
                for n,wave in enumerate(r['oleadas'],1):
                    for players in (1,2,5):
                        with self.subTest(d=d['key'],r=r['id'],n=n,players=players):
                            vm=VM(self.files,players); vm.tags.add(d['key']+'.on'); vm.function(p+f'/wave{n}')
                            arrival=[e for e in vm.alive if t+'.arrival' in e['tags']]
                            self.assertEqual(len(arrival),4 if n==1 and d['key']!='forja' else 0)
                            expected=Counter(expanded(wave,players))
                            self.assertEqual(len(expected) > 0,True)
                            # Dejar saturada la sala durante 15 s: nunca superar el tope.
                            for _ in range(15):
                                vm.function(p+'/tick'); self.assertLessEqual(sum(t+'.wave' in e['tags'] for e in vm.alive),cap)
                            for _ in range(100):
                                vm.alive=[e for e in vm.alive if t+'.wave' not in e['tags']]
                                for _ in range(5): vm.function(p+'/tick')
                                self.assertLessEqual(sum(t+'.wave' in e['tags'] for e in vm.alive),5 if d['key']=='forja' else 3 if d['key']=='cumbre' else 2)
                                if not vm.queue: break
                            else: self.fail('No se vacio la cola')
                            self.assertEqual(Counter(e['type'] for e in vm.spawned if t+'.wave' in e['tags']),expected)
                            if arrival: self.assertIn(d['key']+'.'+r['id']+'.busy',vm.tags)
                            vm.function(p+'/reset'); self.assertFalse(vm.queue)
                            self.assertNotIn(d['key']+'.'+r['id']+'.busy',vm.tags)

    def test_reinforcements_count_and_reset_without_adopting_player_entities(self):
        for d in self.ds:
            for r in d['rooms']:
                p=path(d,r); t=tag(d,r)
                tick=self.files['data/astral/function/'+p+'/tick.mcfunction']
                if r.get('boss_room'):
                    self.assertNotIn('BukkitValues',tick)
                    continue
                self.assertIn('type=minecraft:zombie',tick)
                for guard in ('tag=!astral.pet','tag=!astral.invocacion','tag=!astral.dueno',
                              'tag=!astral.mount_mode','tag=!santuario.adds','nbt=!{BukkitValues:{}}',
                              'nbt=!{PersistenceRequired:1b}','nbt=!{Invulnerable:1b}'):
                    self.assertIn(guard,tick)
                vm=VM(self.files,1); vm.tags.add(d['key']+'.on')
                reinforcement={'type':'ZOMBIE','tags':[]}
                protected=[{'type':kind,'tags':[]} for kind in ('HUSK','DROWNED','ZOMBIE_VILLAGER','ZOMBIFIED_PIGLIN')]
                protected += [{'type':'ZOMBIE','tags':[mark]} for mark in
                              ('ad.vanilla',tag(d,d['rooms'][-1]),'astral.pet','astral.invocacion',
                               'astral.dueno','astral.mount_mode','santuario.adds')]
                protected += [{'type':'ZOMBIE','tags':[],key:True} for key in
                              ('BukkitValues','PersistenceRequired','Invulnerable')]
                protected += [{'type':'ZOMBIE','tags':[],'distance':r['r']+1}]
                vm.alive=[reinforcement]+protected
                vm.function(p+'/tick')
                self.assertIn(t,reinforcement['tags'])
                self.assertIn(d['key']+'.'+r['id']+'.busy',vm.tags)
                self.assertTrue(all(t not in e['tags'] for e in protected))
                vm.function(p+'/reset')
                self.assertEqual(vm.alive,protected)
                vm.tags.add(d['key']+'.fin'); vm.tags.add(d['key']+'.on')
                late={'type':'ZOMBIE','tags':[]}; vm.alive.append(late)
                vm.function(p+'/tick'); self.assertNotIn(t,late['tags'])

    def test_cumbre_completed_plaza_and_worldwide_transition(self):
        d=next(d for d in self.ds if d['key']=='cumbre')
        mobs=yaml.safe_load(mob_yml(d)); skills=yaml.safe_load(skill_yml(d))
        reset=[s for s in mobs['astral_cumbre_control_sala1']['Skills'] if 's=CUMBRE_SALA1_RESET}' in s]
        self.assertTrue(reset)
        self.assertTrue(all(s.endswith('?!hastag{tag=cumbre.fin}') for s in reset))
        limpia=skills['CUMBRE_SALA1_LIMPIA']['Skills']
        for prefix in ('message{','sound{','skill{s=CUMBRE_IR_SALA2}'):
            lines=[s for s in limpia if s.startswith(prefix)]
            self.assertTrue(lines,prefix)
            self.assertTrue(all('@PlayersInWorld' in s for s in lines))
        roll=(Path(__file__).resolve().parents[1]/'build/AstralRPG-Items/data/astral/function/mob/roll.mcfunction').read_text()
        for suffix in ('base set 0','modifier remove minecraft:random_spawn_bonus','modifier remove minecraft:leader_zombie_bonus'):
            self.assertIn('minecraft:spawn_reinforcements '+suffix,roll)

    def test_deployment_override_matches_generated_functions_and_has_no_boss_ticks(self):
        from deploy_cumbre import OUT,ROOT
        with zipfile.ZipFile(OUT) as overlay, zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as base:
            self.assertEqual(len(overlay.namelist()),11)
            for name in overlay.namelist():
                self.assertEqual(overlay.read(name),base.read(name),name)
            for d in self.ds:
                boss='data/astral/function/'+path(d,d['rooms'][-1])+'/tick.mcfunction'
                self.assertNotIn(boss,overlay.namelist())

    def test_exact_wave_specs_and_round_up_total(self):
        for d in self.ds:
            for r,specs in zip(d['rooms'],WAVES[d['key']]):
                # Los golems sustituyen zombis sin cambiar las cantidades originales.
                for wave,spec in zip(r['oleadas'],specs):
                    actual=Counter()
                    for m,n,_ in wave:actual['ZOMBIE' if m=='ASTRAL_GOLEM' else m]+=n
                    self.assertEqual(actual,Counter(dict(spec)))
                for wave in r['oleadas']:
                    base=sum(n for _,n,_ in wave)
                    for players in (1,2,5): self.assertEqual(len(expanded(wave,players)),math.ceil(base*(1+.4*max(0,players-2))))

    def test_vanilla_types_safe_floor_bounds_and_white_plaza(self):
        banned={'PHANTOM','VEX','IRON_GOLEM','SNOW_GOLEM'}
        for d in self.ds:
            for r in d['rooms']:
                if not r.get('boss_room'):
                    for w in r['oleadas']:
                        for m,_,_ in w: self.assertNotIn(m,banned); self.assertFalse(m.startswith('astral_'))
                for x,y,z in r['spawn_points']:
                    from mobs.salas_seguras import safe
                    self.assertTrue(r['floor_range'][0]<=y<=r['floor_range'][1])
                    self.assertTrue(safe(d['world'],(x,y,z)),(d['key'],r['id'],x,y,z))
                    if 'spawn_bounds' in r:
                        lo,hi=r['spawn_bounds']; self.assertTrue(all(a<=math.floor(v)<=b for a,v,b in zip(lo,(x,y,z),hi)))
                    if d['key']=='forja': self.assertTrue(clear(d['world'],x,y,z,2,3))
                    if d['key']=='forja' and not r.get('boss_room'): self.assertTrue(clear(d['world'],x,y,z,3,3))
                    if d['key']=='cumbre' and r['id']=='sala1':
                        self.assertLessEqual(math.hypot(x+0-r['llegada'][0],z-r['llegada'][2]),25)
                        self.assertIn(__import__('mobs.salas_seguras',fromlist=['overlay']).overlay(d['world'],x,y-1,z),('minecraft:snow_block','minecraft:quartz_block','minecraft:smooth_quartz','minecraft:white_concrete','minecraft:white_wool'))
                for x,y,z in r.get('golem_points',[]): self.assertTrue(clear(d['world'],x,y,z,3,3,allow_steps=True))

    def test_boss_health_and_acknowledgement_and_glowing(self):
        for d in self.ds:
            mobs=yaml.safe_load(mob_yml(d)); skills=yaml.safe_load(skill_yml(d)); r=d['rooms'][-1]
            boss=mobs[r['oleadas'][0][0][0]]
            self.assertEqual(boss['Health'],EZ_JEFE[d['key']]*VIDA_REF[TIER_MAZMORRA[d['key']]])
            self.assertEqual(boss['Health'],VIDA_JEFE[d['key']])
            self.assertTrue(boss['Options']['Glowing'])
            self.assertTrue(any('jefe.derrotado' in s and '~onDeath' in s for s in boss['Skills']))
            control=mobs[f'astral_{d["key"]}_control_{r["id"]}']['Skills']
            self.assertTrue(any('jefe.derrotado' in s and '_LIMPIA}' in s for s in control))
            self.assertTrue(any('/arrival' in s for s in skills[d['key'].upper()+'_'+r['id'].upper()+'_INICIO']['Skills']))
        bosque=next(d for d in self.ds if d['key']=='bosque')
        self.assertEqual(yaml.safe_load(mob_yml(bosque))['astral_bosque_chaman']['AIGoalSelectors'][0],'clear')

    def test_transitions_arm_queue_without_a_timer_gap(self):
        for d in self.ds:
            skills=yaml.safe_load(skill_yml(d))
            for r in d['rooms'][:-1]:
                for n in range(1,len(r['oleadas'])+1):
                    name=d['key'].upper()+'_'+r['id'].upper()+('_INICIO' if n==1 else f'_OLA{n}')
                    lines=skills[name]['Skills']
                    self.assertFalse(any(s.startswith('delay ') for s in lines))
                    self.assertTrue(any(path(d,r)+f'/wave{n}' in s for s in lines))

    def test_tier_distribution_from_generated_function(self):
        from escala import PROB_MAZ_MAS,PROB_MAZ_MENOS
        self.assertEqual((PROB_MAZ_MAS,PROB_MAZ_MENOS),(3,10))
        # Ejecutar los mismos rangos de la funcion real, incluidos extremos 1 y 5.
        text=(Path(__file__).resolve().parents[1]/'build/AstralRPG-Items/data/astral/function/mob/tier_mazmorra.mcfunction').read_text()
        self.assertIn('matches 4..13',text)
        for tier in range(1,6):
            result=Counter()
            for roll in range(1,101):
                value=tier
                if roll<=3 and tier<=4: value+=1
                elif 4<=roll<=13 and tier>=2: value-=1
                result[value]+=1
            self.assertEqual(result[tier],87 if 1<tier<5 else 97 if tier==1 else 90)

class ModelSizeTests(unittest.TestCase):
    def test_cumbre_corrected_box_has_room_for_short_movement(self):
        from mobs.entrega_tanda2 import collision,movement
        from mobs.tamanos import SPECIAL,scale
        model,s=SPECIAL['astral_yeti_cumbre']
        self.assertEqual(s,1.2)  # Tamano reducido por el dueno el 28/11.
        sc=scale(model,s,'RAVAGER'); point=(-101.8,30,56.9)
        self.assertEqual(collision('cumbre_hielo',point,'RAVAGER',sc)['bloques_no_aire'],0)
        for samples in movement('cumbre_hielo',point,'RAVAGER',sc).values():
            self.assertTrue(all(p['bloques_no_aire']==0 for p in samples[:2]))

    def test_models_scale_height_and_spawn_load(self):
        from mobs.tamanos import rows,dimensions,scale,VANILLA,preset
        from mobs.mythic import MOBS,escala_mundo
        skills=yaml.safe_load(__import__('mobs.mythic',fromlist=['metaskills']).metaskills())
        from mobs.tanda3a import plant_skills
        skills['AST_MODEL_astral_bosque_planta']=plant_skills()['AST_PLANTA_MODELO']
        for mid,model,s,entity in rows():
            sc=scale(model,s,entity)
            self.assertGreater(sc,0); self.assertLessEqual(sc,16)
            self.assertAlmostEqual(sc,dimensions(model,s)[1]/VANILLA[entity][1],places=6)
            if mid!='astral_mina_guardian':
                # Desde 01/12 la entidad aparece con la escala final de AstralTamanos.
                visual_s=escala_mundo(mid) if mid==model and MOBS.get(mid,{}).get('kind')=='jefe' else s
                final=preset(model,visual_s,entity)
                expected=final[0] if final else scale(model,visual_s,entity)
                self.assertTrue(any('minecraft:scale base set '+str(expected) in v for v in skills['AST_MODEL_'+mid]['Skills']),mid)
        self.assertEqual(dimensions('astral_yeti',8)[1],28)
        self.assertEqual(scale('astral_yeti',8,'RAVAGER'),12.727273)


class SantuarioSinCambiosTests(unittest.TestCase):
    """El Santuario (spiritarena) toma TODAS sus coordenadas del bloque unico de santuario_azeroth.py."""
    def test_sanctuary_outputs_use_single_coordinate_block(self):
        from santuario_azeroth import ARRIVAL, CENTER, RADIUS, BOUNDS
        root=Path(__file__).resolve().parents[1]
        fmt=lambda p:' '.join(map(str,p))
        commands=(root/'build/mazmorras/santuario/comandos.txt').read_text(encoding='utf8')
        self.assertIn('forceload add '+fmt(BOUNDS),commands)
        self.assertIn(','.join(map(str,CENTER)),commands)
        self.assertIn('tp <jugador> '+fmt(ARRIVAL),commands)
        mobs=(root/'build/mythicmobs/mobs/santuario.yml').read_text(encoding='utf8')
        self.assertIn(f'playerwithin{{d={RADIUS}}}',mobs)
        rescue=(root/'build/gameplay/astral_gameplay.sk').read_text(encoding='utf8')
        self.assertIn('at @s run minecraft:tp @s '+fmt(ARRIVAL),rescue)
        for old in ('247.5 57','247.5,57','144 -48 351 159'):
            for text in (commands,mobs,rescue):self.assertNotIn(old,text)

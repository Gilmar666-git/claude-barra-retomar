#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""claude-barra-retomar: barra de estado para Claude Code en Windows.
A status line for Claude Code on Windows.

Muestra lo que Claude Code le entrega por la entrada estándar. No usa internet, no ejecuta
otros programas, no deja procesos en segundo plano y no escribe ningún archivo.
It only prints: no network, no subprocesses, no background processes, no file writes.

Uso / usage:  python -I barra.py [--lang es|en]
"""
import ctypes
import datetime
import json
import math
import os
import re
import sys
import time

RESET = '\033[0m'
BOLD = '\033[1m'
CYAN = '\033[96m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
WHITE = '\033[97m'
# Etiquetas con fondo y texto negro: se ven de lejos y el texto dice el estado, no solo el color.
FONDO_VERDE = '\033[30;102m'
FONDO_AMARILLO = '\033[30;103m'

ANCHO_POR_DEFECTO = 110  # si Claude Code no entrega COLUMNS

TEXTOS = {
    'es': {
        'retomar': 'Retomar: ',
        'remoto_si': ' REMOTO: ACTIVO ',
        'remoto_no': ' REMOTO: no detectado ',
        'remoto_nd': ' REMOTO: ? ',
        'sesion': 'Sesión',
        'semana': 'Semana',
        'restab': 'Restab',
        'ram': 'RAM:%d%%(%.1fGB libre)',
        'dias': ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom'],
        'esfuerzo': {'low': 'bajo', 'medium': 'medio', 'high': 'alto', 'xhigh': 'muy alto', 'max': 'máximo'},
    },
    'en': {
        'retomar': 'Resume: ',
        'remoto_si': ' REMOTE: ON ',
        'remoto_no': ' REMOTE: not detected ',
        'remoto_nd': ' REMOTE: ? ',
        'sesion': 'Session',
        'semana': 'Week',
        'restab': 'Resets',
        'ram': 'RAM:%d%%(%.1fGB free)',
        'dias': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        'esfuerzo': {},
    },
}

CONTROL = re.compile(r'[\x00-\x1f\x7f-\x9f]')
# PowerShell trata estas comillas tipográficas como comillas simples.
COMILLAS_SIMPLES = "'‘’‚‛"
# Un nombre de sesión con estos signos no se pone en el comando: se usa el identificador.
NOMBRE_SEGURO = re.compile('[^\'"`$;&|<>\\\\‘-‟]+')
ID_SEGURO = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]*')


def limpio(valor):
    """Texto sin caracteres de control, para que ningún dato pueda alterar la terminal."""
    return CONTROL.sub(' ', str(valor or '')).strip()


def seg_len(segs):
    return sum(len(t) for t, _ in segs)


def seg_render(segs):
    return ''.join((c + t + RESET) if c else t for t, c in segs)


def get(d, *path):
    cur = d
    for p in path:
        if not isinstance(cur, dict):
            return ''
        cur = cur.get(p)
        if cur is None:
            return ''
    return cur


def num(x):
    try:
        n = float(x)
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) else None


def carpeta_claude():
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')


def leer_json(ruta):
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def estado_remoto(session_id):
    """True = esta sesión tiene la marca de control remoto; False = no se ve la marca;
    None = no se pudo saber. Lee solo los .json de la carpeta "sessions" de Claude Code,
    un dato interno no documentado que puede cambiar en otra versión."""
    if not session_id:
        return None
    carpeta = os.path.join(carpeta_claude(), 'sessions')
    try:
        nombres = os.listdir(carpeta)
    except OSError:
        return None
    registro = None
    for n in nombres:
        if not n.lower().endswith('.json'):
            continue
        r = leer_json(os.path.join(carpeta, n))
        if not isinstance(r, dict) or r.get('sessionId') != session_id:
            continue
        if registro is None or (num(r.get('startedAt')) or 0) > (num(registro.get('startedAt')) or 0):
            registro = r
    if registro is None:
        return None
    marca = registro.get('bridgeSessionId')
    if marca is None or marca == '':
        return False
    return True if isinstance(marca, str) else None


def seg_remoto(estado, t):
    if estado is True:
        return [(t['remoto_si'], BOLD + FONDO_VERDE)]
    if estado is False:
        return [(t['remoto_no'], BOLD + FONDO_AMARILLO)]
    return [(t['remoto_nd'], BOLD + WHITE)]


def color_pct(p):
    return RED if p >= 80 else YELLOW if p >= 50 else GREEN


def rama_git(cwd):
    """Rama actual leyendo .git/HEAD, sin ejecutar git."""
    if not cwd:
        return ''
    try:
        carpeta = os.path.abspath(cwd)
        for _ in range(40):
            marca = os.path.join(carpeta, '.git')
            if os.path.isdir(marca):
                return leer_head(os.path.join(marca, 'HEAD'))
            if os.path.isfile(marca):  # worktrees y submódulos
                with open(marca, 'r', encoding='utf-8') as f:
                    linea = f.read(2000).strip()
                destino = linea[len('gitdir:'):].strip() if linea.startswith('gitdir:') else ''
                # Nunca seguir una ruta de red escrita dentro de un repositorio ajeno.
                if not destino or destino.replace('/', '\\').startswith('\\\\'):
                    return ''
                return leer_head(os.path.join(carpeta, destino, 'HEAD'))
            padre = os.path.dirname(carpeta)
            if padre == carpeta:
                return ''
            carpeta = padre
    except (OSError, ValueError):
        return ''
    return ''


def leer_head(ruta):
    with open(ruta, 'r', encoding='utf-8') as f:
        head = f.read(300).strip()
    if head.startswith('ref: refs/heads/'):
        return limpio(head[len('ref: refs/heads/'):])
    return head[:7] if re.fullmatch(r'[0-9a-f]{40,64}', head) else ''


def leer_ram():
    """(porcentaje usado, GB libres) en el momento, o None si no es Windows."""
    if os.name != 'nt':
        return None

    class Memoria(ctypes.Structure):
        _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in (
                'ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile', 'ullAvailPageFile',
                'ullTotalVirtual', 'ullAvailVirtual', 'ullAvailExtendedVirtual')]

    m = Memoria()
    m.dwLength = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) or not m.ullTotalPhys:
        return None
    usado = 100.0 * (m.ullTotalPhys - m.ullAvailPhys) / m.ullTotalPhys
    return int(round(usado)), m.ullAvailPhys / 1024.0 ** 3


def seg_ram(ram, t):
    if not ram:
        return None
    usado, libre = ram
    col = RED if usado >= 85 else YELLOW if usado >= 65 else GREEN
    return [(t['ram'] % (usado, libre), col)]


def variantes_ruta(cwd):
    p = (cwd or '').replace('/', '\\').rstrip('\\')
    comps = [c for c in p.split('\\') if c]
    if not comps:
        return ['?']
    vs = [p]
    for n in (3, 2):
        if len(comps) > n:
            vs.append('…\\' + '\\'.join(comps[-n:]))
    if comps[-1] not in vs:
        vs.append(comps[-1])
    return vs


def fila_donde(cols, cwd, nombre, rama, ram_segs):
    reserva = (3 + seg_len(ram_segs)) if ram_segs else 0  # " | RAM..."
    presupuesto = cols - reserva
    rama_segs = [(' ' + rama, WHITE)] if rama else []

    def armar(nom, ruta):
        if nom:
            return [(nom, BOLD + CYAN), (' · ', ''), (ruta, CYAN)] + rama_segs
        return [(ruta, BOLD + CYAN)] + rama_segs

    variantes = variantes_ruta(cwd)
    elegido = None
    for ruta in variantes:
        if seg_len(armar(nombre, ruta)) <= presupuesto:
            elegido = armar(nombre, ruta)
            break
    if elegido is None:
        ruta = variantes[-1]
        nom = nombre
        if nom:
            fijo = seg_len(armar('x', ruta)) - 1
            maximo = max(8, presupuesto - fijo)
            nom = nom if len(nom) <= maximo else nom[:maximo - 1] + '…'
        sobra = seg_len(armar(nom, ruta)) - presupuesto
        if sobra > 0:  # se recorta la ruta por la izquierda para no cortar la RAM
            libre = max(10, len(ruta) - sobra)
            ruta = ruta if len(ruta) <= libre else '…' + ruta[-(libre - 1):]
        elegido = armar(nom, ruta)
    if ram_segs:
        elegido = elegido + [(' | ', '')] + ram_segs
    return elegido


def ps_quote(s):
    """Cita literal para PowerShell: comillas simples, duplicando las que haya dentro."""
    return "'" + ''.join(c + c if c in COMILLAS_SIMPLES else c for c in s) + "'"


def cd_powershell(ruta):
    literal = '-LiteralPath ' if ('[' in ruta or ']' in ruta) else ''
    return 'cd ' + literal + ps_quote(ruta)


def fila_retomar(cols, project_dir, nombre, session_id, transcript_path, t):
    """Comando para volver a esta conversación: cd a la carpeta donde se abrió + claude -r.
    /resume solo lista las conversaciones de esa carpeta, por eso la ruta nunca se acorta."""
    if not project_dir or CONTROL.search(project_dir):
        return []
    etiqueta = t['retomar']
    sangria = ' ' * len(etiqueta)
    cds = [cd_powershell(project_dir)]
    home = os.path.expanduser('~')
    if project_dir.lower().startswith(home.lower() + '\\') and not re.search(r'[\[\]]', project_dir):
        cds.append(cd_powershell('~' + project_dir[len(home):]))
    carpeta_tr = os.path.basename(os.path.dirname(transcript_path or ''))
    dudoso = []
    if carpeta_tr and re.sub(r'[^A-Za-z0-9]', '-', project_dir).lower() != carpeta_tr.lower():
        dudoso = [(' (?)', YELLOW)]
    extra = seg_len(dudoso)
    usar_nombre = nombre and not nombre.startswith('-') and NOMBRE_SEGURO.fullmatch(nombre)
    por_nombre = ('claude -r ' + ps_quote(nombre)) if usar_nombre else ''
    por_id = ('claude -r ' + session_id) if ID_SEGURO.fullmatch(session_id or '') else ''
    comandos = [c for c in (por_nombre, por_id) if c]
    if not comandos:
        return []

    for cd in cds:
        for cl in comandos:
            if len(etiqueta + cd + '; ' + cl) + extra <= cols:
                return [[(etiqueta, BOLD + YELLOW), (cd + '; ' + cl, WHITE)] + dudoso]
        for cl in comandos:
            if len(etiqueta + cd) + extra <= cols and len(sangria + cl) <= cols:
                return [[(etiqueta, BOLD + YELLOW), (cd, WHITE)] + dudoso, [(sangria + cl, WHITE)]]
    cd = min(cds, key=len)
    cl = next((c for c in comandos if len(c) <= cols), comandos[-1])
    return [[(cd, WHITE)] + dudoso, [(cl, WHITE)]]


def fila_modelo(cols, d, t):
    modelo = limpio(get(d, 'model', 'display_name') or get(d, 'model', 'id')) or '?'
    nivel = limpio(get(d, 'effort', 'level'))
    s = seg_remoto(estado_remoto(str(d.get('session_id') or '')), t)
    s += [('  ', ''), (modelo, BOLD + WHITE)]
    if nivel:
        s.append((' · ' + t['esfuerzo'].get(nivel, nivel), WHITE))
    version = limpio(d.get('version'))
    if version and seg_len(s) + len(version) + 4 <= cols:
        s.append((' (v%s)' % version, ''))
    return s


def texto_reinicio(epoch, t):
    """Hora local de reinicio en 12 h; con el día si no es hoy."""
    e = num(epoch)
    if e is None or e <= time.time():
        return ''
    try:
        f = datetime.datetime.fromtimestamp(e)
    except (OverflowError, OSError, ValueError):
        return ''
    s = '%02d:%02d%s' % (f.hour % 12 or 12, f.minute, 'am' if f.hour < 12 else 'pm')
    if f.date() != datetime.date.today():
        s = t['dias'][f.weekday()] + ' ' + s
    return s


def seg_limite(etiqueta, d, clave, con_hora, t):
    p = num(get(d, 'rate_limits', clave, 'used_percentage'))
    if p is None:
        return None
    s = [(etiqueta + ' ', ''), ('%d%%' % int(round(p)), color_pct(p))]
    if con_hora:
        r = texto_reinicio(get(d, 'rate_limits', clave, 'resets_at'), t)
        if r:
            s.append((' · %s %s' % (t['restab'], r), ''))
    return s


def fila_consumo(cols, d, t):
    usado = num(get(d, 'context_window', 'used_percentage'))
    if usado is not None:
        llenos = max(0, min(10, int(usado / 10 + 0.5)))
        ctx = [('[%s%s] %d%%' % ('#' * llenos, '-' * (10 - llenos), int(round(usado))), color_pct(usado))]
    else:
        ctx = [('[----------] --%', '')]
    costo = num(get(d, 'cost', 'total_cost_usd'))
    dur = num(get(d, 'cost', 'total_duration_ms'))

    def armar(nivel):
        # 0 = todo; 1 sin duración; 2 semana sin hora; 3 sesión sin hora; 4 sin semana; 5 sin límites
        segs = list(ctx)
        if costo is not None:
            segs += [('  ', ''), ('$%.2f' % costo, YELLOW)]
        if dur is not None and nivel < 1:
            segs += [('  ', ''), ('%.1fh' % (dur / 3600000.0), '')]
        if nivel < 5:
            sesion = seg_limite(t['sesion'], d, 'five_hour', nivel < 3, t)
            semana = seg_limite(t['semana'], d, 'seven_day', nivel < 2, t) if nivel < 4 else None
            for bloque in (sesion, semana):
                if bloque:
                    segs += [(' | ', '')] + bloque
        return segs

    for nivel in range(6):
        if seg_len(armar(nivel)) <= cols:
            break
    return armar(nivel)


def construir(d, cols, idioma):
    t = TEXTOS[idioma]
    cwd = limpio(get(d, 'workspace', 'current_dir') or d.get('cwd'))
    nombre = limpio(d.get('session_name'))
    project_dir = str(get(d, 'workspace', 'project_dir') or get(d, 'workspace', 'current_dir') or d.get('cwd') or '')
    filas = [fila_donde(cols, cwd, nombre, rama_git(cwd), seg_ram(leer_ram(), t))]
    filas += fila_retomar(cols, project_dir, nombre, str(d.get('session_id') or ''),
                          str(d.get('transcript_path') or ''), t)
    filas.append(fila_modelo(cols, d, t))
    filas.append(fila_consumo(cols, d, t))
    return [seg_render(f) for f in filas]


def emitir(lineas):
    # UTF-8 con \n: en Windows print() pondría \r\n y podría fallar con acentos.
    sys.stdout.buffer.write(('\n'.join(lineas) + '\n').encode('utf-8', errors='replace'))
    sys.stdout.buffer.flush()


def main():
    args = sys.argv[1:]
    idioma = 'en' if args[:2] == ['--lang', 'en'] else 'es'
    try:
        d = json.loads(sys.stdin.buffer.read().decode('utf-8', errors='replace'))
    except ValueError:
        d = {}
    if not isinstance(d, dict):
        d = {}
    try:
        cols = int(os.environ.get('COLUMNS') or 0)
    except ValueError:
        cols = 0
    emitir(construir(d, (cols if cols > 0 else ANCHO_POR_DEFECTO) - 4, idioma))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        emitir(['claude-barra-retomar: error (%s)' % type(e).__name__])
    sys.exit(0)

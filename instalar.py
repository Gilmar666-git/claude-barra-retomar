#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Instala o quita la barra. / Installs or removes the status line.

    python instalar.py                 instalar en español
    python instalar.py --lang en       install in English
    python instalar.py --desinstalar   quitar (o --uninstall)

Solo cambia la clave "statusLine" de settings.json y guarda antes una copia.
It only changes the "statusLine" key of settings.json, after making a backup.
No activa el control remoto ni cambia permisos. / It never enables Remote Control nor changes permissions.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys

NOMBRE = 'claude-barra-retomar'
AQUI = os.path.dirname(os.path.abspath(__file__))


def carpeta_claude():
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')


def leer_settings(ruta):
    if not os.path.exists(ruta):
        return {}
    with open(ruta, 'r', encoding='utf-8-sig') as f:
        texto = f.read()
    if not texto.strip():
        return {}
    datos = json.loads(texto)
    if not isinstance(datos, dict):
        raise ValueError('settings.json')
    return datos


def guardar_json(ruta, datos):
    temporal = ruta + '.tmp-barra'
    with open(temporal, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)
        f.write('\n')
    os.replace(temporal, ruta)


def respaldar(ruta):
    if not os.path.exists(ruta):
        return ''
    copia = ruta + '.bak-barra-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    shutil.copy2(ruta, copia)
    return copia


def es_nuestra(status_line):
    comando = status_line.get('command', '') if isinstance(status_line, dict) else ''
    return NOMBRE + '/barra.py' in str(comando).replace('\\', '/')


def python_disponible():
    """Claude Code ejecutará la orden "python": se comprueba que exista y sea Python 3.8 o más."""
    ruta = shutil.which('python')
    if not ruta:
        return False
    try:
        r = subprocess.run([ruta, '-I', '-c', 'import sys; print(sys.version_info >= (3, 8))'],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and r.stdout.strip() == 'True'


def citar(ruta):
    """Comillas válidas tanto en Git Bash como en PowerShell."""
    ruta = ruta.replace('\\', '/')
    if not any(c in ruta for c in '$`"'):
        return '"' + ruta + '"'
    if "'" not in ruta:
        return "'" + ruta + "'"
    return ''


def instalar(idioma, decir):
    claude = carpeta_claude()
    destino = os.path.join(claude, NOMBRE)
    ajustes = os.path.realpath(os.path.join(claude, 'settings.json'))
    if not python_disponible():
        return decir('No encuentro el comando "python" (3.8 o más). Instálalo marcando "Add Python to PATH". No se cambió nada.',
                     'Command "python" (3.8+) not found. Install it with "Add Python to PATH". Nothing was changed.', 1)
    script = citar(os.path.join(destino, 'barra.py'))
    if not script:
        return decir('La ruta de tu usuario tiene signos que no se pueden citar. No se cambió nada.',
                     'Your user path has characters that cannot be quoted. Nothing was changed.', 1)
    datos = leer_settings(ajustes)

    os.makedirs(destino, exist_ok=True)
    shutil.copyfile(os.path.join(AQUI, 'barra.py'), os.path.join(destino, 'barra.py'))
    actual = datos.get('statusLine')
    if not es_nuestra(actual):
        guardar_json(os.path.join(destino, 'anterior.json'),
                     {'habia': 'statusLine' in datos, 'statusLine': actual})
    copia = respaldar(ajustes)
    datos['statusLine'] = {
        'type': 'command',
        'command': 'python -I %s --lang %s' % (script, idioma),
        'refreshInterval': 10,
    }
    guardar_json(ajustes, datos)
    if actual and not es_nuestra(actual):
        decir('Ya tenías una barra: quedó guardada y vuelve al desinstalar.',
              'You already had a status line: it was saved and comes back on uninstall.')
    if copia:
        decir('Copia de tu settings.json: ' + copia, 'Backup of your settings.json: ' + copia)
    return decir('Listo. Aparecerá en tu próximo mensaje o al abrir Claude Code.',
                 'Done. It shows up on your next message or when you open Claude Code.')


def desinstalar(decir):
    claude = carpeta_claude()
    destino = os.path.join(claude, NOMBRE)
    ajustes = os.path.realpath(os.path.join(claude, 'settings.json'))
    datos = leer_settings(ajustes)
    if es_nuestra(datos.get('statusLine')):
        previo_ruta = os.path.join(destino, 'anterior.json')
        previo = leer_settings(previo_ruta) if os.path.exists(previo_ruta) else {}
        respaldar(ajustes)
        if previo.get('habia'):
            datos['statusLine'] = previo.get('statusLine')
        else:
            del datos['statusLine']
        guardar_json(ajustes, datos)
        decir('settings.json quedó como antes en lo de la barra.', 'Your previous status line setting was restored.')
    else:
        decir('La barra activa no es esta: no se toca settings.json.',
              'The active status line is not this one: settings.json is left alone.')
    for archivo in ('barra.py', 'anterior.json'):
        ruta = os.path.join(destino, archivo)
        if os.path.exists(ruta):
            os.remove(ruta)
    if os.path.isdir(destino) and not os.listdir(destino):
        os.rmdir(destino)
    return decir('Desinstalada.', 'Uninstalled.')


def main():
    args = sys.argv[1:]
    idioma = 'en' if '--lang' in args and args[args.index('--lang') + 1:][:1] == ['en'] else 'es'

    def decir(es, en, codigo=0):
        texto = en if idioma == 'en' or '--uninstall' in args else es
        sys.stdout.buffer.write((texto + '\n').encode(sys.stdout.encoding or 'utf-8', errors='replace'))
        sys.stdout.flush()
        return codigo

    if os.name != 'nt':
        return decir('Esta barra es solo para Windows. No se cambió nada.',
                     'This status line is for Windows only. Nothing was changed.', 1)
    try:
        if '--desinstalar' in args or '--uninstall' in args:
            return desinstalar(decir)
        return instalar(idioma, decir)
    except ValueError:
        return decir('Tu settings.json tiene un error de formato. No se cambió; corrígelo y vuelve a intentar.',
                     'Your settings.json is not valid JSON. It was not changed; fix it and try again.', 1)


if __name__ == '__main__':
    sys.exit(main())

# claude-barra-retomar

[English](README.en.md)

Barra de estado para **Claude Code en Windows**: te dice en qué carpeta estás, cómo volver a esa conversación, si el control remoto está activo y cuánto llevas usado de tu plan.

![Ejemplo de la barra con datos inventados](vista-es.svg)

## Qué muestra

- Nombre de la sesión, carpeta, rama de git y memoria RAM.
- **Retomar:** el comando listo para copiar y volver a esa conversación desde PowerShell.
- **REMOTO:** si la sesión tiene el control remoto activo.
- Modelo, esfuerzo, versión, contexto usado, costo estimado, duración y límites de sesión y de semana.

## Instalar

Necesitas Windows, Claude Code y [Python](https://www.python.org/downloads/) 3.8 o más (marca *Add Python to PATH* al instalarlo).

1. Arriba en esta página: botón **Code** → **Download ZIP**, y descomprime.
2. Abre PowerShell en esa carpeta y ejecuta:

```powershell
python instalar.py
```

La barra aparece con tu próximo mensaje.

## Quitar

```powershell
python instalar.py --desinstalar
```

Si tenías otra barra, vuelve como estaba.

## Qué hace y qué no hace

- La barra solo muestra información. **No usa internet, no envía datos, no ejecuta otros programas y no deja nada corriendo.** (El instalador solo ejecuta `python` una vez, para comprobar tu versión.)
- **No activa el control remoto ni cambia tus permisos.**
- Para armar la barra lee: lo que Claude Code le entrega, el uso de RAM, el archivo `.git/HEAD` de tu carpeta y los registros de sesión de Claude Code (`~/.claude/sessions`) para la etiqueta REMOTO.
- El instalador solo cambia `statusLine` en tu `settings.json`, y antes guarda una copia.

Son dos archivos cortos (`barra.py` e `instalar.py`): puedes leerlos antes de instalar.

## Límites

- La etiqueta REMOTO usa un dato interno de Claude Code que no está documentado y puede cambiar con una actualización. **"No detectado" no garantiza que esté apagado**: si te importa, mira en [claude.ai/code](https://claude.ai/code) si la sesión aparece.
- Los límites de sesión y de semana solo llegan con planes Pro o Max, después de la primera respuesta.
- El costo en dólares es un estimado de Claude Code; con un plan de suscripción no es un cobro.
- Probada en Windows 11. No funciona en Mac ni Linux.
- La barra muestra nombres de sesión y carpetas: revisa tus capturas antes de compartirlas.

---

Proyecto personal, no oficial de Anthropic. Licencia [MIT](LICENSE).

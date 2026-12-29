# Cuando pasa

[Guía de uso](README.md) › Cuando pasa

No hace falta aprenderlo antes. Si ocurre, el agente o el CI te avisan y te proponen qué hacer.

## Con tu trabajo

<details>
<summary>Te piden cambios</summary>

Vuelves con `/empezar` y el número de la tarea, corriges y entregas otra vez. Es una ronda nueva de la misma entrega, y se sella de nuevo.

</details>

<details>
<summary>Quieres cambiar de tarea</summary>

Dile al agente «cambia a la 24»: guarda lo pendiente y trae la otra. Puedes tener hasta 3 tareas activas; las que están en revisión no cuentan.

</details>

<details>
<summary>Te vas unos días</summary>

Una tarea vence a los 14 días sin actividad, con aviso 3 días antes; una corrección de la parte de otra persona, a los 2. Vencer no borra nada: si vuelves y guardas, sigue siendo tuya. Si no vuelves, el responsable puede pasársela a otra persona, y tu trabajo queda archivado.

</details>

<details>
<summary>Necesitas una macro o una referencia nueva</summary>

Con LaTeX, el agente escribe la forma explícita y deja el pedido de la macro para el editor del artículo. Las referencias se agregan a Zotero y se pegan en `pending.bib` de tu parte; el editor las pasa a la bibliografía común.

</details>

<details>
<summary>Trabajas desde el navegador</summary>

Todo funciona igual, salvo soltar una tarea, que se hace desde la terminal o desde Claude Desktop. Abre cada sesión con un solo repositorio: con varios, no se cargan las reglas del proyecto. Recuerda que en la web el código corre en una máquina de la nube que solo ve el repo ([Dónde corre el código](como-funciona.md#dónde-corre-el-código)).

</details>

<details>
<summary>Usas dos cuentas de GitHub, o una computadora compartida</summary>

git suele tener una sola identidad para toda la computadora, y puede ser la de tu otra cuenta o la de otra persona. Los commits que hace aucove quedan a tu nombre de todos modos, porque usa la cuenta de tu token, y te avisa. Para que también queden bien los que hagas a mano, corre en la carpeta del proyecto, con tu nombre y tu dirección `noreply`:

```bash
git config user.name "Tu Nombre"
git config user.email "<número>+<tu-usuario>@users.noreply.github.com"
```

Sin `--global`, valen solo para ese proyecto. `aucove doctor` te da el segundo comando ya completo.

Si un commit ya quedó a nombre de otra cuenta, la validación lo señala en la entrega, y quien la integre puede borrar del mensaje la línea `Co-authored-by` de esa cuenta.

</details>

## Con otras personas

<details>
<summary>Ves un error en la parte de otra persona</summary>

Pídele a tu agente que lo corrija. Aquí Luis encuentra una errata en la introducción, que es de Ana:

> **Luis:** En la introducción, el signo de la ecuación 3 está al revés. Corrígelo.
>
> **Agente:** La introducción es de Ana. Puedo corregirla en una tarea aparte, y ella tendrá que aprobar el cambio. ¿La abro?
>
> **Luis:** Sí.
>
> *El agente abre la tarea 20 y empieza, sin esperar a que nadie la acepte. A Ana le llega un aviso. Luis entrega como siempre; Ana mira el cambio en GitHub y lo aprueba, y después el responsable lo aprueba y lo integra.*

Nada entra en la parte de Ana sin su aprobación, y la corrección queda a nombre de Luis.

Mientras Luis trabaja ahí, nadie más puede empezar una tarea en esa parte, para que no se haga dos veces lo mismo. Por eso una corrección vence antes que las demás tareas: a los 2 días sin actividad.

Si alguien ya está trabajando en esa parte, tu agente te dice quién y te ofrece dejarle la corrección anotada en su tarea, para que la incluya.

</details>

<details>
<summary>Alguien corrige tu parte</summary>

GitHub te avisa cuando empieza, y tu agente te lo recuerda al abrir una sesión. No tienes que hacer nada hasta que llegue la entrega. Entonces ábrela en GitHub, mira el cambio en la pestaña «Files changed» y pulsa «Submit review» → «Approve», o «Request changes» con un comentario. Integrarla le toca al responsable.

Mientras tanto no puedes empezar otra tarea en esa parte. Si la necesitas ya, dile a tu agente «libera la tarea 20», con el número de la corrección: la parte queda libre, y lo que esa persona había hecho se archiva.

</details>

<details>
<summary>Tu trabajo choca con otra tarea</summary>

Al reclamar y al entregar, el agente compara tu trabajo con las tareas activas. Si ve un posible choque, como una misma macro definida de dos formas, lo deja como aviso en la entrega y menciona al responsable. No bloquea nada: el responsable decide, casi siempre con una decisión.

</details>

<details>
<summary>Alguien cambió algo que usas</summary>

Pide «actualiza» para traer lo nuevo a tu tarea. Si el cambio está en un archivo que no es tuyo y rompe tu trabajo, el agente no lo arregla por su cuenta: escala al responsable y la tarea queda marcada como bloqueada, sin vencer, hasta que se resuelva.

</details>

<details>
<summary>Nadie revisa tu entrega</summary>

Pregúntale al agente cómo va, con `/estado`. Si pasaron 72 horas desde que entregaste, o el plazo que haya puesto el responsable, sale como atrasada. Al doble, te sugiere pedirle la revisión al suplente, que también puede aprobarla, o al dueño de la parte, si corregiste la de otra persona y solo falta su aprobación. Volver a entregar reinicia el plazo.

</details>

<details>
<summary>La versión común deja de compilar</summary>

El CI abre un aviso con los commits sospechosos, y todos lo ven en `/estado`. Quien lo rompió entrega un arreglo. Cuando vuelve a compilar, el aviso se cierra solo.

</details>

<details>
<summary>El plan ya no encaja</summary>

Con `/direccion` propones el cambio y citas la pregunta o la hipótesis afectada. El responsable decide y edita el plan. Las entregas que tocan esa parte del plan quedan marcadas para revisarlas con cuidado.

</details>

## Datos y personas

<details>
<summary>¿Dónde van los datos del proyecto?</summary>

Los datos crudos nunca entran al repositorio, sean de simulaciones, mediciones, encuestas o expedientes. Se quedan donde ya viven: tu computadora, el clúster, el servidor del hospital o un repositorio de datos. `data/README.md` dice qué son, dónde están y cómo pedir acceso.

Al repo llegan el código del análisis, los resultados agregados (tablas, figuras y métricas) y, en `provenance.yaml`, qué script produjo cada resultado y la huella SHA-256 de los datos que usó. Ningún archivo del repo puede pasar de 5 MiB; los modelos y los conjuntos grandes van a su propio repositorio, como Hugging Face, Zenodo o el de tu institución.

</details>

<details>
<summary>¿Puede el agente ver mis datos?</summary>

Usar datos reales es lo normal. Lo que cambia según qué tan sensibles son es si la IA puede verlos. Lo fija el responsable al preparar el proyecto:

- **Públicos o internos**, inéditos pero sin datos personales, que es lo más común: sí. El agente puede leerlos y analizarlos en tu computadora, con una cuenta comercial o, si el grupo lo acordó, con una de consumo sin entrenamiento.
- **Restringidos**: datos personales aunque estén seudonimizados, de salud, bajo un convenio de confidencialidad o con condiciones del comité de ética. En la v0.1 no se le dan a la IA, salvo con un contrato institucional sin retención de datos y el visto bueno del comité, y siempre fuera del repositorio. Lo habitual es que el agente ayude a escribir el código con datos de prueba de la misma forma (datos sintéticos) y que la persona lo corra sobre los datos reales, sin IA, donde estén.
- **Solo locales**, que no pueden salir de la institución: solo con modelos que corren en la propia infraestructura.

Recuerda que lo que el agente lee, incluida la salida de los comandos que corre, llega al modelo ([Dónde corre el código](como-funciona.md#dónde-corre-el-código)).

</details>

<details>
<summary>Alguien no usa IA</summary>

Puede trabajar con aucove sin ningún agente. Hace lo mismo que los demás en «Antes del primer día» (instalar aucove, crear su token y clonar el repo), salvo el agente, y escribe sus partes con el editor que prefiera, como TeXstudio o VS Code, dentro de la carpeta del proyecto. Su día se ve así:

```bash
aucove                                    # el tablero: tareas y partes
aucove claim 30                           # reclama la tarea 30 y crea su rama
# … edita sus archivos con su editor …
aucove save -m "Antecedentes clínicos" --ai-use none
aucove submit --summary "Antecedentes: criterios Sepsis-3" --note-file ../nota.json --ai-use none
```

`nota.json` es su nota de sesión, un archivo pequeño fuera de la carpeta del proyecto:

```json
{"done": "Redacté los antecedentes clínicos con los criterios Sepsis-3.", "next": "Agregar la tabla de criterios."}
```

Si le piden cambios, vuelve a la tarea con `aucove switch 30`, corrige, guarda y vuelve a entregar. Revisa y aprueba en la web de GitHub, como cualquier otra persona. Sus commits dicen «AI-Use: none»; sin esa opción quedarían como «no declarado».

</details>

<details>
<summary>Alguien deja el proyecto</summary>

Antes de quitarle el acceso, se exportan sus pruebas: su copia de los sellos, los registros de sus entregas y sus partes. Con eso puede probar después qué hizo y cuándo.

</details>

<details>
<summary>Hay una disputa de prioridad</summary>

Un árbitro comprueba, sin instalar el proyecto, que un archivo es exactamente el que se selló en una fecha: usa `aucove evidence verify` con el registro de ese día y la apertura de ese archivo. El resto del trabajo sigue oculto.

</details>

## Si algo falla

<details>
<summary><code>aucove doctor</code> dice que falta <code>owner-review.yml</code>, o nadie puede corregir la parte de otra persona</summary>

El proyecto se creó con una versión de aucove que todavía no traía ese archivo. Todo sigue funcionando como antes: cada quien cambia solo sus partes. Para que alguien más pueda corregirlas, con la aprobación de su dueño, el responsable hace esto:

1. Pasa el proyecto a la versión nueva, si no lo ha hecho. En una tarea suya, instala la versión, sube `core` y `core_pin` en `project.yaml`, corre `aucove init --regenerate` y entrega.
2. Ya integrada, corre otra vez `aucove init --regenerate` en otra tarea: ahora agrega `owner-review.yml` y `owner-review-trigger.yml`. En esa misma entrega cambia `AGENTS.md`, que le dice al agente que nunca edite otra parte: copia las secciones 3, 4 y 5 de [la versión de la plantilla](../../template/l10n/es/AGENTS.md). Hasta que lo hagas, `aucove validate` avisa que esas secciones cambiaron, sin bloquear nada.
3. Ya integrada, corre `aucove init`, para que GitHub exija la aprobación del dueño.

Son dos entregas porque a la primera la revisa todavía la versión anterior, que no conoce los archivos nuevos.

</details>

<details>
<summary><code>aucove doctor</code> dice que no hay token, o que GitHub lo rechazó</summary>

Falta el token, venció o se borró. Crea uno nuevo y guárdalo en `GH_TOKEN`, con los [pasos 5 y 6 de la configuración inicial](../../README.md#5-crea-tu-token-de-github), y vuelve a abrir la terminal y tu agente.

</details>

<details>
<summary>Tu terminal ve el token, pero tu agente no</summary>

En una terminal nueva, la comprobación del [paso 6](../../README.md#6-guarda-el-token-en-gh_token) dice «GH_TOKEN lista», pero `aucove doctor`, corrido por tu agente, dice que no hay token. La app de tu agente se abrió antes de que guardaras el token, o siguió abierta en segundo plano:

1. Cierra la app del todo: a Claude Desktop, desde su ícono en la bandeja del sistema (en macOS, Claude → Quit Claude); a VS Code, cerrando todas sus ventanas.
2. Ábrela otra vez y abre una sesión nueva en la carpeta del proyecto.
3. Pídele al agente que corra `aucove doctor`.

En macOS, Claude Desktop abierto desde el Dock no toma tus variables de `~/.zshrc`, aunque la reinicies: guarda el token en su editor de entorno local, como dice el [paso 6](../../README.md#6-guarda-el-token-en-gh_token). A VS Code, ábrelo con `code .` desde Terminal.

</details>

<details>
<summary>En Codex, aucove dice que falta tu token, pero tu terminal sí lo ve</summary>

Codex no le pasa `GH_TOKEN` a aucove si su configuración no la nombra. `aucove doctor` lo avisa en `mcp_config`. El responsable agrega `env_vars = ["GH_TOKEN"]` a `[mcp_servers.aucove]` en `.codex/config.toml`, como en [Si usas Codex](configurar-con-agente.md#si-usas-codex), y cada quien abre una sesión nueva de Codex.

</details>


<details>
<summary>El token es nuevo, pero GitHub responde que no tienes permiso</summary>

Lo más probable es que la organización todavía no lo apruebe. El responsable lo aprueba en la organización: Settings → Personal access tokens → Pending requests. Si no es eso, revisa que el token incluya el repo del proyecto. Si `aucove doctor` dice que GitHub no muestra el repo, mira también el propietario del token (Resource owner): tiene que ser la organización del proyecto. Si es tu cuenta, crea otro, porque el propietario no se puede cambiar.

</details>

<details>
<summary>aucove dice que tu cuenta de GitHub no tiene un correo verificado</summary>

Sin un correo verificado, GitHub te deja leer el repo, pero no abrir tareas ni entregas ni comentar, y a veces tampoco subir tu rama. Puede pasar aunque antes funcionara, si el correo dejó de estar verificado. Entra a [Settings → Emails](https://github.com/settings/emails), pulsa **Resend verification email** debajo de tu correo y abre el enlace que te llegue. Después repite lo que estabas haciendo: tu trabajo y tu token siguen igual.

Si al proponer una tarea aucove solo muestra `Validation Failed`, revisa también tu correo en esa página.

</details>

<details>
<summary>El agente no ve el contexto del proyecto</summary>

Corre `aucove doctor` en la terminal antes de editar: dice qué falta (la instalación, el token o los permisos) y cómo arreglarlo. Revisa también que abriste el agente dentro de la carpeta del proyecto.

</details>

<details>
<summary>aucove no está instalado o la versión no coincide</summary>

El agente se detiene y te pide instalarlo con el comando de la guía. No lo instala por su cuenta.

</details>

<details>
<summary>El agente ve otra versión de aucove que tu terminal, o no lo encuentra</summary>

En Windows, Claude Desktop es una app empaquetada: lo que se instala desde dentro de ella, por el agente o desde su panel Terminal, queda en una copia privada que solo ve esa app y que tapa a la que instalas desde PowerShell. `aucove doctor`, corrido desde PowerShell, te dice si existe y dónde está. Para quitarla:

1. Sal de Claude Desktop desde su ícono en la bandeja del sistema.
2. En una PowerShell abierta desde el menú Inicio, mira si existe; si no muestra nada, no hay copia:

   ```powershell
   Get-Item "$env:LOCALAPPDATA\Packages\Claude_*\LocalCache\Roaming\uv\tools\aucove"
   ```

3. Si existe, bórrala con `Remove-Item -Recurse -Force` seguido de la ruta que mostró el paso 2, entre comillas.
4. Abre Claude Desktop y pídele al agente que corra `aucove --version`: debe decir la misma versión que tu PowerShell.

Desde entonces, instala y actualiza aucove solo desde PowerShell.

</details>

<details>
<summary>Actualizar aucove en Windows se detiene con «Acceso denegado (os error 5)», y después aucove no arranca</summary>

La actualización corrió con la app de tu agente abierta. Su servidor de aucove mantenía en uso la copia instalada, y uv no pudo borrar su carpeta `Scripts`: la versión anterior ya se había quitado y la nueva quedó a medias. Desde entonces, `aucove --version` dice `No module named 'aucove'`. Para repararla:

1. Sal de la app de tu agente; a Claude Desktop, desde su ícono en la bandeja del sistema.
2. En una PowerShell abierta desde el menú Inicio, repite los comandos de [«4. Instala aucove»](../../README.md#4-instala-aucove), pero con `uv tool install --force --reinstall` en lugar de `uv tool install`.
3. Abre otra terminal y comprueba con `aucove --version` que diga la versión nueva.
4. Vuelve a abrir tu agente.

</details>

<details>
<summary><code>aucove status</code> muestra una tarea con <code>partes: -</code></summary>

aucove no puede leer el formulario de la tarea, casi siempre porque su texto repite un encabezado, como `### Criterio de terminado` (`### Definition of done` en un proyecto en inglés, donde se ve `parts: -`). Mientras tanto la tarea no tiene partes, y no se puede aceptar ni reclamar. Quien la propuso o el responsable la arregla en GitHub: abre el Issue, pulsa los tres puntos → **Edit**, deja un solo encabezado de cada sección, con las condiciones bajo el de terminado, y guarda. Después, `aucove status` muestra sus partes.

</details>

<details>
<summary>La entrega no compila el PDF en tu computadora porque falta Perl</summary>

En Windows con MiKTeX, `latexmk` necesita Perl, que MiKTeX no trae. Con `compile_on_submit: if_available` en `project.yaml`, la entrega se salta entonces la compilación en tu computadora (el check `local-build` queda en `skip`); si se detiene en `local-build` diciendo que MiKTeX no encuentra Perl, lo que ya hizo queda guardado y retoma desde ahí. El CI compila el PDF de todos modos. Para compilar también en tu computadora, instala [Strawberry Perl](https://strawberryperl.com/) en una terminal abierta desde el menú Inicio, con `winget install --id StrawberryPerl.StrawberryPerl -e`, y reinicia la app de tu agente, que solo ve lo que se instaló antes de abrirla. Si no quieres compilar en tu computadora, entrega desde tu terminal con `aucove submit --no-compile`.

</details>

<details>
<summary>En un repo público, los checks de las entregas no llegan, y en Actions dice «Startup failure»</summary>

Desde el 2 de diciembre de 2026, GitHub bloquea en los repos públicos el evento que usan los checks de aucove, salvo que el repo lo permita con una política. Sin ellos no se puede integrar nada. `aucove init` crea esa política: si el proyecto es anterior, el responsable actualiza aucove y vuelve a correr `aucove init`. Las entregas que ya estaban abiertas se validan con el siguiente cambio, o al cerrar y volver a abrir su PR.

</details>

<details>
<summary><code>main</code> queda en rojo porque <code>aucove/base-audit</code> termina con <code>permission</code></summary>

Después de integrar una entrega, el job `aucove/base-audit` del workflow `main-broken` dice «The audit did not finish (`permission`)», también al repetirlo. Lo demás pasa, la validación, el PDF y el sello, así que puedes seguir trabajando. Es un error de aucove en los proyectos cuyo `.github/workflows/main-broken.yml` no le da a ese job permiso para leer los checks de la entrega integrada: en el job `audit`, la línea de permisos dice

```yaml
    permissions: { contents: read, pull-requests: write, issues: write }
```

El responsable la cambia a mano, en una tarea suya, por

```yaml
    permissions: { contents: read, pull-requests: write, issues: write, checks: read, statuses: read }
```

y entrega la tarea como siempre. El agente no edita `.github/`, así que ese cambio lo haces tú. Desde la integración siguiente, la auditoría termina.

</details>

<details>
<summary><code>aucove/validate</code> falla en la entrega que sube <code>core_pin</code>, o <code>aucove/expire-claims</code> falla todos los días</summary>

En la entrega, `aucove/validate-pin` queda en verde, pero `aucove/validate` dice que no pudo evaluar `schemas`, `roles-sync` y `generated-sync` porque el reporte del job `pin` no es un sobre válido. Y el job programado `aucove/expire-claims` termina con `E_CONFIG_POLICY_UNAVAILABLE` (`origin/HEAD`, `ref_missing`). Es un error de aucove hasta la 0.1.0rc7: en GitHub Actions buscaba la rama base en una referencia que el checkout no crea.

Se arregla al pasar el proyecto a la 0.1.0rc8 o posterior. El responsable, en una tarea suya, instala la versión nueva, sube `core` y `core_pin` en `project.yaml`, corre `aucove init --regenerate` y entrega. Esa entrega ya pasa `aucove/validate`, porque el job `pin` corre con la versión nueva, y `expire-claims` vuelve a funcionar desde que se integra. No hace falta tocar los workflows.

</details>

<details>
<summary>El sellado dice que una integración quedó sin la firma del proyecto</summary>

Lo dicen el resumen del job, un aviso amarillo en Actions y el comentario de la entrega, con el motivo. El registro se selló igual, porque la fecha va primero, y la firma del índice del hito lo cubre después. Para que las siguientes se firmen:

- `no_secret`: falta el secreto `AUCOVE_EVIDENCE_KEY` en el environment `aucove-evidence`. Agrégalo con el [paso 3](firma-del-proyecto.md#3-con-el-modo-ci-guarda-la-llave-en-github).
- `key_mismatch`: la llave del secreto no es una llave vigente de `project.yaml`, por ejemplo porque la cambiaste en un lado y no en el otro. Revisa que coincidan las dos.
- `sign_failed`: el secreto no es una llave `ssh-ed25519` sin frase de paso. Vuelve a subirla sin la frase.

</details>

<details>
<summary><code>init</code> se detiene porque la llave del proyecto es un secreto del repo o de la organización</summary>

Un secreto del repo o de la organización lo puede leer un workflow de cualquier rama, así que la llave no puede estar ahí. Bórralo en GitHub (Settings → Secrets and variables → Actions), ponlo en el environment `aucove-evidence` ([paso 3](firma-del-proyecto.md#3-con-el-modo-ci-guarda-la-llave-en-github)) y vuelve a correr `aucove init`. Si la llave estuvo expuesta, cámbiala.

</details>

<details>
<summary><code>init --repo</code> dice que la carpeta o el repo no están vacíos</summary>

`init --repo` solo crea el proyecto en una carpeta vacía y para un repo de GitHub vacío, para no pisar nada. Si la carpeta tiene archivos, usa otra o vacíala; los archivos del sistema (`.DS_Store`, `Thumbs.db` y `desktop.ini`) no cuentan. Si el repo ya tiene commits, por ejemplo porque lo creaste con un README, bórralo y créalo de nuevo sin nada. Si ya tiene el proyecto, clónalo y corre `aucove init`, sin `--repo`, dentro del clon.

</details>

<details>
<summary><code>init --repo</code> dice que git no tiene tus credenciales, o GitHub rechaza el push</summary>

`init` sube el proyecto con la sesión de GitHub que git ya tiene guardada, sin pedírtela. Si el error dice `git_credentials`, git no tiene la tuya: corre una vez en tu terminal `git ls-remote https://github.com/<organización>/<repo>.git`, que abre el navegador para iniciar sesión con Git Credential Manager ([paso 3 de la configuración inicial](../../README.md#3-git-y-tu-identidad)), y repite `init`. Si GitHub rechaza el push con `permission` o con `workflow_permission`, git subió con credenciales que no pueden escribir en el repo o crear workflows. Pasa, por ejemplo, si configuraste git con `gh auth setup-git` y tienes `GH_TOKEN`: GitHub CLI le da a git ese token, que no puede crear workflows. Quita esa configuración con `git config --global --unset-all credential.https://github.com.helper`, inicia sesión con `git ls-remote` y repite `init`. En los dos casos `init` deja la carpeta vacía, así que basta con repetirlo.

</details>

<details>
<summary><code>init --repo</code> dice que git no tiene tu identidad</summary>

git necesita tu nombre y tu correo para el commit de `init`, y no los tiene para tu cuenta: quizá solo los configuraste dentro de otro repo. Configúralos con tu dirección `noreply` ([paso 3 de la configuración inicial](../../README.md#3-git-y-tu-identidad)) y repite `init`: la carpeta sigue vacía.

</details>

<details>
<summary>Perdiste la llave del proyecto, o te la robaron</summary>

Ponle fecha de fin a la llave y crea otra: [Cambiar la llave, o anular una que te robaron](firma-del-proyecto.md#cambiar-la-llave-o-anular-una-que-te-robaron). Lo firmado y sellado antes de esa fecha sigue valiendo.

</details>

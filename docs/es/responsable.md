# Responsable

[Guía de uso](README.md) › Responsable

Preparas el proyecto una vez y, cada semana, revisas lo que entregan los demás.

> [!NOTE]
> Describe la versión 0.1 completa. Con la 0.1.0rc11, lo que aquí se pide con un atajo como `/empezar` se le pide al agente con palabras, o se hace con los comandos `aucove`.

## Preparar el proyecto

Se hace una vez. Primero, como responsable, la [configuración inicial](../../README.md#configuración-inicial) del README: tu cuenta, la organización, el repo vacío, git, aucove, tus tokens y el proyecto, que creas con `aucove init --repo`. Si prefieres que tu agente te acompañe, usa [Configurar aucove con tu agente](configurar-con-agente.md). Después siguen estos cinco pasos, en orden.

> [!TIP]
> **Si trabajas solo**, en un proyecto creado con `aucove init --individual` (`mode: individual` en `project.yaml`), no hay suplente ni bypass: integras tus entregas tú mismo cuando pasan los checks, sin que nadie las apruebe, y tú aceptas tus tareas. El acuerdo de autoría puede ser una declaración breve tuya, y del paso 5 solo aplica la firma del proyecto. Lo que esta guía dice del suplente no aplica, y `aucove doctor` tampoco lo pide.

### 1. El acuerdo de autoría

Es un documento común y corriente, un PDF o un Word, que el grupo redacta y firma antes de empezar. No es un archivo de aucove ni vive en el repositorio, porque lleva firmas y datos personales: se guarda donde el grupo guarda sus documentos, por ejemplo la carpeta compartida de la institución. Fija:

- el orden y los criterios de autoría del artículo, con los roles de cada quien;
- cuándo y cómo se publica, y qué se revisa antes (la lista de apertura);
- quién guarda las pruebas y quién lo suple;
- el derecho de cada persona a llevarse sus pruebas si se va;
- dónde y por cuánto tiempo se guarda el paquete de pruebas.

La versión 0.1.0 trae un modelo de acuerdo en español y en inglés. Mientras tanto, el grupo lo redacta con esos puntos; tu agente puede ayudarte con un borrador, que no va al repo.

Al repo solo llega su **huella**: 64 caracteres que identifican el archivo firmado sin revelar su contenido. Calcúlala en tu terminal:

```powershell
Get-FileHash .\acuerdo-firmado.pdf -Algorithm SHA256
```

```bash
shasum -a 256 acuerdo-firmado.pdf
```

La fecha y la huella van en el renglón que trae `memory/constitution.md` en «Integridad y ética». No tienes que editarlo tú: en la entrevista del paso 3 el agente te pide las dos y llena el renglón. El primer sello del proyecto cubre ese archivo, así que queda una fecha verificable de que el acuerdo existía, sin publicarlo. Si alguien duda después, basta con calcular la huella del PDF y compararla.

### 2. Lo que hace `aucove init --repo`

`init` se corre una sola vez, en el [paso 7 de la configuración inicial](../../README.md#7-el-proyecto-en-tu-computadora), dentro de una carpeta vacía que será la del proyecto. Se corre en una terminal normal (PowerShell en Windows, Terminal en macOS) o en el panel Terminal de Claude Desktop, y no a través de tu agente, a propósito: te pide escribir confirmaciones y pegar el token de administración, y nada de eso debe pasar por la IA.

`init` arma en la carpeta la plantilla de la versión instalada con tus respuestas y, cuando confirmas, crea el repositorio de git y lo sube al repo vacío en un solo commit. Para subirlo, git usa tu sesión de GitHub, la que guarda Git Credential Manager: incluye el permiso para crear los workflows del proyecto, y por eso la configuración inicial te pide iniciar sesión con `git ls-remote` antes de `init`. No uses `gh auth setup-git` para esto: con `GH_TOKEN` definido, git usaría ese token, que no puede crear workflows. Antes, `aucove init --repo labfe/ising-diluido --dry-run` lo comprueba todo sin escribir nada.

Opciones: `--language es` para no contestar el idioma, `--format none` sin LaTeX, `--disclosure open` para un proyecto abierto desde el inicio e `--individual` para un proyecto de una sola persona.

Así se ve (ejemplo abreviado; lo que escribes va después de cada pregunta):

```text
PS C:\Users\laura\investigacion\ising-diluido> aucove init --repo labfe/ising-diluido
Idioma del proyecto / Project language (es/en): es
Titular del copyright (persona, grupo o institución) [Los autores de ising-diluido]: Laboratorio de Física Estadística
Licencia de texto (manuscrito, plan.md, memoria y lo demás) [LicenseRef-AllRightsReserved]. Opciones: …: (Intro)
Licencia de código [MIT]. Opciones: …: (Intro)
Licencia de datos [LicenseRef-AllRightsReserved]. Opciones: …: (Intro)
init configurará labfe/ising-diluido (perfil enforced):
- Carpeta: C:\Users\laura\investigacion\ising-diluido está vacía; init crea ahí el proyecto y su repositorio de git, con la rama `main` y `origin` en https://github.com/labfe/ising-diluido.git.
- Proyecto: idioma es, formato latex, apertura milestones, modo group.
- roles.yaml: quedas (lmendez) como responsable, única persona y dueño de todas las partes; agrega a tu equipo después.
- Licencias: texto LicenseRef-AllRightsReserved, código MIT y datos LicenseRef-AllRightsReserved; titular: Laboratorio de Física Estadística. …
- Archivos: 70 nuevos, 0 cambiados y 0 borrados; se suben a `main` en un commit.
- GitHub: ajustes del repositorio (solo squash, con el título y el cuerpo del PR), Actions, colaboradores y etiquetas.
- Protecciones: los rulesets de la base, de las ramas de tarea y de los workflows, y su verificación.
- Tarea de preparación: crea y acepta «Preparar el proyecto», tuya y con todas las partes, para completar con el agente el plan, las personas y las partes.
Después te pediré un token de administración de GitHub de vida corta; no se muestra ni se guarda.
Para confirmar, escribe exactamente «init labfe/ising-diluido» y pulsa Intro: init labfe/ising-diluido
No hay suplente en roles.yaml: tus PR no tienen quién los apruebe. Si confirmas, quedarás (lmendez) como actor de bypass …
Para confirmar, escribe exactamente «bypass lmendez» y pulsa Intro: bypass lmendez
Token de administración de GitHub (permisos Administration de lectura y escritura, y Secrets y Environments de lectura; no se muestra ni se guarda): (pegas el token; no se ve)
init en labfe/ising-diluido (perfil enforced):
Archivos: 70 nuevos (la lista completa sale con `--json`).
Etiquetas creadas o actualizadas: task, direction, state:proposed, …
En GitHub:
  Ajustes del repositorio: aplicado
  Ruleset `aucove-base`: aplicado
  …
Los archivos se subieron a la rama base.
Pendiente:
  - Prepara el proyecto en la tarea #1, «Preparar el proyecto»: abre tu agente en la carpeta del proyecto y pídele que te guíe para completar el plan, las personas y las partes.
Antes de trabajar: cada persona activa el correo noreply de GitHub y firma el acuerdo de autoría y de apertura.
```

Qué dejó: la carpeta del proyecto, con su repositorio de git conectado al de GitHub, como si lo hubieras clonado; GitHub configurado (protecciones, etiquetas, cuánto tiempo se guardan las pruebas y el environment `aucove-evidence` para la firma del proyecto); los archivos del proyecto en un commit, y tu tarea de preparación, la #1, ya aceptada. Ahora borra el token de administración en GitHub.

Si `init` falla antes de subir el commit, deja la carpeta vacía otra vez: corrige lo que dice el error y repítelo. Si falla después, por ejemplo al aplicar las protecciones, repite el mismo comando en la misma carpeta y retoma donde quedó. [Si algo falla](cuando-pasa.md#si-algo-falla) explica los errores más comunes.

Con la 0.1.0 también podrás crear el repo desde la plantilla publicada (`aucove/aucove-template`, «Use this template»), clonarlo y correr `aucove init`, sin `--repo`, dentro del clon.

### 3. Abre tu agente y prepara el proyecto

En la misma carpeta, abre tu agente. No hay que copiar ni instalar nada más: la carpeta que dejó `init` ya trae lo que conecta al agente con aucove (`AGENTS.md`, `CLAUDE.md` y `.mcp.json`), y aucove ya está instalado en tu computadora. Con Codex, agrega antes su archivo de configuración, como dice [Si usas Codex](configurar-con-agente.md#si-usas-codex). Si ya tenías el agente abierto en esa carpeta, abre otra sesión en ella: las herramientas del proyecto y tu token se leen al empezar cada sesión. Solo hace falta reiniciar la app si creaste o cambiaste `GH_TOKEN` después de abrirla.

```bash
claude
```

Al arrancar, el agente recibe el aviso «Preparación pendiente» y te ofrece preparar el proyecto. Con la 0.1.0 escribes `/empezar`. Con la 0.1.0rc11 todavía no hay atajos: escríbele «Comprueba con aucove doctor que todo esté listo. Si lo está, prepara conmigo el proyecto en la tarea 1, con una pregunta a la vez». Tú no editas ningún archivo: contestas, y el agente los escribe y te muestra los cambios antes de guardarlos. Te entrevista en lenguaje normal sobre el tema y las preguntas del proyecto, las personas y quién lleva cada parte, la cuenta de IA de cada quien y si entrena con sus datos, si los datos tienen información de personas, el acuerdo de autoría y el estilo de escritura:

> **Laura:** `/empezar`
>
> **Agente:** El proyecto está recién iniciado: el plan es el de la plantilla y solo estás tú. Reclamo tu tarea de preparación, la #1, y te hago unas preguntas. ¿De qué trata el proyecto y qué pregunta quieren responder?
>
> **Laura:** Simulaciones Monte Carlo del Ising 2D con dilución. Queremos saber si los exponentes siguen la universalidad fuerte o la débil.
>
> **Agente:** ¿Quiénes participan, y con qué cuenta de GitHub?
>
> **Laura:** Diego Ramírez, dramirez. Es mi suplente.
>
> **Agente:** ¿Cómo se reparten el artículo?
>
> **Laura:** Yo, la introducción, el modelo y las conclusiones. Diego, los métodos y los resultados.
>
> **Agente:** ¿Qué cuenta de IA usa cada uno?
>
> **Laura:** Los dos tenemos Claude Pro.
>
> **Agente:** Pro es un plan de consumo. En un repo privado, aucove pide por defecto cuentas con términos comerciales, como Claude Team, en las que el proveedor no entrena modelos con sus conversaciones. Pueden pasar a Team, o desactivar el entrenamiento en las dos cuentas y registrar la excepción. ¿Qué prefieren?
>
> **Laura:** Desactivamos el entrenamiento.
>
> **Agente:** Anoto que los dos usan Pro sin entrenamiento y registro la decisión. ¿Los datos incluyen información de personas?
>
> **Laura:** No. Son simulaciones que viven en el clúster del instituto.
>
> **Agente:** Entonces los datos crudos se quedan en el clúster, y en `data/README.md` anoto dónde están y a quién pedir acceso. ¿Tienes la fecha y la huella del acuerdo de autoría?
>
> **Laura:** Lo firmamos el 2 de noviembre. La huella es 3be1f0…
>
> *Siguen con el estilo de escritura. Al final, el agente escribe los archivos y los revisa.*
>
> **Agente:** Escribí `plan.md`, `roles.yaml`, la constitución y `data/README.md`; regeneré los archivos que salen de `roles.yaml` y la validación pasa. ¿Entrego la tarea 1?

Laura no tuvo que conocer claves como `account_type` o `data_policy`: el agente tradujo sus respuestas. La entrega es un PR con el mismo título que la tarea, en la pestaña **Pull requests**: la tarea es el Issue #1 y su PR lleva otro número, por ejemplo el #2, porque en GitHub los Issues y los PR comparten la numeración. Laura revisa ahí los cambios y los integra con «Squash and merge», y GitHub cierra la tarea por su cuenta. Mientras no haya suplente, GitHub la deja integrar su propia entrega por el bypass que confirmó en `init`; en un proyecto individual no hay bypass: basta con que pasen los checks. Con la tarea 1 integrada, sigue el paso 4.

### 4. Las primeras tareas

> **Laura:** Propón las primeras tareas a partir del plan.
>
> **Agente:** Propongo tres: «Método: Wolff y promedios de desorden» (parte methods, de Diego; METH-1), «Resultados: cruces del cumulante de Binder» (results, de Diego; RQ-1) e «Introducción y modelo» (introduction y model, tuyas). ¿Las creo?
>
> **Laura:** Sí.
>
> *El agente pide permiso para cada una y abre en GitHub las tareas #2, #3 y #4.*
>
> **Agente:** Quedaron propuestas. Para que se puedan reclamar, acéptalas tú: es una decisión que el agente no puede tomar.

Para aceptar una tarea en GitHub:

1. Abre el repo y entra a la pestaña **Issues**.
2. Abre la tarea, por ejemplo la #2.
3. A la derecha, en **Labels**, pulsa el engranaje y desmarca `state:proposed`. La tarea queda abierta para que su dueño la reclame.

O en tu terminal, con una confirmación escrita:

```text
PS C:\Users\laura\investigacion\ising-diluido> aucove task accept 2
Vas a aceptar la tarea #2 «Método: Wolff y promedios de desorden»: se quitará la etiqueta `state:proposed` y quedará abierta para reclamarla.
Para confirmar, escribe exactamente «accept 2» y pulsa Intro: accept 2
```

Para aceptar varias de una vez, en la lista de la pestaña **Issues** marca la casilla de cada tarea, abre el menú de etiquetas que aparece arriba de la lista y desmarca `state:proposed`.

Ya aceptada, cada tarea la reclama su dueño. Las tuyas se las pides a tu agente, «empecemos con la tarea 2» (con la 0.1.0, `/empezar 2`), o en tu terminal, `aucove claim 2`. Desde ahí trabajas como en la [guía del investigador](investigador.md#un-día-de-trabajo-en-física).

### 5. Avisa a tu equipo

Comprueba que cada persona aceptó la invitación a la organización y pásale la [configuración inicial](../../README.md#configuración-inicial), sus pasos como investigador, o [Configurar aucove con tu agente](configurar-con-agente.md), si prefiere hacerla con su agente: tu agente puede redactar el mensaje. Aprueba sus tokens cuando aparezcan en la organización: **Settings** → **Personal access tokens** → **Pending requests**. Si alguien trabajará desde el navegador, instala la app de Claude para GitHub en el repo.

Cuando termines, prepara la [firma del proyecto](firma-del-proyecto.md), que toma unos 15 minutos: con ella, quien revise el trabajo desde afuera comprueba que cada registro lo emitió tu proyecto, y no solo cuándo existía.

## Cada semana

- **Revisar entregas.** En tu agente, `/pendientes` te resume cada entrega: qué cambió, la nota de sesión, los checks y los avisos de choque. Luego, en GitHub, abre la entrega en Pull requests, mira la pestaña «Files changed» y el enlace al PDF que dejó el CI, pulsa «Review changes» → «Approve» y, por último, «Squash and merge». No cambies el mensaje que propone GitHub: dice de qué tarea es, si se usó IA y quién firma. Solo si al final trae una línea `Co-authored-by` de alguien que no hizo nada del cambio, bórrala. Si algo no está bien, elige «Request changes» con un comentario y la persona corrige en la misma entrega. El plazo es de 72 horas desde la entrega. Si se pasa, el tablero y `/estado` la marcan como atrasada y, al doble, `/estado` sugiere pedírsela al suplente. Se cambia en `project.yaml`, en `review.sla_hours`.
- **Nadie aprueba lo suyo.** Tus entregas las aprueba el suplente.
- **Correcciones entre partes.** Cualquiera puede corregir la parte de otra persona, también tú. Esa tarea no hay que aceptarla antes, y la entrega necesita dos aprobaciones: la del dueño de la parte y la tuya o la del suplente ([cómo se ve](cuando-pasa.md#con-otras-personas)).
- **Aceptar tareas.** Cualquiera puede proponer tareas. Tú o el suplente las aceptan como en el paso 4.
- **Decisiones y rumbo.** `/decision` registra una decisión del grupo; una decisión no se borra, se reemplaza con otra. `/direccion` propone un cambio en el plan; si lo aceptas, editas `plan.md` en una tarea tuya.
- **Si el proyecto usa LaTeX.** Alguien cuida que el artículo se lea como un solo texto: el editor, que eres tú salvo que el grupo nombre a otra persona. Su aprobación hace falta en las entregas que tocan LaTeX, y `/editar-articulo` le ayuda a encontrar repeticiones, huecos y notación inconsistente.

## El tablero del proyecto

Hay dos formas de ver cómo va el proyecto. En una terminal, dentro de la carpeta del proyecto, escribe `aucove` solo, sin nada más: imprime un tablero en texto. No se escribe en el chat del agente; en Claude Code puedes correrlo desde el chat como `! aucove`.

```text
PS C:\Users\laura\investigacion\ising-diluido> aucove
aucove 0.1.0

Proyecto: Exponentes criticos del Ising diluido
Identidad: @lmendez (lead)

Tareas abiertas (1):
  #9 [abierta] Algoritmo de Wolff (partes: methods)
Quien trabaja en que (2; * = tuyas):
  #8 [en revision] @dramirez: Metodos en el Ising diluido (partes: methods)
 *#3 [reclamada] @lmendez: Introduccion y modelo (partes: introduction, model)
Partes y duenos:
  introduction (Introduccion): @lmendez
  model (Modelo): @lmendez
  methods (Metodos): @dramirez
  results (Resultados): @dramirez
  conclusions (Conclusiones): @lmendez
Sellos de tus entregas en `.aucove/evidence/` (1):
  submission-4f2a9c1…-a1

Siguiente paso: abre tu agente en esta carpeta y usa el skill `empezar`, o reclama una tarea con `aucove claim <n>`.
```

En el chat del agente, escribe `/estado` o pregúntale con palabras. Lee los mismos datos y te contesta con un resumen:

> **Laura:** ¿Cómo va el proyecto?
>
> **Agente:** Hay una tarea abierta, la 9, y dos en curso: Diego entregó la 8 y espera tu revisión, y tú tienes reclamada la 3. No hay avisos de choque y la versión común compila. ¿Preparo la revisión de la 8?

## Lo que solo decide una persona

Configurar el repo con `init`, aceptar o cancelar tareas, aprobar, pedir cambios e integrar. El agente puede dejarlo todo listo, pero la decisión es tuya o del suplente.

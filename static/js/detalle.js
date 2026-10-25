
/* =========================================================
   COLTIG — Detalle del servicio
   Archivo: static/js/detalle.js
   ========================================================= */

document.addEventListener("DOMContentLoaded", () => {
    "use strict";

    const detalle = document.getElementById("detalle-servicio");

    if (!detalle) return;

    inicializarMenuPerfil();
    inicializarNavegacion();
    inicializarFases(detalle);
    inicializarFormulario();
    inicializarHistorial(detalle);
});


/* =========================================================
   MENÚ DE PERFIL
   ========================================================= */

function inicializarMenuPerfil() {
    const boton = document.getElementById("profile-button");
    const menu = document.getElementById("profile-dropdown");
    const contenedor = document.querySelector(".profile-menu-container");

    if (!boton || !menu || !contenedor) return;

    function cerrarMenu() {
        menu.hidden = true;
        boton.setAttribute("aria-expanded", "false");
    }

    boton.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();

        menu.hidden = !menu.hidden;
        boton.setAttribute("aria-expanded", String(!menu.hidden));
    });

    menu.addEventListener("click", (event) => {
        event.stopPropagation();
    });

    document.addEventListener("click", (event) => {
        if (!contenedor.contains(event.target)) {
            cerrarMenu();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            cerrarMenu();
        }
    });

    cerrarMenu();
}


/* =========================================================
   NAVEGACIÓN DE MÓDULOS
   ========================================================= */

function inicializarNavegacion() {
    document.querySelectorAll("[data-placeholder]").forEach((enlace) => {
        enlace.addEventListener("click", (event) => {
            event.preventDefault();

            mostrarMensaje(
                `${enlace.dataset.placeholder}: módulo pendiente de implementación.`
            );
        });
    });
}


/* =========================================================
   CICLO DE VIDA Y BLOQUEO DE EDICIÓN
   ========================================================= */

function inicializarFases(detalle) {
    const botones = [
        ...detalle.querySelectorAll(".fase-item[data-phase]")
    ];

    const paneles = [
        ...detalle.querySelectorAll("[data-phase-panel]")
    ];

    const fases = [
        {
            codigo: "VIABILIDAD",
            nombre: "Viabilidad",
            descripcion: "Consulta y actualiza los datos de viabilidad."
        },
        {
            codigo: "CONSTRUCCION",
            nombre: "Construcción",
            descripcion: "Consulta la información de construcción e instalación."
        },
        {
            codigo: "EQUIPOS",
            nombre: "Equipos",
            descripcion: "Consulta la información de los equipos del circuito."
        },
        {
            codigo: "MIGRACION",
            nombre: "Migración",
            descripcion: "Consulta la información registrada de migración."
        },
        {
            codigo: "ENTREGA",
            nombre: "Entrega",
            descripcion: "Consulta las pruebas y los registros de entrega."
        }
    ];

    const faseGuardada = (
        detalle.dataset.faseActual || "VIABILIDAD"
    ).trim().toUpperCase();

    let indiceRegistrado = fases.findIndex(
        (fase) => fase.codigo === faseGuardada
    );

    if (faseGuardada === "FINALIZADO") {
        indiceRegistrado = fases.length - 1;
    }

    if (indiceRegistrado < 0) {
        indiceRegistrado = 0;
    }

    const tipoUsuario = (
        detalle.dataset.tipoUsuario || ""
    ).trim().toUpperCase();

    const esCliente = tipoUsuario === "CLIENTE";

    const formulario = document.getElementById(
        "form-detalle-servicio"
    );

    const botonGuardar = document.getElementById(
        "btn-guardar-detalle"
    );

    const botonSiguienteFase = document.getElementById(
        "btn-siguiente-fase"
    );

    const botonAbrirActualizacion = document.getElementById(
        "abrir-formulario-actualizacion"
    );

    const contenedorActualizacion = document.getElementById(
        "contenedor-formulario-actualizacion"
    );

    const titulo = document.getElementById("fase-titulo");
    const descripcion = document.getElementById("fase-descripcion");
    const etiqueta = document.getElementById("fase-etiqueta");
    const estado = document.getElementById("fase-estado");
    const contador = document.getElementById("contador-fase");
    const textoFaseActual = document.getElementById(
        "texto-fase-actual"
    );

    let indiceSeleccionado = indiceRegistrado;


    /* -----------------------------------------------------
       APLICAR PERMISOS SEGÚN LA FASE SELECCIONADA
       ----------------------------------------------------- */

    function aplicarPermisosDeEdicion(fase) {
        const esFaseActual = fase.codigo === faseGuardada;
        const esViabilidad = fase.codigo === "VIABILIDAD";

        // Por ahora, solo Viabilidad tiene formulario editable.
        const puedeEditarFase =
            !esCliente &&
            esFaseActual &&
            esViabilidad;

        paneles.forEach((panel) => {
            if (panel.dataset.phasePanel !== fase.codigo) {
                return;
            }

            panel.querySelectorAll(
                "input, select, textarea"
            ).forEach((campo) => {
                if (
                    campo.name === "csrfmiddlewaretoken" ||
                    campo.name === "accion"
                ) {
                    return;
                }

                // El circuito no se puede modificar.
                if (campo.name === "circuito") {
                    campo.readOnly = true;
                    return;
                }

                campo.disabled = !puedeEditarFase;
            });

            panel.querySelectorAll(
                "button[data-action], button[type='submit']"
            ).forEach((boton) => {
                boton.disabled = !puedeEditarFase;
            });
        });

        // Botón Guardar.
        if (botonGuardar) {
            botonGuardar.hidden = !puedeEditarFase;
            botonGuardar.disabled = !puedeEditarFase;
        }

        // Botón Siguiente fase.
        if (botonSiguienteFase) {
            const puedeAvanzar =
                !esCliente &&
                esFaseActual &&
                esViabilidad;

            botonSiguienteFase.hidden = !puedeAvanzar;
            botonSiguienteFase.disabled = !puedeAvanzar;
        }

        // Agregar actualización solo mientras Viabilidad esté activa.
        if (botonAbrirActualizacion) {
            botonAbrirActualizacion.hidden = !puedeEditarFase;
            botonAbrirActualizacion.disabled = !puedeEditarFase;
        }

        // Cerrar el formulario de actualización cuando no se puede editar.
        if (contenedorActualizacion && !puedeEditarFase) {
            contenedorActualizacion.hidden = true;
        }

        // Mostrar aviso de solo lectura, si existe en el HTML.
        paneles.forEach((panel) => {
            if (panel.dataset.phasePanel !== fase.codigo) {
                return;
            }

            const mensaje = panel.querySelector(
                "[data-phase-readonly-message]"
            );

            if (mensaje) {
                mensaje.hidden = puedeEditarFase;

                if (esCliente) {
                    mensaje.textContent =
                        "Tu perfil tiene permisos de consulta.";
                } else if (esFaseActual) {
                    mensaje.textContent =
                        "Esta fase está disponible para consulta; su formulario de edición aún no está implementado.";
                } else {
                    mensaje.textContent =
                        "Esta fase ya fue cerrada y está disponible únicamente para consulta.";
                }
            }
        });
    }


    /* -----------------------------------------------------
       MOSTRAR UNA FASE
       ----------------------------------------------------- */

    function mostrarFase(indice) {
        const fase = fases[indice];

        if (!fase) return;

        // Bloquear fases futuras.
        if (indice > indiceRegistrado) {
            mostrarMensaje(
                "Esta fase todavía no está habilitada para el circuito."
            );
            return;
        }

        const panelDisponible = paneles.some(
            (panel) => panel.dataset.phasePanel === fase.codigo
        );

        if (!panelDisponible) {
            mostrarMensaje(
                "Esta fase no está disponible en la vista actual."
            );
            return;
        }

        indiceSeleccionado = indice;

        // Mostrar únicamente el panel elegido.
        paneles.forEach((panel) => {
            const activo =
                panel.dataset.phasePanel === fase.codigo;

            panel.hidden = !activo;
            panel.classList.toggle("active", activo);
        });

        // Actualizar botones del ciclo de vida.
        botones.forEach((boton) => {
            const indiceBoton = fases.findIndex(
                (elemento) =>
                    elemento.codigo === boton.dataset.phase
            );

            const activo =
                boton.dataset.phase === fase.codigo;

            const bloqueado =
                indiceBoton > indiceRegistrado;

            boton.classList.toggle("active", activo);

            boton.classList.toggle(
                "completed",
                indiceBoton >= 0 &&
                indiceBoton < indiceRegistrado
            );

            boton.disabled = bloqueado;

            if (activo) {
                boton.setAttribute("aria-current", "step");
            } else {
                boton.removeAttribute("aria-current");
            }
        });

        if (titulo) {
            titulo.textContent = fase.nombre;
        }

        if (descripcion) {
            descripcion.textContent = fase.descripcion;
        }

        if (etiqueta) {
            etiqueta.textContent =
                `FASE ${indice + 1} DE ${fases.length}`;
        }

        if (contador) {
            contador.textContent =
                `Fase ${indice + 1} de ${fases.length}`;
        }

        if (estado) {
            estado.textContent =
                indice === indiceRegistrado
                    ? "Fase registrada"
                    : "Consulta de fase anterior";
        }

        if (textoFaseActual) {
            textoFaseActual.textContent =
                `Consulta: ${fase.nombre}`;
        }

        aplicarPermisosDeEdicion(fase);
        actualizarBotonesNavegacion();
    }


    /* -----------------------------------------------------
       BOTONES ANTERIOR Y SIGUIENTE
       ----------------------------------------------------- */

    function actualizarBotonesNavegacion() {
        const anterior = document.getElementById(
            "btn-fase-anterior"
        );

        const siguiente = document.getElementById(
            "btn-fase-siguiente"
        );

        if (anterior) {
            anterior.disabled = indiceSeleccionado <= 0;
        }

        if (siguiente) {
            siguiente.disabled =
                indiceSeleccionado >= indiceRegistrado ||
                indiceSeleccionado >= fases.length - 1;
        }
    }

    botones.forEach((boton) => {
        boton.addEventListener("click", () => {
            const indice = fases.findIndex(
                (fase) => fase.codigo === boton.dataset.phase
            );

            if (indice >= 0) {
                mostrarFase(indice);
            }
        });
    });

    document.getElementById(
        "btn-fase-anterior"
    )?.addEventListener("click", () => {
        mostrarFase(indiceSeleccionado - 1);
    });

    document.getElementById(
        "btn-fase-siguiente"
    )?.addEventListener("click", () => {
        if (indiceSeleccionado < indiceRegistrado) {
            mostrarFase(indiceSeleccionado + 1);
        } else {
            mostrarMensaje(
                "Guarda y completa la fase actual para solicitar el avance."
            );
        }
    });


    /* -----------------------------------------------------
       PROTEGER EL ENVÍO DEL FORMULARIO
       ----------------------------------------------------- */

    formulario?.addEventListener("submit", (event) => {
        const faseSeleccionada = fases[indiceSeleccionado];

        const puedeGuardar =
            !esCliente &&
            faseSeleccionada?.codigo === "VIABILIDAD" &&
            faseGuardada === "VIABILIDAD";

        if (!puedeGuardar) {
            event.preventDefault();

            mostrarMensaje(
                "Esta fase está bloqueada para edición."
            );
        }
    }, true);

    // Abrir inicialmente la fase registrada en Django.
    mostrarFase(indiceRegistrado);
}


/* =========================================================
   FORMULARIO PRINCIPAL
   ========================================================= */

function inicializarFormulario() {
    const formulario = document.getElementById(
        "form-detalle-servicio"
    );

    const campoAccion = document.getElementById(
        "accion-formulario"
    );

    const botonGuardar = document.getElementById(
        "btn-guardar-detalle"
    );

    const botonSiguiente = document.getElementById(
        "btn-siguiente-fase"
    );

    if (!formulario || !campoAccion) return;

    botonGuardar?.addEventListener("click", () => {
        campoAccion.value = "guardar";
    });

    botonSiguiente?.addEventListener("click", () => {
        campoAccion.value = "siguiente";
    });

    formulario.addEventListener("submit", (event) => {
        if (!formulario.reportValidity()) {
            event.preventDefault();
            return;
        }

        if (
            !["guardar", "siguiente"].includes(campoAccion.value)
        ) {
            campoAccion.value = "guardar";
        }
    });
}


/* =========================================================
   HISTORIAL DE VIABILIDAD
   ========================================================= */

function inicializarHistorial(detalle) {
    const botonAbrir = document.getElementById(
        "abrir-formulario-actualizacion"
    );

    const botonRecargar = document.getElementById(
        "recargar-historial"
    );

    const contenedorFormulario = document.getElementById(
        "contenedor-formulario-actualizacion"
    );

    const formulario = document.getElementById(
        "form-actualizacion-viabilidad"
    );

    const botonCancelar = document.getElementById(
        "cancelar-actualizacion"
    );

    const botonGuardar = document.getElementById(
        "guardar-actualizacion"
    );

    const estado = document.getElementById("estado-historial");
    const lista = document.getElementById("lista-historial");
    const mensaje = document.getElementById("mensaje-actualizacion");

    const urlHistorial = detalle.dataset.historialViabilidadUrl;
    const urlGuardar = detalle.dataset.guardarActualizacionUrl;

    if (!estado || !lista || !urlHistorial) return;

    const faseActual = (
        detalle.dataset.faseActual || "VIABILIDAD"
    ).trim().toUpperCase();

    const tipoUsuario = (
        detalle.dataset.tipoUsuario || ""
    ).trim().toUpperCase();

    const puedeAgregarActualizaciones =
        faseActual === "VIABILIDAD" &&
        tipoUsuario !== "CLIENTE";

    if (botonAbrir) {
        botonAbrir.hidden = !puedeAgregarActualizaciones;
        botonAbrir.disabled = !puedeAgregarActualizaciones;
    }

    botonAbrir?.addEventListener("click", () => {
        if (!puedeAgregarActualizaciones || !contenedorFormulario) {
            return;
        }

        contenedorFormulario.hidden = false;

        if (mensaje) {
            mensaje.textContent = "";
        }

        formulario?.querySelector(
            '[name="tipo_actualizacion"]'
        )?.focus();
    });

    botonCancelar?.addEventListener("click", () => {
        formulario?.reset();

        if (contenedorFormulario) {
            contenedorFormulario.hidden = true;
        }

        if (mensaje) {
            mensaje.textContent = "";
        }
    });


    /* -----------------------------------------------------
       CONSULTAR HISTORIAL
       ----------------------------------------------------- */

    async function cargarHistorial() {
        estado.hidden = false;
        estado.textContent = "Cargando historial…";
        lista.replaceChildren();

        try {
            const respuesta = await fetch(urlHistorial, {
                method: "GET",
                headers: {
                    "Accept": "application/json",
                    "X-Requested-With": "XMLHttpRequest"
                },
                credentials: "same-origin"
            });

            const datos = await respuesta.json();

            if (!respuesta.ok || datos.ok === false) {
                throw new Error(
                    datos.error ||
                    "No se pudo consultar el historial."
                );
            }

            const actualizaciones = datos.actualizaciones;

            if (!Array.isArray(actualizaciones)) {
                throw new Error(
                    "El servidor devolvió un formato de historial no válido."
                );
            }

            if (actualizaciones.length === 0) {
                estado.textContent =
                    "Todavía no hay actualizaciones registradas.";
                return;
            }

            estado.hidden = true;

            actualizaciones.forEach((item) => {
                const tarjeta = document.createElement("article");
                tarjeta.className = "historial-item";

                const titulo = document.createElement("h4");
                titulo.textContent =
                    item.tipo || "Actualización de viabilidad";

                tarjeta.appendChild(titulo);

                const meta = document.createElement("div");
                meta.className = "historial-meta";

                let fecha = item.fecha_hora || "";

                if (fecha) {
                    const fechaLocal = new Date(fecha);

                    if (!Number.isNaN(fechaLocal.getTime())) {
                        fecha = fechaLocal.toLocaleString("es-CO");
                    }
                }

                meta.textContent = [
                    fecha,
                    item.usuario || "",
                    item.estado || ""
                ].filter(Boolean).join(" · ");

                tarjeta.appendChild(meta);

                const campos = [
                    ["Descripción", item.descripcion],
                    ["Próxima acción", item.proxima_accion],
                    ["Responsable", item.responsable],
                    ["Visibilidad", item.visibilidad]
                ];

                campos.forEach(([nombre, valor]) => {
                    if (!valor) return;

                    const parrafo = document.createElement("p");
                    const etiqueta = document.createElement("strong");

                    etiqueta.textContent = `${nombre}: `;

                    parrafo.append(
                        etiqueta,
                        document.createTextNode(String(valor))
                    );

                    tarjeta.appendChild(parrafo);
                });

                lista.appendChild(tarjeta);
            });
        } catch (error) {
            console.error(
                "Error al cargar el historial:",
                error
            );

            estado.hidden = false;
            estado.textContent =
                error.message ||
                "No se pudo cargar el historial.";
        }
    }

    botonRecargar?.addEventListener("click", cargarHistorial);


    /* -----------------------------------------------------
       GUARDAR ACTUALIZACIÓN
       ----------------------------------------------------- */

    formulario?.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (!puedeAgregarActualizaciones) {
            if (mensaje) {
                mensaje.textContent =
                    "Viabilidad está cerrada o tu perfil es de consulta.";
            }
            return;
        }

        if (!urlGuardar) {
            if (mensaje) {
                mensaje.textContent =
                    "No está configurada la URL para guardar actualizaciones.";
            }
            return;
        }

        if (!formulario.reportValidity()) return;

        const csrf = formulario.querySelector(
            '[name="csrfmiddlewaretoken"]'
        )?.value;

        if (!csrf) {
            if (mensaje) {
                mensaje.textContent =
                    "No se encontró el token de seguridad de Django.";
            }
            return;
        }

        const datosFormulario = new FormData(formulario);

        const datos = {
            tipo_actualizacion:
                datosFormulario.get("tipo_actualizacion"),

            estado_actividad:
                datosFormulario.get("estado_actividad"),

            descripcion: (
                datosFormulario.get("descripcion") || ""
            ).trim(),

            proxima_accion: (
                datosFormulario.get("proxima_accion") || ""
            ).trim(),

            responsable_accion: (
                datosFormulario.get("responsable_accion") || ""
            ).trim(),

            visibilidad:
                datosFormulario.get("visibilidad")
        };

        if (botonGuardar) {
            botonGuardar.disabled = true;
        }

        if (mensaje) {
            mensaje.textContent = "Guardando actualización…";
        }

        try {
            const respuesta = await fetch(urlGuardar, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "X-CSRFToken": csrf,
                    "X-Requested-With": "XMLHttpRequest"
                },
                credentials: "same-origin",
                body: JSON.stringify(datos)
            });

            const resultado = await respuesta.json();

            if (!respuesta.ok || resultado.ok !== true) {
                throw new Error(
                    resultado.error ||
                    resultado.mensaje ||
                    "No se pudo guardar la actualización."
                );
            }

            formulario.reset();

            if (contenedorFormulario) {
                contenedorFormulario.hidden = true;
            }

            if (mensaje) {
                mensaje.textContent = "";
            }

            mostrarMensaje(
                resultado.mensaje ||
                "Actualización guardada correctamente."
            );

            await cargarHistorial();
        } catch (error) {
            console.error(
                "Error al guardar la actualización:",
                error
            );

            if (mensaje) {
                mensaje.textContent =
                    error.message ||
                    "No se pudo guardar la actualización.";
            }
        } finally {
            if (botonGuardar) {
                botonGuardar.disabled = false;
            }
        }
    });

    cargarHistorial();

    detalle.querySelectorAll(
        '[data-phase="VIABILIDAD"]'
    ).forEach((boton) => {
        boton.addEventListener("click", cargarHistorial);
    });
}


/* =========================================================
   MENSAJES TEMPORALES
   ========================================================= */

function mostrarMensaje(mensaje) {
    const toast = document.getElementById("toast");

    if (!toast) {
        console.info(mensaje);
        return;
    }

    toast.textContent = mensaje;
    toast.classList.add("visible");

    if (mostrarMensaje.temporizador) {
        window.clearTimeout(mostrarMensaje.temporizador);
    }

    mostrarMensaje.temporizador = window.setTimeout(() => {
        toast.classList.remove("visible");
        mostrarMensaje.temporizador = null;
    }, 3500);
}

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
    inicializarHistorial(detalle, "VIABILIDAD");
    inicializarHistorial(detalle, "CONSTRUCCION");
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
            boton.focus();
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
   CICLO DE VIDA Y PERMISOS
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
            nombre: "Construcción UK",
            descripcion: "Gestiona la construcción externa e interna."
        },
        {
            codigo: "EQUIPOS",
            nombre: "Equipos",
            descripcion: "Consulta la información de los equipos."
        },
        {
            codigo: "MIGRACION",
            nombre: "Migración",
            descripcion: "Consulta la información de migración."
        },
        {
            codigo: "ENTREGA",
            nombre: "Entrega",
            descripcion: "Consulta las pruebas y los datos de entrega."
        }
    ];

    const faseGuardada = normalizarCodigoFase(
        detalle.dataset.faseActual || "VIABILIDAD"
    );

    let indiceRegistrado = fases.findIndex(
        (fase) => fase.codigo === faseGuardada
    );

    if (faseGuardada === "FINALIZADO") {
        indiceRegistrado = fases.length - 1;
    }

    if (indiceRegistrado < 0) {
        indiceRegistrado = 0;
    }

    const tipoUsuario = normalizarTexto(
        detalle.dataset.tipoUsuario || ""
    );

    const esCliente = tipoUsuario === "CLIENTE";

    const formulario = document.getElementById(
        "form-detalle-servicio"
    );

    let indiceSeleccionado = indiceRegistrado;

    function aplicarPermisosDeEdicion(fase) {
        const faseActual = normalizarCodigoFase(
            detalle.dataset.faseActual || "VIABILIDAD"
        );

        const codigoFase = normalizarCodigoFase(fase.codigo);
        const tipo = normalizarTexto(
            detalle.dataset.tipoUsuario || ""
        );

        const esPerfilCliente = tipo === "CLIENTE";
        const esFaseActual = codigoFase === faseActual;

        const fasesEditables = [
            "VIABILIDAD",
            "CONSTRUCCION"
        ];

        const puedeEditar =
            !esPerfilCliente &&
            esFaseActual &&
            fasesEditables.includes(codigoFase);

        paneles.forEach((panel) => {
            const codigoPanel = normalizarCodigoFase(
                panel.dataset.phasePanel
            );

            if (codigoPanel !== codigoFase) return;

            panel.querySelectorAll(
                "input, select, textarea"
            ).forEach((campo) => {
                if (
                    campo.name === "csrfmiddlewaretoken" ||
                    campo.name === "accion"
                ) {
                    return;
                }

                if (campo.name === "circuito") {
                    campo.readOnly = true;
                    campo.disabled = false;
                    return;
                }

                campo.disabled = !puedeEditar;
                campo.readOnly = false;
            });

            panel.querySelectorAll(
                "button[data-action], button[type='submit']"
            ).forEach((boton) => {
                boton.disabled = !puedeEditar;
            });

            const aviso = panel.querySelector(
                "[data-phase-readonly-message]"
            );

            if (aviso) {
                aviso.hidden = puedeEditar;

                if (esPerfilCliente) {
                    aviso.textContent =
                        "Tu perfil tiene permisos de consulta.";
                } else if (!esFaseActual) {
                    aviso.textContent =
                        "Esta fase no es la fase actual del servicio.";
                } else {
                    aviso.textContent =
                        "No tienes permisos para editar esta fase.";
                }
            }
        });

        const botonGuardar = document.getElementById(
            "btn-guardar-detalle"
        );

        if (botonGuardar) {
            botonGuardar.hidden = !puedeEditar;
            botonGuardar.disabled = !puedeEditar;
        }

        const botonSiguiente = document.getElementById(
            "btn-siguiente-fase"
        );

        if (botonSiguiente) {
            botonSiguiente.hidden = !puedeEditar;
            botonSiguiente.disabled = !puedeEditar;
        }

        const botonViabilidad = document.getElementById(
            "abrir-formulario-actualizacion"
        );

        if (botonViabilidad) {
            const permitido =
                puedeEditar && codigoFase === "VIABILIDAD";

            botonViabilidad.hidden = !permitido;
            botonViabilidad.disabled = !permitido;
        }

        const botonConstruccion = document.getElementById(
            "abrir-formulario-actualizacion-construccion"
        );

        if (botonConstruccion) {
            const permitido =
                puedeEditar && codigoFase === "CONSTRUCCION";

            botonConstruccion.hidden = !permitido;
            botonConstruccion.disabled = !permitido;
        }

        const contenedorViabilidad = document.getElementById(
            "contenedor-formulario-actualizacion"
        );

        const contenedorConstruccion = document.getElementById(
            "contenedor-formulario-actualizacion-construccion"
        );

        if (
            contenedorViabilidad &&
            !(puedeEditar && codigoFase === "VIABILIDAD")
        ) {
            contenedorViabilidad.hidden = true;
        }

        if (
            contenedorConstruccion &&
            !(puedeEditar && codigoFase === "CONSTRUCCION")
        ) {
            contenedorConstruccion.hidden = true;
        }
    }

    function mostrarFase(indice) {
        const fase = fases[indice];

        if (!fase) return;

        if (indice > indiceRegistrado) {
            mostrarMensaje(
                "Esta fase todavía no está habilitada para el circuito."
            );
            return;
        }

        const panelDisponible = paneles.some(
            (panel) =>
                normalizarCodigoFase(panel.dataset.phasePanel) ===
                fase.codigo
        );

        if (!panelDisponible) {
            mostrarMensaje(
                "Esta fase no está disponible en la vista actual."
            );
            return;
        }

        indiceSeleccionado = indice;

        paneles.forEach((panel) => {
            const activo =
                normalizarCodigoFase(panel.dataset.phasePanel) ===
                fase.codigo;

            panel.hidden = !activo;
            panel.classList.toggle("active", activo);
        });

        botones.forEach((boton) => {
            const codigoBoton = normalizarCodigoFase(
                boton.dataset.phase
            );

            const indiceBoton = fases.findIndex(
                (item) => item.codigo === codigoBoton
            );

            const activo = codigoBoton === fase.codigo;
            const bloqueado = indiceBoton > indiceRegistrado;

            boton.classList.toggle("active", activo);
            boton.classList.toggle(
                "completed",
                indiceBoton >= 0 && indiceBoton < indiceRegistrado
            );

            boton.disabled = bloqueado;

            if (activo) {
                boton.setAttribute("aria-current", "step");
            } else {
                boton.removeAttribute("aria-current");
            }
        });

        const titulo = document.getElementById("fase-titulo");
        const descripcion = document.getElementById("fase-descripcion");
        const etiqueta = document.getElementById("fase-etiqueta");
        const estado = document.getElementById("fase-estado");
        const contador = document.getElementById("contador-fase");
        const textoFaseActual = document.getElementById(
            "texto-fase-actual"
        );

        if (titulo) titulo.textContent = fase.nombre;
        if (descripcion) descripcion.textContent = fase.descripcion;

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
            textoFaseActual.textContent = `Consulta: ${fase.nombre}`;
        }

        aplicarPermisosDeEdicion(fase);
        actualizarBotonesNavegacion();
    }

    function actualizarBotonesNavegacion() {
        const anterior = document.getElementById("btn-fase-anterior");
        const siguiente = document.getElementById("btn-fase-siguiente");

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
            const codigoBoton = normalizarCodigoFase(
                boton.dataset.phase
            );

            const indice = fases.findIndex(
                (fase) => fase.codigo === codigoBoton
            );

            if (indice >= 0) mostrarFase(indice);
        });
    });

    document.getElementById("btn-fase-anterior")
        ?.addEventListener("click", () => {
            mostrarFase(indiceSeleccionado - 1);
        });

    document.getElementById("btn-fase-siguiente")
        ?.addEventListener("click", () => {
            if (indiceSeleccionado < indiceRegistrado) {
                mostrarFase(indiceSeleccionado + 1);
            } else {
                mostrarMensaje(
                    "Guarda y completa la fase actual para solicitar el avance."
                );
            }
        });

    formulario?.addEventListener("submit", (event) => {
        const faseSeleccionada = fases[indiceSeleccionado];

        const puedeGuardar =
            !esCliente &&
            faseSeleccionada?.codigo === faseGuardada &&
            ["VIABILIDAD", "CONSTRUCCION"].includes(
                faseSeleccionada.codigo
            );

        if (!puedeGuardar) {
            event.preventDefault();
            mostrarMensaje("Esta fase está bloqueada para edición.");
        }
    }, true);

    mostrarFase(indiceRegistrado);
}

/* =========================================================
   FORMULARIO PRINCIPAL
   ========================================================= */

function inicializarFormulario() {
    const formulario = document.getElementById(
        "form-detalle-servicio"
    );

    const campoAccion = document.getElementById("accion-formulario");

    const botonGuardar = document.getElementById("btn-guardar-detalle");
    const botonSiguiente = document.getElementById("btn-siguiente-fase");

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

        if (!["guardar", "siguiente"].includes(campoAccion.value)) {
            campoAccion.value = "guardar";
        }
    });
}

/* =========================================================
   HISTORIAL DE VIABILIDAD Y CONSTRUCCIÓN
   ========================================================= */

function inicializarHistorial(detalle, fase) {
    const esConstruccion = fase === "CONSTRUCCION";

    const buscar = (...ids) => {
        for (const id of ids) {
            const elemento = document.getElementById(id);
            if (elemento) return elemento;
        }

        return null;
    };

    const botonAbrir = esConstruccion
        ? buscar(
            "abrir-formulario-actualizacion-construccion",
            "abrir-formulario-construccion"
        )
        : buscar("abrir-formulario-actualizacion");

    const contenedorFormulario = esConstruccion
        ? buscar(
            "contenedor-formulario-actualizacion-construccion",
            "contenedor-formulario-construccion"
        )
        : buscar("contenedor-formulario-actualizacion");

    const formulario = esConstruccion
        ? buscar(
            "form-actualizacion-construccion",
            "form-actualizacion-construccion-uk"
        )
        : buscar("form-actualizacion-viabilidad");

    const botonCancelar = esConstruccion
        ? buscar(
            "cancelar-actualizacion-construccion",
            "cancelar-construccion"
        )
        : buscar("cancelar-actualizacion");

    const botonGuardar = esConstruccion
        ? buscar(
            "guardar-actualizacion-construccion",
            "guardar-construccion"
        )
        : buscar("guardar-actualizacion");

    const estado = esConstruccion
        ? buscar(
            "estado-historial-construccion",
            "estado-historial-construccion-uk"
        )
        : buscar("estado-historial");

    const lista = esConstruccion
        ? buscar(
            "lista-historial-construccion",
            "historial-construccion-lista"
        )
        : buscar("lista-historial");

    const mensaje = esConstruccion
        ? buscar(
            "mensaje-actualizacion-construccion",
            "mensaje-construccion"
        )
        : buscar("mensaje-actualizacion");

    const urlHistorial = esConstruccion
        ? detalle.dataset.historialConstruccionUrl
        : detalle.dataset.historialViabilidadUrl;

    const urlGuardar = esConstruccion
        ? detalle.dataset.guardarActualizacionConstruccionUrl
        : detalle.dataset.guardarActualizacionUrl;

    if (!estado || !lista) return;

    if (!urlHistorial) {
        estado.hidden = false;
        estado.textContent =
            "La URL del historial no está configurada en el HTML.";
        return;
    }

    const faseActual = normalizarCodigoFase(
        detalle.dataset.faseActual || "VIABILIDAD"
    );

    const tipoUsuario = normalizarTexto(
        detalle.dataset.tipoUsuario || ""
    );

    const puedeEditar =
        tipoUsuario !== "CLIENTE" &&
        faseActual === fase;

    if (botonAbrir) {
        botonAbrir.hidden = !puedeEditar;
        botonAbrir.disabled = !puedeEditar;
    }

    botonAbrir?.addEventListener("click", () => {
        if (!puedeEditar || !contenedorFormulario) return;

        contenedorFormulario.hidden = false;

        if (mensaje) mensaje.textContent = "";

        formulario?.querySelector(
            '[name="tipo_actualizacion"]'
        )?.focus();
    });

    botonCancelar?.addEventListener("click", () => {
        formulario?.reset();

        if (contenedorFormulario) {
            contenedorFormulario.hidden = true;
        }

        if (mensaje) mensaje.textContent = "";
    });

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
                    "El formato del historial no es válido."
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
                titulo.textContent = item.tipo ||
                    `Actualización de ${
                        esConstruccion ? "construcción" : "viabilidad"
                    }`;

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

                [
                    ["Descripción", item.descripcion],
                    ["Próxima acción", item.proxima_accion],
                    ["Responsable", item.responsable],
                    ["Visibilidad", item.visibilidad]
                ].forEach(([nombre, valor]) => {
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
            console.error(`Error al cargar ${fase}:`, error);

            estado.hidden = false;
            estado.textContent =
                error.message ||
                "No se pudo cargar el historial.";
        }
    }

    formulario?.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (!puedeEditar) {
            if (mensaje) {
                mensaje.textContent =
                    "La fase está cerrada o tu perfil es de consulta.";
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

        const formData = new FormData(formulario);

        const datos = {
            tipo_actualizacion: formData.get("tipo_actualizacion"),
            estado_actividad: formData.get("estado_actividad"),
            descripcion: (formData.get("descripcion") || "").trim(),
            proxima_accion:
                (formData.get("proxima_accion") || "").trim(),
            responsable_accion:
                (formData.get("responsable_accion") || "").trim(),
            visibilidad: formData.get("visibilidad")
        };

        if (botonGuardar) botonGuardar.disabled = true;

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

            if (mensaje) mensaje.textContent = "";

            mostrarMensaje(
                resultado.mensaje ||
                "Actualización guardada correctamente."
            );

            await cargarHistorial();
        } catch (error) {
            console.error(`Error al guardar ${fase}:`, error);

            if (mensaje) {
                mensaje.textContent =
                    error.message ||
                    "No se pudo guardar la actualización.";
            }
        } finally {
            if (botonGuardar) {
                botonGuardar.disabled = !puedeEditar;
            }
        }
    });

    buscar(
        esConstruccion
            ? "recargar-historial-construccion"
            : "recargar-historial"
    )?.addEventListener("click", cargarHistorial);

    detalle.querySelectorAll("[data-phase]").forEach((boton) => {
        if (normalizarCodigoFase(boton.dataset.phase) === fase) {
            boton.addEventListener("click", cargarHistorial);
        }
    });

    cargarHistorial();
}

/* =========================================================
   NORMALIZACIÓN DE DATOS DEL HTML
   ========================================================= */

function normalizarTexto(valor) {
    return String(valor || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .trim()
        .toUpperCase();
}

function normalizarCodigoFase(valor) {
    const codigo = normalizarTexto(valor)
        .replace(/[_-]+/g, " ")
        .replace(/\s+/g, " ")
        .trim();

    const equivalencias = {
        "CONSTRUCCION UK": "CONSTRUCCION",
        "CONSTRUCCION U K": "CONSTRUCCION",
        "INSTALACION UK": "CONSTRUCCION",
        "INSTALACION ULTIMO KILOMETRO": "CONSTRUCCION",
        "FINALIZADO": "FINALIZADO"
    };

    return equivalencias[codigo] || codigo.replace(/ /g, "");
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
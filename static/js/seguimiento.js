
/* =========================================================
COLTIG — Seguimiento y gestión de servicios
Archivo: static/js/seguimiento.js
========================================================= */

document.addEventListener("DOMContentLoaded", () => {
    inicializarMenuPerfil();
    inicializarFiltros();
    inicializarNavegacion();
    inicializarBotonesDetalle();
    inicializarComentarios();
    inicializarNit();
    inicializarUbicaciones();
    inicializarProveedor();
    inicializarAnchoBanda();
    inicializarFiltrosCMDB();

    // Confirmación de servicio agregado
    // NOTIFICACIONES DE DJANGO
    const mensajesDjango = document.querySelectorAll(
        ".messages-container .message"
    );

    if (mensajesDjango.length > 0) {
        mensajesDjango.forEach((mensaje, index) => {
            const texto = mensaje.textContent.trim();

            if (texto) {
                setTimeout(() => {
                    mostrarToast(texto);
                }, index * 3200);
            }
        });
    } else {
        // Confirmación de servicio agregado
        const confirmacion = document.getElementById(
            "confirmacion-servicio-guardado"
        );

        if (confirmacion) {
            mostrarToast(
                confirmacion.dataset.mensaje ||
                "Servicio guardado correctamente."
            );
        }
    }
});

/* =========================================================
MENÚ DE PERFIL
========================================================= */

function inicializarMenuPerfil() {
    const boton = document.getElementById("profile-button");
    const menu = document.getElementById("profile-dropdown");
    const contenedor = document.querySelector(".profile-menu-container");

    if (!boton || !menu || !contenedor) return;

    const cerrarMenu = () => {
        menu.hidden = true;
        boton.setAttribute("aria-expanded", "false");
    };

    const alternarMenu = (event) => {
        event.preventDefault();
        event.stopPropagation();

        const abrir = menu.hidden;
        menu.hidden = !abrir;
        boton.setAttribute("aria-expanded", String(abrir));
    };

    cerrarMenu();

    boton.addEventListener("click", alternarMenu);

    menu.addEventListener("click", (event) => {
        event.stopPropagation();
    });

    document.addEventListener("click", (event) => {
        if (!contenedor.contains(event.target)) {
            cerrarMenu();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !menu.hidden) {
            cerrarMenu();
            boton.focus();
        }
    });
}

/* =========================================================
FILTROS Y BÚSQUEDA DE SERVICIOS
========================================================= */

function inicializarFiltros() {
    const filtroEstado = document.getElementById("filtro-estado");
    const campoBusqueda = document.getElementById("buscar-servicio");
    const tabla = document.getElementById("tabla-servicios");

    if (!tabla) return;

    const filas = Array.from(tabla.querySelectorAll("tr")).filter(
        (fila) =>
            fila.id !== "fila-vacia-inicial" &&
            fila.id !== "fila-sin-resultados"
    );

    const filaVacia = document.getElementById("fila-vacia-inicial");
    const totalServicios = document.getElementById("total-servicios");
    const textoResultados = document.getElementById("texto-resultados");

    function aplicarFiltros() {
        const estadoSeleccionado = filtroEstado
            ? filtroEstado.value.trim().toUpperCase()
            : "";

        const busqueda = normalizarTexto(
            campoBusqueda ? campoBusqueda.value : ""
        );

        let cantidadVisible = 0;

        filas.forEach((fila) => {
            const estado = (fila.dataset.estado || "").toUpperCase();
            const circuito = normalizarTexto(fila.dataset.circuito || "");
            const contenido = normalizarTexto(
                fila.dataset.busqueda || fila.textContent
            );

            const coincideEstado =
                !estadoSeleccionado || estado === estadoSeleccionado;

            const coincideBusqueda =
                !busqueda ||
                circuito.includes(busqueda) ||
                contenido.includes(busqueda);

            const mostrar = coincideEstado && coincideBusqueda;
            fila.hidden = !mostrar;

            if (mostrar) cantidadVisible++;
        });

        if (filaVacia) {
            filaVacia.hidden = filas.length > 0;
        }

        actualizarFilaSinResultados(
            tabla,
            cantidadVisible,
            filas.length
        );

        if (totalServicios) {
            totalServicios.textContent = cantidadVisible;
        }

        if (textoResultados) {
            textoResultados.textContent =
                cantidadVisible === 1
                    ? "1 servicio encontrado"
                    : `${cantidadVisible} servicios encontrados`;
        }
    }

    filtroEstado?.addEventListener("change", aplicarFiltros);
    campoBusqueda?.addEventListener("input", aplicarFiltros);

    aplicarFiltros();
}

/* =========================================================
NORMALIZACIÓN DE TEXTO
========================================================= */

function normalizarTexto(texto) {
    return String(texto)
        .toLocaleLowerCase("es")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .trim();
}

/* =========================================================
FILA SIN RESULTADOS
========================================================= */

function actualizarFilaSinResultados(
    tabla,
    cantidadVisible,
    cantidadTotal
) {
    let fila = document.getElementById("fila-sin-resultados");

    if (cantidadTotal === 0 || cantidadVisible > 0) {
        fila?.remove();
        return;
    }

    if (!fila) {
        fila = document.createElement("tr");
        fila.id = "fila-sin-resultados";

        const celda = document.createElement("td");
        celda.colSpan = 7;

        const contenedor = document.createElement("div");
        contenedor.className = "empty-state";

        const titulo = document.createElement("h3");
        titulo.textContent = "No se encontraron resultados";

        const mensaje = document.createElement("p");
        mensaje.textContent =
            "Prueba con otro circuito, cliente o estado.";

        contenedor.append(titulo, mensaje);
        celda.appendChild(contenedor);
        fila.appendChild(celda);
    }

    tabla.appendChild(fila);
}

/* =========================================================
NAVEGACIÓN DE MÓDULOS PENDIENTES
========================================================= */

function inicializarNavegacion() {
    document.querySelectorAll("[data-placeholder]").forEach((enlace) => {
        enlace.addEventListener("click", (event) => {
            event.preventDefault();

            mostrarToast(
                `${enlace.dataset.placeholder}: módulo pendiente de implementación.`
            );
        });
    });
}

/* =========================================================
BOTONES VER DETALLE
========================================================= */

function inicializarBotonesDetalle() {
    document.querySelectorAll(".button-detail").forEach((boton) => {
        boton.addEventListener("click", () => {
            const circuito = boton.dataset.circuito;

            if (!circuito) {
                mostrarToast(
                    "No se encontró el circuito del servicio."
                );
                return;
            }

            mostrarToast(
                `Detalle del circuito ${circuito}: pendiente de implementación.`
            );
        });
    });
}

/* =========================================================
COMENTARIOS
========================================================= */

function inicializarComentarios() {
    const comentarios = document.getElementById("comentarios");
    const botonEditar = document.getElementById("editar-comentario");
    const botonVer = document.getElementById("ver-comentario");

    if (!comentarios) return;

    botonEditar?.addEventListener("click", () => {
        comentarios.focus();

        const posicion = comentarios.value.length;
        comentarios.setSelectionRange(posicion, posicion);
    });

    botonVer?.addEventListener("click", () => {
        const comentario = comentarios.value.trim();

        if (!comentario) {
            mostrarToast("No hay comentarios para mostrar.");
            comentarios.focus();
            return;
        }

        window.alert(comentario);
    });
}

/* =========================================================
NIT AUTOMÁTICO SEGÚN CLIENTE
========================================================= */

function inicializarNit() {
    const cliente = document.getElementById("cliente");
    const nit = document.getElementById("nit");

    if (!cliente || !nit) return;

    function actualizarNit() {
        const opcion = cliente.options[cliente.selectedIndex];
        nit.value = opcion ? (opcion.dataset.nit || "") : "";
    }

    cliente.addEventListener("change", actualizarNit);
    actualizarNit();
}

/* =========================================================
UBICACIÓN: DEPARTAMENTOS Y MUNICIPIOS
========================================================= */

function inicializarUbicaciones() {
    const departamentoSelect = document.getElementById("departamento");
    const ciudadSelect = document.getElementById("ciudad");

    if (!departamentoSelect || !ciudadSelect) return;

    const departamentoInicial = departamentoSelect.value;
    const ciudadInicial = ciudadSelect.value;

    const URL_MUNICIPIOS =
        "https://www.datos.gov.co/resource/gdxc-w37w.json?$limit=5000";

    const URL_CENTROS =
        "https://www.datos.gov.co/resource/xaxy-8nri.json?$limit=10000";

    let municipios = [];
    let centrosPoblados = [];

    function agregarOpcion(select, texto, valor, selected = false) {
        const opcion = document.createElement("option");
        opcion.textContent = texto;
        opcion.value = valor;
        opcion.selected = selected;
        select.appendChild(opcion);
    }

    function textoLimpio(valor) {
        return String(valor || "").trim();
    }

    function cargarCiudades(codigoDepartamento, valorInicial = "") {
        ciudadSelect.innerHTML = "";

        agregarOpcion(
            ciudadSelect,
            "Seleccione ciudad, municipio o pueblo",
            ""
        );

        const municipiosDelDepartamento = municipios
            .filter((item) => item.cod_dpto === codigoDepartamento)
            .sort((a, b) =>
                (a.nom_mpio || "").localeCompare(
                    b.nom_mpio || "",
                    "es"
                )
            );

        municipiosDelDepartamento.forEach((item) => {
            const nombre = textoLimpio(item.nom_mpio);

            agregarOpcion(
                ciudadSelect,
                nombre,
                nombre,
                nombre === valorInicial
            );
        });

        const centrosDelDepartamento = centrosPoblados
            .filter(
                (item) =>
                    item.codigo_departamento === codigoDepartamento &&
                    item.tipo_centro_poblado === "CP"
            )
            .sort((a, b) => {
                const municipio = (
                    a.nombre_municipio || ""
                ).localeCompare(
                    b.nombre_municipio || "",
                    "es"
                );

                return (
                    municipio ||
                    (a.nombre_centro_poblado || "").localeCompare(
                        b.nombre_centro_poblado || "",
                        "es"
                    )
                );
            });

        centrosDelDepartamento.forEach((item) => {
            const centro = textoLimpio(
                item.nombre_centro_poblado
            );

            if (!centro) return;

            agregarOpcion(
                ciudadSelect,
                centro,
                centro,
                centro === valorInicial
            );
        });

        ciudadSelect.disabled = false;

        if (
            valorInicial &&
            !Array.from(ciudadSelect.options).some(
                (opcion) => opcion.value === valorInicial
            )
        ) {
            agregarOpcion(
                ciudadSelect,
                valorInicial,
                valorInicial,
                true
            );
        }
    }

    async function cargarUbicaciones() {
        try {
            const [
                respuestaMunicipios,
                respuestaCentros
            ] = await Promise.all([
                fetch(URL_MUNICIPIOS),
                fetch(URL_CENTROS)
            ]);

            if (
                !respuestaMunicipios.ok ||
                !respuestaCentros.ok
            ) {
                throw new Error(
                    "No fue posible consultar la información DIVIPOLA."
                );
            }

            [
                municipios,
                centrosPoblados
            ] = await Promise.all([
                respuestaMunicipios.json(),
                respuestaCentros.json()
            ]);

            const departamentos = new Map();

            municipios.forEach((item) => {
                if (item.cod_dpto && item.dpto) {
                    departamentos.set(
                        item.cod_dpto,
                        item.dpto
                    );
                }
            });

            departamentoSelect.innerHTML = "";

            agregarOpcion(
                departamentoSelect,
                "Seleccione un departamento",
                ""
            );

            Array.from(departamentos.entries())
                .sort((a, b) =>
                    a[1].localeCompare(b[1], "es")
                )
                .forEach(([codigo, nombre]) => {
                    agregarOpcion(
                        departamentoSelect,
                        nombre,
                        nombre,
                        nombre === departamentoInicial
                    );
                });

            departamentoSelect.addEventListener(
                "change",
                function () {
                    const seleccionado = Array.from(
                        departamentos.entries()
                    ).find(
                        ([codigo, nombre]) =>
                            nombre === this.value
                    );

                    cargarCiudades(
                        seleccionado ? seleccionado[0] : ""
                    );
                }
            );

            if (departamentoInicial) {
                const codigoInicial = Array.from(
                    departamentos.entries()
                ).find(
                    ([codigo, nombre]) =>
                        nombre === departamentoInicial
                );

                if (codigoInicial) {
                    departamentoSelect.value =
                        departamentoInicial;

                    cargarCiudades(
                        codigoInicial[0],
                        ciudadInicial
                    );
                }
            } else {
                ciudadSelect.innerHTML = "";

                agregarOpcion(
                    ciudadSelect,
                    "Seleccione primero un departamento",
                    ""
                );

                ciudadSelect.disabled = true;
            }

        } catch (error) {
            console.error(
                "Error cargando DIVIPOLA:",
                error
            );

            departamentoSelect.innerHTML = "";

            agregarOpcion(
                departamentoSelect,
                "No se pudo cargar la lista de departamentos",
                ""
            );

            ciudadSelect.innerHTML = "";

            agregarOpcion(
                ciudadSelect,
                "No se pudo cargar la lista de municipios",
                ""
            );

            ciudadSelect.disabled = true;
        }
    }

    cargarUbicaciones();
}

/* =========================================================
PROVEEDOR SEGÚN TECNOLOGÍA
========================================================= */

function inicializarProveedor() {
    const tecnologiaInput =
        document.getElementById("tecnologia");

    const proveedorSelect =
        document.getElementById("proveedor");

    if (!tecnologiaInput || !proveedorSelect) return;

    const proveedoresTerceros = [
        "MEDIO COMERCIO",
        "UNET",
        "MUISCAS",
        "ISM"
    ];

    function actualizarProveedor() {
        const tecnologia = tecnologiaInput.value
            .trim()
            .toUpperCase();

        const proveedorActual = proveedorSelect.value;

        if (
            tecnologia === "FTTH" ||
            tecnologia === "FO"
        ) {
            proveedorSelect.value = "TIGO";

        } else if (tecnologia === "SATELITAL") {
            proveedorSelect.value = "STARLINK";

        } else if (tecnologia === "FO-TERCEROS") {
            if (
                !proveedoresTerceros.includes(proveedorActual) &&
                proveedorActual !== "OTRO"
            ) {
                proveedorSelect.value = "";
            }

        } else if (
            proveedorActual === "TIGO" ||
            proveedorActual === "STARLINK" ||
            proveedoresTerceros.includes(proveedorActual)
        ) {
            proveedorSelect.value = "";
        }
    }

    tecnologiaInput.addEventListener(
        "input",
        actualizarProveedor
    );

    tecnologiaInput.addEventListener(
        "change",
        actualizarProveedor
    );

    actualizarProveedor();
}

/* =========================================================
ANCHO DE BANDA: FORMATO Mbps
========================================================= */

function inicializarAnchoBanda() {
    const anchoBandaInput =
        document.getElementById("ancho_banda");

    if (!anchoBandaInput) return;

    function obtenerNumeroAnchoBanda(valor) {
        return String(valor || "")
            .replace(/\s*Mbps\s*$/i, "")
            .replace(/\D/g, "");
    }

    anchoBandaInput.addEventListener(
        "input",
        function () {
            this.value = obtenerNumeroAnchoBanda(
                this.value
            );
        }
    );

    anchoBandaInput.addEventListener(
        "blur",
        function () {
            const numero = obtenerNumeroAnchoBanda(
                this.value
            );

            this.value = numero
                ? `${numero} Mbps`
                : "";
        }
    );

    anchoBandaInput.addEventListener(
        "focus",
        function () {
            this.value = obtenerNumeroAnchoBanda(
                this.value
            );
        }
    );

    const numeroInicial = obtenerNumeroAnchoBanda(
        anchoBandaInput.value
    );

    if (numeroInicial) {
        anchoBandaInput.value =
            `${numeroInicial} Mbps`;
    }

    if (anchoBandaInput.form) {
        anchoBandaInput.form.addEventListener(
            "submit",
            function () {
                const numero = obtenerNumeroAnchoBanda(
                    anchoBandaInput.value
                );

                anchoBandaInput.value = numero
                    ? `${numero} Mbps`
                    : "";
            }
        );
    }
}

/* =========================================================
NOTIFICACIONES
========================================================= */

let temporizadorToast = null;

function mostrarToast(mensaje) {
    const toast = document.getElementById("toast");

    if (!toast) return;

    toast.textContent = mensaje;
    toast.classList.add("visible");

    if (temporizadorToast !== null) {
        window.clearTimeout(temporizadorToast);
    }

    temporizadorToast = window.setTimeout(() => {
        toast.classList.remove("visible");
        temporizadorToast = null;
    }, 3000);
}

/* =========================================================
FILTROS Y BÚSQUEDA DE LA CMDB
Comparte el mismo archivo JavaScript con Seguimiento.
========================================================= */

function inicializarFiltrosCMDB() {
    const tabla = document.getElementById("tabla-cmdb");
    const buscador = document.getElementById("buscar-cmdb");
    const filtroFase = document.getElementById("filtro-fase-cmdb");
    const contador = document.getElementById("texto-resultados");

    // En las vistas distintas de CMDB estos elementos no existen.
    if (!tabla) return;

    const filas = Array.from(
        tabla.querySelectorAll("tr[data-fase]")
    );

    function aplicarFiltros() {
        const textoBusqueda = normalizarTexto(
            buscador ? buscador.value : ""
        );

        const faseSeleccionada = filtroFase
            ? filtroFase.value.trim().toUpperCase()
            : "";

        let visibles = 0;

        filas.forEach((fila) => {
            const textoFila = normalizarTexto(
                `${fila.dataset.busqueda || ""} ${fila.textContent || ""}`
            );

            const faseFila = (fila.dataset.fase || "").trim().toUpperCase();

            const coincideTexto =
                !textoBusqueda || textoFila.includes(textoBusqueda);

            const coincideFase =
                !faseSeleccionada || faseFila === faseSeleccionada;

            const mostrar = coincideTexto && coincideFase;

            fila.hidden = !mostrar;

            if (mostrar) visibles++;
        });

        if (contador) {
            contador.textContent = visibles === 1
                ? "1 servicio encontrado"
                : `${visibles} servicios encontrados`;
        }
    }

    buscador?.addEventListener("input", aplicarFiltros);
    filtroFase?.addEventListener("change", aplicarFiltros);

    aplicarFiltros();
}

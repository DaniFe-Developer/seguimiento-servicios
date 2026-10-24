
document.addEventListener("DOMContentLoaded", function () {
    const modal = document.getElementById("modal-error");
    const botonCerrar = document.getElementById("cerrar-modal-error");

    if (!modal || !botonCerrar) {
        return;
    }

    botonCerrar.addEventListener("click", function () {
        modal.remove();
    });

    botonCerrar.focus();
});


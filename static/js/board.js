/**
 * board.js
 * Kanban board: drag a card to another column (HTML drag and drop), or pick a column in
 * the card's dropdown (handy on phones, where dragging doesn't work well). The card moves
 * at once and the change is saved with fetch; if saving fails, it goes back.
 * Without JavaScript, the dropdown and its Move button work as a normal form.
 * Wrapped in an IIFE so none of its variables become global.
 */
(function () {
    "use strict";

    const board = document.querySelector("#kanban-board");
    if (!board) {
        return;
    }
    const errorBox = document.querySelector("#board-error");
    const FETCH = { "X-Requested-With": "fetch" };
    let dragged = null; // the card being dragged

    function columnFor(status) {
        return board.querySelector('.kanban-column[data-status="' + status + '"]');
    }

    /** Puts a card in a column, sorted by due date like the rest of the column. */
    function placeCard(card, column) {
        const zone = column.querySelector(".kanban-dropzone");
        const later = Array.from(zone.querySelectorAll(".kanban-card")).find(function (other) {
            return other !== card && other.dataset.due > card.dataset.due;
        });
        zone.insertBefore(card, later || null);
        card.querySelector("select").value = column.dataset.status;
        card.classList.toggle("is-completed", column.dataset.status === "completed");
    }

    /** Recounts the cards in every column for the badges in the column headers. */
    function updateCounts() {
        board.querySelectorAll(".kanban-column").forEach(function (column) {
            column.querySelector(".column-count").textContent = column.querySelectorAll(".kanban-card").length;
        });
    }

    /** Moves a card on the page straight away, then saves the new status with fetch. */
    async function moveCard(card, status) {
        const from = card.closest(".kanban-column");
        const to = columnFor(status);
        if (!to || from === to) {
            return;
        }
        placeCard(card, to);
        updateCounts();
        errorBox.textContent = "";

        const form = card.querySelector(".move-form");
        const body = new FormData(form);
        body.set("status", status);
        try {
            const response = await fetch(form.action, { method: "POST", headers: FETCH, body: body });
            const data = await response.json();
            if (!data.ok) {
                throw new Error(data.message);
            }
        } catch (error) {
            placeCard(card, from); // not saved: put the card back
            updateCounts();
            errorBox.textContent = "The task couldn't be moved. Please try again.";
        }
    }

    /* ---------- Drag and drop (one listener of each kind for the whole board) ---------- */

    board.addEventListener("dragstart", function (event) {
        const card = event.target.closest(".kanban-card");
        if (!card) {
            return;
        }
        dragged = card;
        card.classList.add("dragging");
        event.dataTransfer.effectAllowed = "move";
        event.dataTransfer.setData("text/plain", card.querySelector(".kanban-title").textContent); // Firefox needs some data to start a drag
    });

    board.addEventListener("dragover", function (event) {
        const column = event.target.closest(".kanban-column");
        if (!column || !dragged) {
            return;
        }
        event.preventDefault(); // allows dropping here
        board.querySelectorAll(".kanban-column").forEach(function (other) {
            other.classList.toggle("drag-over", other === column);
        });
    });

    board.addEventListener("drop", function (event) {
        const column = event.target.closest(".kanban-column");
        if (!column || !dragged) {
            return;
        }
        event.preventDefault();
        moveCard(dragged, column.dataset.status);
    });

    board.addEventListener("dragend", function () {
        if (dragged) {
            dragged.classList.remove("dragging");
        }
        dragged = null;
        board.querySelectorAll(".drag-over").forEach(function (column) {
            column.classList.remove("drag-over");
        });
    });

    /* ---------- The dropdown on each card ---------- */

    board.querySelectorAll(".move-form button").forEach(function (button) {
        button.classList.add("d-none"); // with JavaScript, choosing a column is enough
    });

    board.addEventListener("change", function (event) {
        if (event.target.matches(".move-form select")) {
            moveCard(event.target.closest(".kanban-card"), event.target.value);
        }
    });

    board.addEventListener("submit", function (event) {
        if (event.target.matches(".move-form")) {
            event.preventDefault();
            moveCard(event.target.closest(".kanban-card"), event.target.querySelector("select").value);
        }
    });
})();
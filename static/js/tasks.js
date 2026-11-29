/**
 * tasks.js
 * Tasks page without reloads:
 *  - search, filters and sorting update the list as you type or choose (like the midterm),
 *  - edit opens a form inside the task itself, and saving replaces only that task,
 *  - the complete button updates the task and the counters.
 * Everything still works without JavaScript (normal forms and pages).
 * Wrapped in an IIFE so none of its variables become global.
 */
(function () {
    "use strict";

    const results = document.querySelector("#task-results");
    if (!results) {
        return;
    }
    const filterForm = document.querySelector("#task-filters");
    const FETCH = { "X-Requested-With": "fetch" };
    const originals = new WeakMap(); // each task's HTML before editing, for Cancel
    let searchTimer = null;

    /* ---------- Search, filters and sorting ---------- */

    /** Asks the server for the filtered list and swaps it in; the address bar keeps the filters. */
    async function refreshList() {
        const query = new URLSearchParams(new FormData(filterForm)).toString();
        const url = window.location.pathname + (query ? "?" + query : "");
        try {
            const response = await fetch(url, { headers: FETCH });
            if (response.ok) {
                results.innerHTML = await response.text();
                history.replaceState(null, "", url);
            }
        } catch (error) {
            filterForm.submit(); // offline for a moment: fall back to a normal page load
        }
    }

    filterForm.querySelector('button[type="submit"]').classList.add("d-none"); // Apply isn't needed
    filterForm.addEventListener("submit", function (event) {
        event.preventDefault();
        refreshList();
    });
    filterForm.querySelectorAll("select").forEach(function (select) {
        select.addEventListener("change", refreshList);
    });
    // Search waits until typing pauses for 300 ms, so it doesn't ask the server on every key
    filterForm.querySelector('input[name="q"]').addEventListener("input", function () {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(refreshList, 300);
    });
    document.querySelector("#clear-filters").addEventListener("click", function (event) {
        event.preventDefault();
        filterForm.querySelector('input[name="q"]').value = "";
        filterForm.querySelectorAll("select").forEach(function (select) {
            select.selectedIndex = 0;
        });
        refreshList();
    });

    /* ---------- Editing inside the list ---------- */

    async function openEditor(link) {
        const item = link.closest(".task-item");
        try {
            const response = await fetch(link.href, { headers: FETCH });
            const data = await response.json();
            originals.set(item, item.innerHTML);
            item.innerHTML = data.html;
            item.classList.add("is-editing");
            item.querySelector("input, textarea").focus();
        } catch (error) {
            window.location.href = link.href; // fall back to the edit page
        }
    }

    function closeEditor(item) {
        item.innerHTML = originals.get(item);
        item.classList.remove("is-editing");
    }

    async function saveEdit(form) {
        const item = form.closest(".task-item");
        const response = await fetch(form.action, { method: "POST", headers: FETCH, body: new FormData(form) });
        const data = await response.json();
        if (data.ok) {
            item.outerHTML = data.html; // the saved task, back to normal
        } else {
            item.innerHTML = data.html; // the form again, with the error messages
        }
    }

    /* ---------- Complete / not completed ---------- */

    async function toggleComplete(form) {
        const item = form.closest(".task-item");
        const response = await fetch(form.action, { method: "POST", headers: FETCH, body: new FormData(form) });
        const data = await response.json();
        if (!data.ok) {
            return;
        }
        item.outerHTML = data.html;
        Object.keys(data.counts).forEach(function (key) {
            document.querySelector('[data-count="' + key + '"]').textContent = data.counts[key];
        });
    }

    /* ---------- One listener for every task (event delegation) ---------- */

    results.addEventListener("click", function (event) {
        const editLink = event.target.closest(".task-edit");
        if (editLink) {
            event.preventDefault();
            openEditor(editLink);
            return;
        }
        const cancel = event.target.closest(".task-edit-cancel");
        if (cancel) {
            closeEditor(cancel.closest(".task-item"));
        }
    });

    results.addEventListener("submit", function (event) {
        const form = event.target;
        if (form.matches(".task-edit-form")) {
            event.preventDefault();
            saveEdit(form).catch(function () {
                window.location.href = form.action; // fall back to the edit page
            });
        } else if (form.matches(".task-toggle")) {
            event.preventDefault();
            toggleComplete(form).catch(function () {
                form.submit();
            });
        }
    });
})();
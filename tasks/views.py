from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.roles import staff_required

from .forms import TaskFilterForm, TaskForm
from .models import Task


def own_task(request, pk):
    """The logged-in user's task with this id. Someone else's task gives "404 Not found",
    so nobody can open, change or delete another person's tasks."""
    return get_object_or_404(Task, pk=pk, owner=request.user)


def is_fetch(request):
    """True when tasks.js sent the request with fetch (it adds this header)."""
    return request.headers.get("X-Requested-With") == "fetch"


def back_to(request):
    """Where to go after an action: the page in ?next= if it's on this site, otherwise the task list."""
    next_url = request.POST.get("next")
    is_safe = url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    )
    return next_url if next_url and is_safe else "tasks:list"


def task_counts(user):
    """The summary counters: total, completed and pending (everything not completed)."""
    counts = user.tasks.aggregate(
        total=Count("id"),
        completed=Count("id", filter=Q(status=Task.Status.COMPLETED)),
    )
    counts["pending"] = counts["total"] - counts["completed"]
    return counts


def item_html(request, task):
    """One task in the list, as HTML, for tasks.js to put on the page."""
    return render_to_string("tasks/partials/task_item.html", {"task": task}, request=request)


@staff_required
def task_list(request):
    """The midterm Tasks page: summary counters, search, filters and sorting,
    and the form to add a task (which posts back to this page).
    When tasks.js asks with fetch, only the filtered list is sent back."""
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.owner = request.user
            task.save()
            messages.success(request, f'Task "{task.title}" added.')
            return redirect("tasks:list")
    else:
        form = TaskForm()

    filter_form = TaskFilterForm(request.GET)
    context = {
        "form": form,
        "filter_form": filter_form,
        "tasks": filter_form.apply(request.user.tasks.all()),
        "counts": task_counts(request.user),
    }
    if is_fetch(request):
        return render(request, "tasks/partials/task_results.html", context)
    return render(request, "tasks/task_list.html", context)

@staff_required
def task_board(request):
    """The Kanban board: one column per status. Cards are moved by dragging (board.js)
    or with each card's "Move to" dropdown, both saved through task_move."""
    tasks = request.user.tasks.all()
    columns = [
        {"status": value, "label": label, "tasks": [task for task in tasks if task.status == value]}
        for value, label in Task.Status.choices
    ]
    return render(
        request, "tasks/task_board.html", {"columns": columns, "statuses": Task.Status.choices}
    )

@staff_required
def task_update(request, pk):
    """Edits one of the user's tasks. With fetch, the edit form opens inside the task
    in the list (JSON with the form's HTML); without JavaScript it's a separate page."""
    task = own_task(request, pk)
    # A prefix per task keeps the field ids unique while several tasks are open for editing
    prefix = f"edit-{task.pk}" if is_fetch(request) else None
    form = TaskForm(request.POST or None, instance=task, prefix=prefix)

    if request.method == "POST" and form.is_valid():
        form.save()
        if is_fetch(request):
            return JsonResponse({"ok": True, "html": item_html(request, task)})
        messages.success(request, f'Task "{task.title}" saved.')
        return redirect("tasks:list")

    if is_fetch(request):
        html = render_to_string(
            "tasks/partials/task_edit_form.html", {"task": task, "form": form}, request=request
        )
        return JsonResponse({"ok": False, "html": html})
    return render(request, "tasks/task_form.html", {"form": form})


@staff_required
def task_delete(request, pk):
    """Asks for confirmation (GET), then deletes the task (POST)."""
    task = own_task(request, pk)
    if request.method == "POST":
        task.delete()
        messages.success(request, f'Task "{task.title}" deleted.')
        return redirect("tasks:list")
    return render(request, "tasks/task_confirm_delete.html", {"task": task})


@staff_required
@require_POST
def task_move(request, pk):
    """Changes a task's status. Used by the complete buttons on the list and by dragging
    a card to another column on the Kanban board. With fetch it answers with JSON."""
    task = own_task(request, pk)
    status = request.POST.get("status")

    if status not in Task.Status.values:
        if is_fetch(request):
            return JsonResponse({"ok": False, "message": "That column doesn't exist."}, status=400)
        messages.error(request, "That status doesn't exist.")
        return redirect(back_to(request))

    task.status = status
    task.save(update_fields=["status", "updated_at"])
    if is_fetch(request):
        return JsonResponse(
            {"ok": True, "html": item_html(request, task), "counts": task_counts(request.user)}
        )
    return redirect(back_to(request))
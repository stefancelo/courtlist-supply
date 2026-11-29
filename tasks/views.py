from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.roles import staff_required

from .forms import TaskFilterForm, TaskForm
from .models import Task


def own_task(request, pk):
    """The logged-in user's task with this id. Someone else's task gives "404 Not found",
    so nobody can open, change or delete another person's tasks."""
    return get_object_or_404(Task, pk=pk, owner=request.user)


def back_to(request):
    """Where to go after an action: the page in ?next= if it's on this site, otherwise the task list."""
    next_url = request.POST.get("next")
    is_safe = url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    )
    return next_url if next_url and is_safe else "tasks:list"


@staff_required
def task_list(request):
    """The midterm Tasks page: summary counters, search, filters and sorting,
    and the form to add a task (which posts back to this page)."""
    tasks = request.user.tasks.all()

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
    counts = tasks.aggregate(
        total=Count("id"),
        completed=Count("id", filter=Q(status=Task.Status.COMPLETED)),
    )
    counts["pending"] = counts["total"] - counts["completed"]

    return render(
        request,
        "tasks/task_list.html",
        {
            "form": form,
            "filter_form": filter_form,
            "tasks": filter_form.apply(tasks),
            "counts": counts,
        },
    )


@staff_required
def task_update(request, pk):
    """Edits one of the user's tasks."""
    task = own_task(request, pk)
    form = TaskForm(request.POST or None, instance=task)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f'Task "{task.title}" saved.')
        return redirect("tasks:list")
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
    """Changes a task's status. Used by the complete buttons on the list (a normal form)
    and by dragging a card to another column on the Kanban board (with fetch)."""
    task = own_task(request, pk)
    status = request.POST.get("status")
    is_fetch = request.headers.get("X-Requested-With") == "fetch"

    if status not in Task.Status.values:
        if is_fetch:
            return JsonResponse({"ok": False, "message": "That column doesn't exist."}, status=400)
        messages.error(request, "That status doesn't exist.")
        return redirect(back_to(request))

    task.status = status
    task.save(update_fields=["status", "updated_at"])
    if is_fetch:
        return JsonResponse({"ok": True})
    return redirect(back_to(request))
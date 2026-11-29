from django import forms
from django.db.models import Q
from django.utils import timezone

from core.forms import BootstrapFormMixin

from .models import Task


class TaskForm(BootstrapFormMixin, forms.ModelForm):
    """Add and edit form for a task, with the midterm's rules: a name of at least
    3 characters, a description, and a due date that isn't in the past
    (an overdue task being edited may keep its original date)."""

    class Meta:
        model = Task
        fields = ["title", "description", "due_date", "priority"]
        labels = {"title": "Task name", "due_date": "Due date"}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "due_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }
        error_messages = {"description": {"required": "Description is required."}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The browser's date picker starts at today, or at an overdue task's own date
        today = timezone.localdate()
        earliest = min(today, self.instance.due_date) if self.instance.pk else today
        self.fields["due_date"].widget.attrs["min"] = earliest.isoformat()

    def clean_title(self):
        title = self.cleaned_data["title"]
        if len(title) < 3:
            raise forms.ValidationError("Task name must be at least 3 characters.")
        return title

    def clean_due_date(self):
        due_date = self.cleaned_data["due_date"]
        keeps_original = self.instance.pk and due_date == self.instance.due_date
        if due_date < timezone.localdate() and not keeps_original:
            raise forms.ValidationError("Due date cannot be in the past.")
        return due_date


class TaskFilterForm(BootstrapFormMixin, forms.Form):
    """Search, filters and sorting above the task list (sent in the address, like the shop's filters)."""

    SORTS = {
        "due-asc": ["due_date", "title"],
        "due-desc": ["-due_date", "title"],
        "name-asc": ["title"],
        "name-desc": ["-title"],
    }

    q = forms.CharField(required=False, label="Search")
    status = forms.ChoiceField(
        required=False,
        choices=[("all", "All tasks"), ("pending", "Pending"), ("completed", "Completed")],
    )
    priority = forms.ChoiceField(
        required=False, choices=[("all", "All priorities")] + Task.Priority.choices
    )
    sort = forms.ChoiceField(
        required=False,
        label="Sort by",
        choices=[
            ("due-asc", "Due date, soonest first"),
            ("due-desc", "Due date, latest first"),
            ("name-asc", "Name, A to Z"),
            ("name-desc", "Name, Z to A"),
        ],
    )

    def __init__(self, *args, **kwargs):
        # "filter-" ids, so they don't clash with the add form's fields (both have "priority")
        kwargs.setdefault("auto_id", "filter-%s")
        super().__init__(*args, **kwargs)
        self.fields["q"].widget.attrs["placeholder"] = "Name or description"

    def apply(self, tasks):
        """Returns the tasks that match the search and filters, in the chosen order."""
        if not self.is_valid():
            return tasks
        data = self.cleaned_data
        if data["q"]:
            tasks = tasks.filter(Q(title__icontains=data["q"]) | Q(description__icontains=data["q"]))
        if data["status"] == "pending":
            tasks = tasks.exclude(status=Task.Status.COMPLETED)
        elif data["status"] == "completed":
            tasks = tasks.filter(status=Task.Status.COMPLETED)
        if data["priority"] in Task.Priority.values:
            tasks = tasks.filter(priority=data["priority"])
        return tasks.order_by(*self.SORTS.get(data["sort"], self.SORTS["due-asc"]))
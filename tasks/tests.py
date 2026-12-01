from datetime import timedelta
from io import StringIO

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from accounts.roles import STAFF_GROUP

from .models import Task

FETCH = {"X-Requested-With": "fetch"}


class TaskTests(TestCase):
    """Checks that tasks are staff-only and private, and the midterm's form rules."""

    @classmethod
    def setUpTestData(cls):
        group = Group.objects.create(name=STAFF_GROUP)
        cls.staff = User.objects.create_user(username="staff", password="Test-pass-2026")
        cls.other = User.objects.create_user(username="other", password="Test-pass-2026")
        cls.fan = User.objects.create_user(username="fan", password="Test-pass-2026")
        cls.staff.groups.add(group)
        cls.other.groups.add(group)
        cls.today = timezone.localdate()
        cls.task = Task.objects.create(
            owner=cls.staff, title="Tape the court", description="Media zone lines", due_date=cls.today
        )

    def setUp(self):
        self.client.force_login(self.staff)

    def add(self, **changes):
        data = {"title": "Check shot clocks", "description": "Both baskets", "due_date": self.today, "priority": "high"}
        data.update(changes)
        return self.client.post(reverse("tasks:list"), data)

    def test_fans_cannot_open_tasks(self):
        self.client.force_login(self.fan)
        self.assertEqual(self.client.get(reverse("tasks:list")).status_code, 403)

    def test_staff_can_add_a_task(self):
        self.assertRedirects(self.add(), reverse("tasks:list"))
        self.assertEqual(self.staff.tasks.count(), 2)

    def test_form_rules_from_the_midterm(self):
        yesterday = self.today - timedelta(days=1)
        for changes in ({"title": "ab"}, {"description": "   "}, {"due_date": yesterday}):
            self.assertEqual(self.add(**changes).status_code, 200)  # page shown again with errors
        self.assertEqual(Task.objects.count(), 1)

    def test_overdue_task_keeps_its_date_when_edited(self):
        last_week = self.today - timedelta(days=7)
        Task.objects.filter(pk=self.task.pk).update(due_date=last_week)
        data = {"title": "Tape the court again", "description": "x", "due_date": last_week, "priority": "low"}
        self.client.post(reverse("tasks:update", args=[self.task.pk]), data)
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Tape the court again")

    def test_other_staff_cannot_touch_my_task(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("tasks:update", args=[self.task.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:delete", args=[self.task.pk])).status_code, 404)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_moving_a_card_with_fetch(self):
        url = reverse("tasks:move", args=[self.task.pk])
        response = self.client.post(url, {"status": "in-progress"}, headers=FETCH)
        self.assertTrue(response.json()["ok"])
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.IN_PROGRESS)

        response = self.client.post(url, {"status": "nowhere"}, headers=FETCH)
        self.assertEqual(response.status_code, 400)

    def test_search_and_filters(self):
        Task.objects.create(owner=self.staff, title="Order towels", description="x", due_date=self.today, status="completed")
        response = self.client.get(reverse("tasks:list"), {"q": "towel", "status": "completed"})
        self.assertEqual([task.title for task in response.context["tasks"]], ["Order towels"])
        self.assertEqual(response.context["counts"], {"total": 2, "completed": 1, "pending": 1})


    def test_editing_inside_the_list_with_fetch(self):
        url = reverse("tasks:update", args=[self.task.pk])
        prefix = f"edit-{self.task.pk}-"
        self.assertIn("Editing task", self.client.get(url, headers=FETCH).json()["html"])

        bad = {prefix + "title": "ab", prefix + "description": "x", prefix + "due_date": self.today, prefix + "priority": "low"}
        response = self.client.post(url, bad, headers=FETCH).json()
        self.assertFalse(response["ok"])
        self.assertIn("at least 3 characters", response["html"])

        good = dict(bad, **{prefix + "title": "Tape the three-point line"})
        self.assertTrue(self.client.post(url, good, headers=FETCH).json()["ok"])
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Tape the three-point line")

    def test_filters_with_fetch_send_only_the_list(self):
        response = self.client.get(reverse("tasks:list"), {"q": "tape"}, headers=FETCH)
        self.assertContains(response, "Tape the court")
        self.assertNotContains(response, "Add a task")

    def test_board_puts_tasks_in_their_columns(self):
        Task.objects.create(owner=self.staff, title="Order towels", description="x", due_date=self.today, status="in-progress")
        Task.objects.create(owner=self.other, title="Not mine", description="x", due_date=self.today)
        response = self.client.get(reverse("tasks:board"))
        columns = {column["status"]: [task.title for task in column["tasks"]] for column in response.context["columns"]}
        self.assertEqual(columns, {"todo": ["Tape the court"], "in-progress": ["Order towels"], "completed": []})

    def test_seed_tasks_can_run_twice_without_doubling(self):
        demo = User.objects.create_user(username="demo_staff", password="Test-pass-2026")
        call_command("seed_tasks", stdout=StringIO())
        call_command("seed_tasks", stdout=StringIO())
        self.assertEqual(demo.tasks.count(), 10)
        self.assertEqual(demo.tasks.filter(status="completed").count(), 2)

    def test_dashboard_shows_task_summary_to_staff(self):
        Task.objects.create(owner=self.staff, title="Old job", description="x", due_date=self.today - timedelta(days=3))
        response = self.client.get(reverse("accounts:dashboard"))
        self.assertEqual(response.context["task_stats"], {"pending": 2, "due_today": 1, "overdue": 1})
        self.assertContains(response, "Open the board")
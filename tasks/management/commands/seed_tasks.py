"""seed_tasks: gives demo_staff and demo_admin a realistic set of game-day tasks,
spread over the three Kanban columns, so the Tasks pages aren't empty in the demo.

Usage:  python manage.py seed_tasks      (after seed_users)

Due dates are counted from today, so the list always has tasks due today, soon and
one overdue. Running it again first deletes these two accounts' tasks, then adds the set again.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from tasks.models import Task

DEMO_OWNERS = ["demo_staff", "demo_admin"]

# (title, description, due in how many days from today, priority, status)
DEMO_TASKS = [
    ("Tape the media zone", "Lay 3M floor tape for the TV camera positions before the arena opens.", 0, "high", "todo"),
    ("Test both shot clocks", "Check the shot clocks, the game clock controller and the horn with the table officials.", 0, "high", "in-progress"),
    ("Brief the floor crew", "Timeout mop routes and who covers which end of the court.", 0, "medium", "completed"),
    ("Restock bench towels", "Two packs of floor towels and ten bench towels for each team bench.", 1, "medium", "todo"),
    ("Check the sideline first aid kit", "Replace used tape and cold packs, and make sure the kit is at the medical table.", 1, "high", "todo"),
    ("Hand out staff polos", "Give the new polos to the floor crew and check everyone has the right size.", 2, "low", "in-progress"),
    ("Order Size 7 game balls", "Six new game balls are needed before the next home game.", 3, "medium", "todo"),
    ("Replace whistle lanyards", "Swap the worn lanyards for new breakaway ones.", 5, "low", "todo"),
    ("Send the scorer's table seating plan", "Email the seating plan to the officials and the media team.", -2, "medium", "todo"),
    ("Charge the massage guns", "Charge the physio's massage guns before warm-ups.", -1, "low", "completed"),
]


class Command(BaseCommand):
    help = "Creates demo game-day tasks for demo_staff and demo_admin."

    @transaction.atomic
    def handle(self, *args, **options):
        owners = list(User.objects.filter(username__in=DEMO_OWNERS))
        if not owners:
            raise CommandError("Run seed_users first: the demo accounts don't exist.")

        today = timezone.localdate()
        Task.objects.filter(owner__in=owners).delete()
        Task.objects.bulk_create(
            [
                Task(
                    owner=owner,
                    title=title,
                    description=description,
                    due_date=today + timedelta(days=days),
                    priority=priority,
                    status=status,
                )
                for owner in owners
                for title, description, days, priority, status in DEMO_TASKS
            ]
        )

        names = ", ".join(owner.username for owner in owners)
        self.stdout.write(self.style.SUCCESS(f"{len(DEMO_TASKS)} demo tasks each for {names}."))
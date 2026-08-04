from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

User = get_user_model()


class Command(BaseCommand):
    help = "Create an admin-role user who can view every driver's trips and logs in the admin panel."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--email", required=True)
        parser.add_argument("--password", required=True)
        parser.add_argument("--first-name", default="")
        parser.add_argument("--last-name", default="")
        parser.add_argument(
            "--if-not-exists",
            action="store_true",
            help="Silently do nothing instead of erroring if the username already exists. "
            "Safe to run on every deploy/startup (e.g. free-tier Render with no Shell access).",
        )

    def handle(self, *args, **options):
        username = options["username"]
        existing = User.objects.filter(username=username).first()

        if existing:
            if not options["if_not_exists"]:
                raise CommandError(f"A user named '{username}' already exists.")
            # Self-healing upsert: keep this admin's credentials in sync with
            # the env vars on every boot, instead of leaving it permanently
            # stuck with whatever password it happened to get the first
            # time it was created (which caused real login confusion).
            existing.email = options["email"]
            existing.first_name = options["first_name"]
            existing.last_name = options["last_name"]
            existing.role = User.Role.ADMIN
            existing.is_staff = True
            existing.set_password(options["password"])
            existing.save()
            self.stdout.write(f"Admin account '{username}' already existed — synced role/password.")
            return

        user = User(
            username=username,
            email=options["email"],
            first_name=options["first_name"],
            last_name=options["last_name"],
            role=User.Role.ADMIN,
            is_staff=True,  # also lets them use /admin/ (Django admin) if needed
        )
        user.set_password(options["password"])
        user.save()

        self.stdout.write(self.style.SUCCESS(f"Admin account '{username}' created."))

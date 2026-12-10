from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _create_cache_table(sender, **kwargs):
    from django.core.management import call_command

    call_command("createcachetable", database=kwargs.get("using", "default"), verbosity=0)


class CoreConfig(AppConfig):
    name = "apps.core"
    label = "core"

    def ready(self):
        # Rate limits live in the cache. A database cache is shared by every Gunicorn worker,
        # so a limit of 10 sign-in attempts a minute really means 10, not 10 per worker.
        post_migrate.connect(_create_cache_table, sender=self, dispatch_uid="core-cache-table")

import os

from django.apps import AppConfig

# Absolute path to this package's templates directory.
_TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), 'templates')


class FeinCMSSkynetScannerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'feincms_skynetaccessibility_scanner'
    verbose_name = 'SkynetAccessibility Scanner'

    def ready(self):
        """
        Fires on every Django/FeinCMS startup.

        1. Injects this package's templates directory into every configured
           Django template engine so the admin dashboard template is always
           found, even when APP_DIRS is False or the package is installed in
           editable (-e) mode on Windows.
        2. Creates the default singleton settings row via post_migrate signal.
        """
        self._register_templates()

        from django.db.models.signals import post_migrate
        post_migrate.connect(_create_default_settings, sender=self)

    @staticmethod
    def _register_templates():
        """
        Append this package's templates/ dir to every configured engine's
        DIRS list if it is not already present.  This is the standard
        pattern used by third-party Django apps that need guaranteed template
        discovery regardless of the host project's TEMPLATES settings.
        """
        from django.template import engines
        from django.template.backends.django import DjangoTemplates

        for engine in engines.all():
            if not isinstance(engine, DjangoTemplates):
                continue
            dirs = engine.engine.dirs
            if _TEMPLATES_DIR not in dirs:
                # engine.engine.dirs is a list; append in-place.
                engine.engine.dirs = list(dirs) + [_TEMPLATES_DIR]


def _create_default_settings(sender, **kwargs):
    """
    Creates the default FeinCMSSkynetScannerSettings row after migrations
    if none exists.
    """
    try:
        from .models import FeinCMSSkynetScannerSettings
        if not FeinCMSSkynetScannerSettings.objects.exists():
            FeinCMSSkynetScannerSettings.objects.create()
            print('[FeinCMSSkynetScanner] Default settings record created.')
    except Exception as e:
        print(f'[FeinCMSSkynetScanner] Could not create default settings: {e}')
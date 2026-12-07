from django.conf import settings
from django.contrib.sites.models import Site
from django.core.management import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.core.validators import DomainNameValidator


class Command(BaseCommand):
    help = 'Set the classroom Django Site to the configured public hostname.'

    def handle(self, **options):
        if settings.SETTINGS_MODULE != 'config.settings.classroom':
            raise CommandError('This command requires the classroom Django settings.')
        host = settings.ALLOWED_HOSTS[0]
        try:
            DomainNameValidator(accept_idna=False)(host)
        except ValidationError:
            raise CommandError('CLASSROOM_PUBLIC_HOST must be a full hostname without a scheme or port.') from None
        if Site.objects.exclude(pk=settings.SITE_ID).filter(domain__iexact=host).exists():
            raise CommandError('The public hostname is already assigned to a different Django Site.')
        if not Site.objects.filter(pk=settings.SITE_ID).update(domain=host):
            raise CommandError('The configured Django Site is missing.')
        Site.objects.clear_cache()

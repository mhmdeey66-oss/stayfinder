from django.core.management.base import BaseCommand
from properties.models import Property

class Command(BaseCommand):
    help = 'Automatically update property availability after contracts end'

    def handle(self, *args, **options):
        self.stdout.write('Updating property availabilities...')
        updated_count = Property.update_all_availabilities()
        self.stdout.write(self.style.SUCCESS(f'Successfully updated {updated_count} properties.'))

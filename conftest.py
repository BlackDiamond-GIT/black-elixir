"""pytest configuration for the black-elixir project.

Set DJANGO_SETTINGS_MODULE before pytest loads; individual tests that need
a full Django app stack use @pytest.mark.django_db.
"""
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'black_elixir.settings')

"""Opletalova number back to +420 797 669 633 (Martin's decision 2026-12-14).

The switch to +420 776 599 705 earlier that day was stopped: the site keeps
the original Opletalova number. The previous migration already ran on the
live database, so this forward migration writes the original number back.

The new number in any notation (``+420 776 599 705``, ``+420776599705``,
``420776599705``, ``776-599-705``, ``&nbsp;`` spacing, ``tel:``/``wa.me/``/
``phone=`` links) becomes the original one in the same notation, in exactly
the fields the previous migration rewrote. Only the nine national digits
change. Customer data, logs and media records are left alone, as before.

Idempotent; forward-only (backwards is a no-op).
"""
from __future__ import annotations

import re

from django.db import migrations

_SEP = r'(?:[   .\-]|&nbsp;|&#160;)'
_OLD_RE = re.compile(
    rf'(?:(?<=420)|(?<!\d))776(?P<s1>{_SEP}?)599(?P<s2>{_SEP}?)705(?!\d)'
)

LANGS = ('cs', 'en', 'ru')

TARGETS = (
    ('booking', 'WhatsAppTemplate', [f'template_{l}' for l in LANGS]),
    ('blog', 'Post', [f'{f}_{l}' for f in ('title', 'excerpt', 'content') for l in LANGS] + ['image_alt']),
    ('masseurs', 'Masseuse', [f'{f}_{l}' for f in ('bio', 'spec') for l in LANGS]
     + ['photo_alt', 'meta_title', 'meta_description']),
    ('services', 'MassageType', [f'{f}_{l}' for f in ('name', 'description') for l in LANGS]
     + ['meta_title', 'meta_description', 'image_alt']),
    ('schedule', 'WorkLocation', [f'{f}_{l}' for f in ('name', 'address') for l in LANGS]),
)


def _swap(text):
    return _OLD_RE.sub(lambda m: f"797{m['s1']}669{m['s2']}633", text)


def forward(apps, schema_editor):
    total = 0
    for app_label, model_name, fields in TARGETS:
        Model = apps.get_model(app_label, model_name)
        changed = 0
        for row in Model.objects.all().iterator():
            changes = {}
            for field in fields:
                old = getattr(row, field) or ''
                new = _swap(old)
                if new != old:
                    changes[field] = new
            if changes:
                Model.objects.filter(pk=row.pk).update(**changes)
                changed += 1
        if changed:
            total += changed
            print(f'  {app_label}.{model_name}: number 797 669 633 written back in {changed} row(s).')
    print(f'  [booking.0006] original Opletalova number written back in {total} row(s).')


class Migration(migrations.Migration):
    dependencies = [
        ('booking', '0005_cislo_776_599_705_data'),
        ('blog', '0002_unpublish_health_post'),
        ('masseurs', '0005_deactivate_masseuses'),
        ('services', '0005_replace_with_tantraclub_services'),
        ('schedule', '0002_work_location_and_shift'),
    ]

    operations = [
        migrations.RunPython(forward, migrations.RunPython.noop, elidable=False),
    ]

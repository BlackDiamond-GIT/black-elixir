"""Data migration 2026-12-14: new Opletalova number +420 776 599 705.

Owner's decision of 14 Dec 2026: the old Opletalova number +420 797 669 633
was misused and must not stay on the website in any notation. The new number
+420 776 599 705 is used for phone and WhatsApp.

Stored copy: the old number in any notation (``+420 797 669 633``,
``+420797669633``, ``420797669633``, ``797-669-633``, ``&nbsp;`` spacing,
``tel:``/``wa.me/``/``phone=`` links) becomes the new one in the same notation.
Only the nine national digits change, so the rewrite is length-neutral and a
CharField's max_length cannot be exceeded. Other numbers are left alone.

The numbers are frozen here (not imported from phone_constants), so the
migration keeps doing what it did when it ran.

Models and fields — the copy of migrations 0003/0004 plus work locations:
 - booking.WhatsAppTemplate — template_cs/en/ru
 - blog.Post                — title_*, excerpt_*, content_*, image_alt
 - masseurs.Masseuse        — bio_*, spec_*, photo_alt, meta_title, meta_description
 - services.MassageType     — name_*, description_*, meta_title, meta_description, image_alt
 - schedule.WorkLocation    — name_*, address_*

Customer data and logs (booking.Reservation, booking.BookingClick) and media
records are left alone, as are identifier/URL/slug/e-mail/hash/path/icon columns.
Idempotent; forward-only (backwards is a no-op).
"""
from __future__ import annotations

import re

from django.db import migrations

_SEP = r'(?:[   .\-]|&nbsp;|&#160;)'
_OLD_RE = re.compile(
    rf'(?:(?<=420)|(?<!\d))797(?P<s1>{_SEP}?)669(?P<s2>{_SEP}?)633(?!\d)'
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
    return _OLD_RE.sub(lambda m: f"776{m['s1']}599{m['s2']}705", text)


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
            print(f'  {app_label}.{model_name}: number 776 599 705 written in {changed} row(s).')
    print(f'  [booking.0005] old Opletalova number replaced in {total} row(s).')


class Migration(migrations.Migration):
    dependencies = [
        ('booking', '0004_opletalova_only_data'),
        ('blog', '0002_unpublish_health_post'),
        ('masseurs', '0005_deactivate_masseuses'),
        ('services', '0005_replace_with_tantraclub_services'),
        ('schedule', '0002_work_location_and_shift'),
    ]

    operations = [
        migrations.RunPython(forward, migrations.RunPython.noop, elidable=False),
    ]

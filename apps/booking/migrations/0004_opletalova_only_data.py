"""Data migration 2026-12-12: retire Soukenická, keep only Opletalova.

Owner's decision of 12 Dec 2026: the website shows only Opletalova
+420 797 669 633. Any remaining reference to 778 622 334 (Soukenická) in
stored copy is rewritten: the number is replaced by 797 669 633 in the same
notation. tel:/WhatsApp links to 778 are rewritten to 797. Bare occurrences
of 778 622 334 are replaced by 797 669 633.

The rewrite uses phone_scrub.scrub_phones (whitelist mode): since the new
ALLOWED_NATIONALS contains only 797669633, any 778 hit is replaced by
FIRST_NATIONAL (797669633) in the same notation. That is exactly what we want.

A CharField has a length limit; the rewrite is length-neutral (same number of
digits, same notation), so max_length cannot be exceeded.

Models and fields — same as migration 0003:
 - booking.WhatsAppTemplate — template_cs/en/ru
 - blog.Post                — title_*, excerpt_*, content_*, image_alt
 - masseurs.Masseuse        — bio_*, spec_*, photo_alt, meta_title, meta_description
 - services.MassageType     — name_*, description_*, meta_title, meta_description, image_alt

Booking.Reservation.client_phone and message are customer data: left alone.
Idempotent; forward-only (backwards is a no-op).
"""
from __future__ import annotations

from django.db import migrations

from apps.core.phone_constants import ALLOWED_NATIONALS, FIRST_NATIONAL
from apps.core.phone_scrub import scrub_phones

LANGS = ('cs', 'en', 'ru')

TARGETS = (
    ('booking', 'WhatsAppTemplate', [f'template_{l}' for l in LANGS]),
    ('blog', 'Post', [f'{f}_{l}' for f in ('title', 'excerpt', 'content') for l in LANGS] + ['image_alt']),
    ('masseurs', 'Masseuse', [f'{f}_{l}' for f in ('bio', 'spec') for l in LANGS]
     + ['photo_alt', 'meta_title', 'meta_description']),
    ('services', 'MassageType', [f'{f}_{l}' for f in ('name', 'description') for l in LANGS]
     + ['meta_title', 'meta_description', 'image_alt']),
)


def forward(apps, schema_editor):
    for app_label, model_name, fields in TARGETS:
        Model = apps.get_model(app_label, model_name)
        changed = 0
        for row in Model.objects.all().iterator():
            dirty = []
            for field in fields:
                old = getattr(row, field) or ''
                new = scrub_phones(old, allowed=ALLOWED_NATIONALS, fallback=FIRST_NATIONAL)
                if new != old:
                    setattr(row, field, new)
                    dirty.append(field)
            if dirty:
                row.save(update_fields=dirty)
                changed += 1
        if changed:
            print(f'  {app_label}.{model_name}: Soukenická number rewritten in {changed} row(s).')


class Migration(migrations.Migration):
    dependencies = [
        ('booking', '0003_sanitize_phone_numbers'),
    ]

    operations = [
        migrations.RunPython(forward, migrations.RunPython.noop, elidable=False),
    ]

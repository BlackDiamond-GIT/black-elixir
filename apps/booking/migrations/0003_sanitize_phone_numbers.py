"""Data migration 2026-12-08: stored copy may name only the two studio numbers.

Owner's decision of 8 Dec 2026: the website shows only Soukenická
+420 778 622 334 and Opletalova +420 797 669 633. Any other Czech number in
stored copy is rewritten with ``phone_scrub.rewrite_content`` (a whitelist: a
tel:/WhatsApp link to a foreign number becomes one link per studio, a bare
foreign number becomes both numbers with their street names).

A CharField has a length limit, and the "both numbers" text is longer than one
number; where the rewritten text would not fit, the foreign number is replaced
by the first studio number in the same notation instead (same length).

Models and fields:
 - booking.WhatsAppTemplate — template_cs/en/ru
 - blog.Post                — title_*, excerpt_*, content_*, image_alt
 - masseurs.Masseuse        — bio_*, spec_*, photo_alt, meta_title, meta_description
 - services.MassageType     — name_*, description_*, meta_title, meta_description, image_alt

Booking.Reservation.client_phone and message are customer data, not site copy:
left alone. Idempotent; forward-only (backwards is a no-op).
"""
from __future__ import annotations

from django.db import migrations

from apps.core.phone_constants import ALLOWED_NATIONALS, FIRST_NATIONAL, STUDIOS
from apps.core.phone_scrub import rewrite_content, scrub_phones

LANGS = ('cs', 'en', 'ru')

TARGETS = (
    ('booking', 'WhatsAppTemplate', [f'template_{l}' for l in LANGS]),
    ('blog', 'Post', [f'{f}_{l}' for f in ('title', 'excerpt', 'content') for l in LANGS] + ['image_alt']),
    ('masseurs', 'Masseuse', [f'{f}_{l}' for f in ('bio', 'spec') for l in LANGS]
     + ['photo_alt', 'meta_title', 'meta_description']),
    ('services', 'MassageType', [f'{f}_{l}' for f in ('name', 'description') for l in LANGS]
     + ['meta_title', 'meta_description', 'image_alt']),
)


def clean_value(value: str, max_length: int | None) -> str:
    new = rewrite_content(value, studios=STUDIOS)
    if max_length is not None and len(new) > max_length:
        new = scrub_phones(value, allowed=ALLOWED_NATIONALS, fallback=FIRST_NATIONAL)
    return new


def forward(apps, schema_editor):
    for app_label, model_name, fields in TARGETS:
        Model = apps.get_model(app_label, model_name)
        limits = {f: Model._meta.get_field(f).max_length for f in fields}
        changed = 0
        for row in Model.objects.all().iterator():
            dirty = []
            for field in fields:
                old = getattr(row, field) or ''
                new = clean_value(old, limits[field])
                if new != old:
                    setattr(row, field, new)
                    dirty.append(field)
            if dirty:
                row.save(update_fields=dirty)
                changed += 1
        if changed:
            print(f'  {app_label}.{model_name}: phone numbers rewritten in {changed} row(s).')


class Migration(migrations.Migration):
    dependencies = [
        ('booking', '0002_bookingclick_whatsapptemplate'),
        ('blog', '0002_unpublish_health_post'),
        ('masseurs', '0005_deactivate_masseuses'),
        ('services', '0005_replace_with_tantraclub_services'),
    ]

    operations = [
        migrations.RunPython(forward, migrations.RunPython.noop, elidable=False),
    ]

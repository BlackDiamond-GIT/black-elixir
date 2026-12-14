"""Migration booking.0005: +420 797 669 633 becomes +420 776 599 705 (2026-12-14)."""

from __future__ import annotations

from importlib import import_module

import pytest

mig = import_module('apps.booking.migrations.0005_cislo_776_599_705_data')


@pytest.mark.parametrize(
    ('old', 'new'),
    [
        ('+420 797 669 633', '+420 776 599 705'),
        ('+420797669633', '+420776599705'),
        ('00420797669633', '00420776599705'),
        ('797-669-633', '776-599-705'),
        ('797.669.633', '776.599.705'),
        ('+420&nbsp;797&nbsp;669&nbsp;633', '+420&nbsp;776&nbsp;599&nbsp;705'),
        ('+420 797 669 633', '+420 776 599 705'),
        ('tel:+420797669633', 'tel:+420776599705'),
        ('https://wa.me/420797669633?text=x', 'https://wa.me/420776599705?text=x'),
        (
            'https://api.whatsapp.com/send?phone=420797669633',
            'https://api.whatsapp.com/send?phone=420776599705',
        ),
    ],
)
def test_swap_keeps_the_notation(old, new):
    assert mig._swap(old) == new
    assert mig._swap(new) == new


@pytest.mark.parametrize(
    'text',
    ['+420 607 365 598', '+420 778 622 334', 'v1797669633', '7976696331', '1 797 669 6330'],
)
def test_swap_leaves_other_numbers_and_digit_runs(text):
    assert mig._swap(text) == text


def test_customer_data_and_logs_are_not_targets():
    targets = {(app, model) for app, model, _fields in mig.TARGETS}
    assert ('booking', 'Reservation') not in targets
    assert ('booking', 'BookingClick') not in targets
    for _app, _model, fields in mig.TARGETS:
        for field in fields:
            assert not any(
                part in field for part in ('url', 'slug', 'email', 'hash', 'path', 'icon')
            ), field


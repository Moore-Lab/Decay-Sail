#!/usr/bin/env python3
"""Offline checks of coast_series.plan_steps (no EPICS, no hardware): python3 lab_utils/test_coast_order.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coast_series import plan_steps  # noqa: E402


def dirs(steps):
    return ''.join('+' if s['dir'] > 0 else '-' for s in steps)


def check():
    # fixed = today's behaviour: alternate every coast, first dir first
    assert dirs(plan_steps(4, 1, 'fixed')) == '+-+-+-+-'
    assert dirs(plan_steps(4, -1, 'fixed')) == '-+-+-+-+'
    assert all(s['spin_type'] == 'reversal' for s in plan_steps(4, 1, 'fixed')[1:])
    # alt: + - - + + - - +; first pair + then -
    assert dirs(plan_steps(4, 1, 'alt')) == '+--++--+'
    assert dirs(plan_steps(4, -1, 'alt')) == '-++--++-'
    alt = plan_steps(8, 1, 'alt')
    # one reversal inside every pair, same direction across every pair boundary
    for k in range(8):
        a, b = alt[2 * k], alt[2 * k + 1]
        assert a['pair'] == b['pair'] == k + 1 and a['pos'] == 1 and b['pos'] == 2
        assert a['dir'] == -b['dir'] and b['spin_type'] == 'reversal'
        assert a['order'] == b['order'] == ('+-' if a['dir'] > 0 else '-+')
        if k > 0:
            assert a['dir'] == alt[2 * k - 1]['dir'] and a['spin_type'] == 'same'
    assert alt[0]['spin_type'] == 'first'
    # pair orders alternate
    assert [s['order'] for s in alt if s['pos'] == 1] == ['+-', '-+'] * 4
    # laser pattern off,on,on,off per pair x 2-pair order cycle: every (state, order) combination equally often
    pattern = ['off', 'on', 'on', 'off']
    combos = {}
    for s in alt:
        if s['pos'] == 1:
            key = (pattern[(s['pair'] - 1) % 4], s['order'])
            combos[key] = combos.get(key, 0) + 1
    assert combos == {('off', '+-'): 2, ('off', '-+'): 2, ('on', '+-'): 2, ('on', '-+'): 2}, combos
    # names and step numbers
    assert [s['name'] for s in alt[:3]] == ['O01', 'O02', 'O03'] and alt[-1]['i'] == 16
    print('test_coast_order: all checks passed')


if __name__ == '__main__':
    check()

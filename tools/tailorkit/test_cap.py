import unittest

import numpy as np

from tools.tailorkit import cap
from tools.armorkit import headgear


class CapTest(unittest.TestCase):
    def setUp(self):
        self.row = headgear.envelope('pmh0')
        self.v, self.f, self.roles, self.marks = cap.made(self.row)

    def test_the_cap_sinks_no_further_than_allowed_into_the_heads(self):
        self.assertEqual(cap.clears(self.v, self.f, self.roles, self.row), [])

    def test_the_bills_top_faces_up_and_its_underside_down(self):
        v, f, roles = self.v, self.f, self.roles
        normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        flat = np.abs(normal[:, 2]) > 0.5 * np.linalg.norm(normal, axis=1)
        self.assertTrue((normal[flat & (roles == cap.ROLES.index('bill')), 2] > 0).all())
        under = flat & (roles == cap.ROLES.index('under'))
        self.assertTrue(under.any() and (normal[under, 2] < 0).all())

    def test_a_troll_cap_is_drawn_in_by_its_neck_and_still_passes(self):
        row = headgear.envelope('pmg0')
        widest = cap.largest(np.array([[-0.1085, 0, 0], [0.1085, 0, 0]]), female=False)
        v, f, roles, marks = cap.made(row, widest)
        free = cap.made(row)[0]
        self.assertLess(np.ptp(v[:, 0]), 0.9 * np.ptp(free[:, 0]))
        self.assertLess(marks['drawn in'], 1.0)
        self.assertEqual(cap.clears(v, f, roles, row, marks['drawn in'], marks['pivot']), [])

    def test_it_has_a_crown_lining_bill_and_button(self):
        self.assertEqual(set(np.unique(self.roles)), set(range(len(cap.ROLES))))

    def test_the_bill_is_in_front_and_the_band_lower_behind(self):
        bill = np.unique(self.f[self.roles == cap.ROLES.index('bill')])
        crown = np.unique(self.f[self.roles == cap.ROLES.index('crown')])
        self.assertGreater(self.v[bill, 1].mean(), self.v[crown, 1].mean() + 0.05)
        self.assertGreater(self.v[bill, 2].min(), self.v[crown, 2].min() - 0.012)  # no flaps hanging below the crown
        ahead, behind = cap._band_z(np.array([np.pi / 2, 3 * np.pi / 2]), self.marks['chin'], self.marks['top'])
        self.assertGreater(ahead, behind)

    def test_its_faces_are_wound_out(self):
        crown = self.f[self.roles == cap.ROLES.index('crown')]
        normal = np.cross(self.v[crown[:, 1]] - self.v[crown[:, 0]], self.v[crown[:, 2]] - self.v[crown[:, 0]])
        middle = np.array([0.0, 0.0, self.v[crown].reshape(-1, 3)[:, 2].mean()])
        self.assertGreater((np.einsum('ij,ij->i', normal, self.v[crown].mean(axis=1) - middle) > 0).mean(), 0.95)


if __name__ == '__main__':
    unittest.main()

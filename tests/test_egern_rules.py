import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).resolve().parents[1] / 'scripts/build_egern_rules.py'
spec = importlib.util.spec_from_file_location('builder', path)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

def source(**kw):
    obj = {key: [] for key in b.KEYS}
    obj.update(kw)
    return obj

class BuildTests(unittest.TestCase):
    def test_domain_and_ip_coverage_preserves_other_types(self):
        inputs = {'a': source(domain_set=['a.example.com', 'other.com'], domain_suffix_set=['example.com', 'sub.example.com'], domain_keyword_set=['example'], ip_cidr_set=['10.0.0.0/8', '10.1.0.0/16'], no_resolve=True)}
        out, before, after = b.build(['a'], inputs)
        self.assertEqual(out['domain_set'], ['other.com'])
        self.assertEqual(out['domain_suffix_set'], ['example.com'])
        self.assertEqual(out['domain_keyword_set'], ['example'])
        self.assertEqual(out['ip_cidr_set'], ['10.0.0.0/8'])
        self.assertEqual((before, after), (7, 4))
        self.assertTrue(out['no_resolve'])

    def test_rejects_incompatible_ip_resolution(self):
        inputs = {'a': source(ip_cidr_set=['1.1.1.0/24'], no_resolve=True), 'b': source(ip_cidr_set=['2.2.2.0/24'])}
        with self.assertRaisesRegex(ValueError, 'no_resolve'):
            b.build(['a', 'b'], inputs)

if __name__ == '__main__': unittest.main()

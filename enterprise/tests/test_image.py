import unittest
from enterprise.image_analysis import components


class ImageTests(unittest.TestCase):
    def test_noise_filter_and_area(self):
        self.assertEqual(components([[255,255,0,255],[255,255,0,0]],min_area=3),[4])
    def test_diagonal_is_separate_in_four_connectivity(self):
        self.assertEqual(components([[255,0],[0,255]],min_area=1),[1,1])
    def test_threshold_changes_result(self):
        self.assertEqual(components([[200,200],[200,200]],threshold=201),[])
    def test_shape_and_pixels_validated(self):
        for image in ([],[[]],[[1],[1,2]],[[999]],[[True]]):
            with self.subTest(image=image),self.assertRaises(ValueError):components(image)

import math
import unittest

from card import CARD, Card, SCENARIOS, TEMPLATE, compile_expression


def expressions(node):
    if isinstance(node, str) and node.startswith('='):
        yield node[1:]
    for child in node.values() if isinstance(node, dict) else node if isinstance(node, list) else []:
        yield from expressions(child)


class CardTest(unittest.TestCase):
    def numbers(self, card):
        return [row[0] for row in card.scope['rows']]

    def test_every_expression_parses(self):
        for source in expressions(TEMPLATE):
            compile_expression(source)

    def test_draws_every_sample_at_every_size(self):
        for name in SCENARIOS:
            for size in [(500, 260), (691, 260), (590, 460), (290, 260), (190, 124), (400, 124)]:
                for units in ('aviation', 'metric', 'imperial'):
                    with self.subTest(name=name, size=size, units=units):
                        Card(name, *size, units=units)

    def test_lists_the_nearest_flights_that_fit(self):
        card = Card('several')
        self.assertEqual(self.numbers(card), ['BA430', 'KL641', 'Private aircraft', 'SQ323'])
        self.assertIn('Private aircraft', card.texts)
        self.assertNotIn('SQ323', card.texts)
        self.assertIn('04', card.texts)
        self.assertIn('LIVE', card.texts)
        self.assertIn('Above you · 4', Card('several', radar=False).texts)

    def test_order_and_limit_settings(self):
        self.assertEqual(self.numbers(Card('several', nearest_first=False))[0], 'KL641')
        self.assertEqual(self.numbers(Card('several', max_flights=1)), ['BA430'])

    def test_flights_without_a_position_or_an_id_are_kept(self):
        card = Card('several', home=None)
        self.assertEqual(card.scope['placed'], [])
        self.assertEqual(self.numbers(card)[0], 'BA430')
        bare = {'flights': [{'callsign': 'A1'}, {'callsign': 'B2'}]}
        self.assertEqual(self.numbers(Card(bare)), ['A1', 'B2'])

    def test_private_aircraft_show_nothing_blocked(self):
        card = Card('private')
        self.assertIn('Private aircraft', card.texts)
        self.assertIn('Route not shared', card.texts)
        self.assertFalse([t for t in card.texts if 'BLOCKED' in t or 'Gulfstream' in t])
        # A blocked registration alone hides the aircraft, not the flight.
        flight = next(row for row in Card('busy').scope['rows'] if row[0] == 'MP6161')
        self.assertEqual(flight[1], ['Martinair Cargo'])

    def test_missing_fields(self):
        card = Card('missing')
        self.assertEqual(card.scope['rows'][0], ['PHTST', ['C172'], None, 'RTM', '850 FT', '95 KT', '--', 'Route unknown'])
        self.assertEqual(card.scope['rows'][1], ['Unknown flight', [], None, None, '--', '--', '--', 'Route unknown'])

    def test_units(self):
        facts = {units: Card('one', units=units).scope['rows'][0][4:7] for units in ('aviation', 'metric', 'imperial')}
        self.assertEqual(facts, {'aviation': ['8.8K FT', '291 KT', '74°'], 'metric': ['2667 M', '539 KM/H', '74°'],
                                 'imperial': ['8.8K FT', '335 MPH', '74°']})
        self.assertIn('5 mi', Card('one', units='imperial').texts)

    def test_radar_places_aircraft_by_bearing_and_distance(self):
        for flight, plane in zip(SCENARIOS['busy']['flights'], Card('busy').scope['planes']):
            self.assertAlmostEqual(plane[3], flight['distance'], delta=0.8)
        _, east, north, _ = Card('one').scope['planes'][0]
        self.assertGreater(east, 0)
        self.assertLess(north, 0)
        # Across the date line, a flight just west of it is near a home just east of it.
        fiji = {'flights': [{'id': 'x', 'latitude': 0, 'longitude': 179.9}]}
        self.assertAlmostEqual(Card(fiji, home=(0, -179.9)).scope['planes'][0][1], -22.3, delta=0.1)

    def test_aircraft_past_the_range_stay_inside_the_radar(self):
        card = Card('busy', range=5)
        radius = next(s['r'] for s in card.shapes if s['type'] == 'circle')
        center = next(s['at'] for s in card.shapes if s['type'] == 'circle')
        planes = [s for s in card.shapes if s['type'] == 'group' and 'opacity' in s]
        self.assertEqual(len(planes), 12)
        self.assertIn(0.5, [s['opacity'] for s in planes])
        for plane in planes:
            self.assertLessEqual(math.dist(plane['at'], center), radius)

    def test_states_without_flights(self):
        for name, badge, title in [('none', 'CLEAR', 'Nothing overhead right now'),
                                   ('unavailable', 'OFFLINE', 'Flight data unavailable'),
                                   ('nolist', 'OFFLINE', 'No flight list here'),
                                   ('missingsensor', 'OFFLINE', 'Waiting for flight data')]:
            card = Card(name)
            self.assertIn(badge, card.texts)
            self.assertIn(title, card.texts)

    def test_sweep_stops_when_it_has_nothing_to_show(self):
        moving = compile_expression(TEMPLATE['channels']['sweep']['while'][1:])
        self.assertTrue(moving(Card('none').scope))
        for card in (Card('unavailable'), Card('one', motion=False), Card('one', radar=False)):
            self.assertFalse(moving(card.scope))

    def test_every_setting_is_used(self):
        used = ' '.join(expressions(TEMPLATE))
        for row in CARD['settings']:
            self.assertIn('entity.' if row['key'] == 'entity' else f"config.{row['key']}", used)


if __name__ == '__main__':
    unittest.main()

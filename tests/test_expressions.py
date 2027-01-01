from unittest import TestCase
from unittest.mock import Mock

from spotify_lab.batch import select, validate
from spotify_lab.expressions import (
    Source,
    dependencies,
    evaluate,
    parse_expression,
    run_expressions,
)
from spotify_lab.spotidf import TrackIndex
from tests.test_batch import library


def rule(name, expression, group="Mixes", **fields):
    return dict(name=name, group=group, expression=expression, **fields)


class ExpressionTests(TestCase):
    def test_manual_genres_respect_final_holiday_exclusion(self):
        expression = 'genre:"rock" - playlist:"Holiday Songs"'
        bucket = validate([rule("Rock", expression, "Genres", override="genre-Rock")])[0]
        regular = validate([rule("Mix", expression)])[0]
        sources = {
            Source("genre", "rock"): {1, 2},
            Source("assigned"): {2, 3, 4},
            Source("manual"): {3, 4},
            Source("playlist", "Holiday Songs"): {4},
        }
        self.assertEqual(evaluate(bucket.tree, sources.__getitem__), {1, 3})
        self.assertEqual(evaluate(regular.tree, sources.__getitem__), {1, 2})

    def test_precedence_and_parentheses(self):
        sources = {"library": {1, 2, 3}, "A": {1, 2}, "B": {2, 3}, "C": {3}}
        def run(text):
            return evaluate(parse_expression(text), lambda s: sources[s.value or s.kind])
        self.assertEqual(run('library - genre:"A" & genre:"B" | genre:"C"'), {1, 3})
        self.assertEqual(run('(library - genre:"A") & genre:"B"'), {3})
        self.assertEqual(run('library - genre:"A" - genre:"B"'), set())
        self.assertEqual(run('genre:"A" | genre:"B" - genre:"A"'), {1, 2, 3})

    def test_quoted_names_and_dates(self):
        tree = parse_expression(r'playlist:"A (A) & B | \"C\" - D" & added-after: T-6M')
        self.assertEqual(dependencies(tree), {
            Source("playlist", 'A (A) & B | "C" - D'), parse_expression("added >= T-6M")})

    def test_date_aliases(self):
        for old, new in [("released-after:T-365", "released >= T-365"),
                         ("released-before:1990-01-01", "released < 1990-01-01"),
                         ("added-after:T-13", "added >= T-13")]:
            self.assertEqual(parse_expression(old), parse_expression(new))
            self.assertEqual(str(parse_expression(new)), new)

    def test_malformed_expressions(self):
        for text in ["", "library |", "(library", "album:unquoted", "bad:1", "library library",
                     "added >= 2025-02-30", "released:T-1", "added >> T-5",
                     "genre:" + '""', "library + video", "__import__('os')"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_expression(text)

    def test_missing_dependencies_and_cycles(self):
        for ref in ('genre-bucket:"Missing"', 'playlist:"Missing (A)"'):
            with self.assertRaisesRegex(ValueError, "Missing"):
                validate([rule("One", ref)])
        with self.assertRaisesRegex(ValueError, "Dependency cycle.*One.*Two|Dependency cycle.*Two.*One"):
            validate([rule("One", 'genre-bucket:"Two"'), rule("Two", 'playlist:"One (A)"', "Genres")])

    def test_group_dependency_is_computed_once_without_publishing(self):
        commands = validate([
            rule("Result", 'playlist:"Derived (A)" | playlist:"External"'),
            rule("Derived", 'library - playlist:"External"', "Other"),
            rule("Unrelated", "library", "Other"),
        ])
        chosen = select(commands, group="Mixes")
        self.assertEqual([c.name for c in chosen], ["Derived", "Result"])
        spot = Mock()
        spot._lib = library()
        spot._index = TrackIndex(spot._lib)
        spot._client.playlist_identifiers.return_value = set()
        run_expressions(spot, chosen, None)
        spot._client.playlist_identifiers.assert_called_once_with("External")
        spot._client.update_playlist.assert_called_once()
        self.assertEqual(spot._client.update_playlist.call_args.kwargs["playlist_name"], "Result (A)")

    def test_no_writes_on_failed_source_or_explain(self):
        spot = Mock()
        spot._lib = library()
        spot._index = TrackIndex(spot._lib)
        spot._client.playlist_identifiers.side_effect = ValueError("missing input")
        commands = validate([rule("One", "library"), rule("Two", 'playlist:"Missing"')])
        with self.assertRaisesRegex(ValueError, "Two: missing input"):
            run_expressions(spot, commands, None)
        run_expressions(spot, commands[:1], None, "One")
        spot._client.update_playlist.assert_not_called()
        spot._client.save_bucket.assert_not_called()

    def test_sort_limit_and_video_listing(self):
        spot = Mock()
        spot._lib = library()
        spot._index = TrackIndex(spot._lib)
        commands = validate([rule("One", "video", sort="popularity", limit=1)])
        first = spot._lib.track_uri.iloc[0]
        run_expressions(spot, commands, lambda _: {first})
        kwargs = spot._client.update_playlist.call_args.kwargs
        self.assertEqual(kwargs["new_tracks_df"].track_uri.tolist(), [first])
        self.assertEqual(kwargs["video_uris"], {first})

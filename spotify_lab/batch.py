"""Compile Markdown, validate typed references and order the combined plans."""
import re
from argparse import Namespace
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import yaml

from .expressions import Source, dependencies, parse_expression


def compile_rules(text):
    jobs = []
    group = job = None
    paragraph = False
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            paragraph = False
        elif raw.startswith("    ") and job:
            job["expression"] = (str(job["expression"]) + "\n" + raw[4:].rstrip()).strip()
            paragraph = False
        elif line.startswith("## "):
            group = line[3:].strip()
            job = None
        elif line.startswith("### "):
            job = {"name": line[4:].strip(), "group": group, "description": None, "expression": ""}
            jobs.append(job)
            paragraph = False
        elif job and line.startswith("Manual override"):
            match = re.fullmatch(r"Manual override\s+\u00b7\s+\[(genre-[^\]]+)\]\(https://open.spotify.com/playlist/\w+\)", line)
            if not match or "override" in job:
                raise ValueError(f"Line {number}: invalid manual override")
            job["override"] = match[1]
        elif line.startswith("- "):
            key, _, value = line[2:].partition(":")
            if not job or key not in {"sort", "limit", "sort-ascending", "video-file"} or key in job:
                raise ValueError(f"Line {number}: invalid directive {line}")
            job[key] = int(value) if key == "limit" else (True if line == "- sort-ascending" else value.strip())
        elif job and not job["expression"] and (paragraph or job["description"] is None):
            job["description"] = ((job["description"] or "") + " " + line).strip()
            paragraph = True
    return jobs


def target(cmd):
    return Source("genre-bucket", cmd.name) if cmd.bucket else Source("playlist", cmd.name + " (A)")


def genre_defaults(tree, override):
    """Apply curated assignments before an explicit final holiday exclusion."""
    assigned, manual = Source("assigned"), Source("manual")
    if dependencies(tree) & {assigned, manual}:
        # Previously generated plans already spell out the assignment policy.
        return tree
    holiday = Source("playlist", "Holiday Songs")
    exclude_holidays = isinstance(tree, tuple) and tree[0] == "-" and tree[2] == holiday
    automatic = tree[1] if exclude_holidays else tree
    result = ("-", automatic, assigned)
    if override:
        result = ("|", result, manual)
    return ("-", result, holiday) if exclude_holidays else result


def validate(jobs, parser=None):
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("Expected a nonempty list of rules")
    commands = {}
    allowed = {"name", "group", "description", "expression", "override", "sort",
               "sort-ascending", "limit", "video-file"}
    for job in jobs:
        if not isinstance(job, dict) or set(job) - allowed:
            raise ValueError(f"Invalid rule fields: {job}")
        name, group = job.get("name"), job.get("group")
        if not all(isinstance(s, str) and s.strip() for s in (name, group)) or name in commands:
            raise ValueError(f"Missing group or invalid/duplicate target {name}")
        bucket = group == "Genres"
        override = job.get("override")
        if "override" in job and (not bucket or override != "genre-" + name):
            raise ValueError(f"Invalid override for {name}")
        desc = job.get("description")
        if desc is not None and not isinstance(desc, str):
            raise ValueError(f"{name}: invalid description")
        try:
            tree = parse_expression(job.get("expression"))
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"{name}: {exc}") from exc
        if bucket:
            tree = genre_defaults(tree, override)
        refs = dependencies(tree)
        if Source("manual") in refs and not override:
            raise ValueError(f"{name}: manual requires an override")
        limit = job.get("limit")
        if limit is not None and (type(limit) is not int or limit < 1):
            raise ValueError(f"{name}: invalid limit")
        sort = job.get("sort")
        ascending = job.get("sort-ascending", False)
        if sort not in (None, "duration_ms", "popularity") or type(ascending) is not bool or (ascending and not sort):
            raise ValueError(f"{name}: invalid sort")
        video_file = job.get("video-file", "spotify-videos.txt")
        if not isinstance(video_file, str) or not video_file.strip():
            raise ValueError(f"{name}: invalid video file")
        commands[name] = Namespace(name=name, group=group, bucket=bucket, override=override,
            description=(desc or "").strip() or None, tree=tree, refs=refs, limit=limit,
            sort=sort, ascending=ascending, video_file=Path(video_file), publish=True)

    owners = {target(c): c.name for c in commands.values()}
    overrides = {Source("playlist", c.override) for c in commands.values() if c.override}
    graph = TopologicalSorter()
    for cmd in commands.values():
        if Source("manual") in cmd.refs:
            cmd.refs.add(Source("playlist", cmd.override))
        if Source("assigned") in cmd.refs:
            cmd.overrides = overrides
            cmd.refs.update(overrides)
        cmd.parents = set()
        for ref in cmd.refs:
            if ref in owners:
                cmd.parents.add(owners[ref])
            elif ref.kind == "genre-bucket" or (ref.kind == "playlist" and ref.value.endswith(" (A)")):
                raise ValueError(f"{cmd.name}: unknown generated source {ref}")
        graph.add(cmd.name, *sorted(cmd.parents))
    try:
        return [commands[name] for name in graph.static_order()]
    except CycleError as exc:
        raise ValueError("Dependency cycle: " + " -> ".join(exc.args[1])) from exc


def select(commands, group=None, name=None):
    if not group and not name:
        return commands
    selected = {c.name for c in commands if (c.name == name if name else c.group == group)}
    if not selected:
        raise ValueError(f"No rules for {name or group}")
    required = selected.copy()
    for cmd in reversed(commands):
        cmd.publish = cmd.name in selected
        if cmd.name in required:
            required.update(cmd.parents)
    return [c for c in commands if c.name in required]


def print_graph(commands, mermaid=False):
    from html import escape

    nodes = {}

    def node(ref):
        if ref not in nodes:
            nodes[ref] = f"n{len(nodes)}"
            label = escape(f"{ref.kind}: {ref.value}")
            print(f'    {nodes[ref]}["{label}"]')
        return nodes[ref]

    if mermaid:
        print("flowchart LR")
    for cmd in commands:
        sources = [r for r in sorted(cmd.refs) if r.kind in {"playlist", "genre-bucket"}]
        if mermaid:
            dest = node(target(cmd))
            for ref in sources:
                print(f"    {node(ref)} --> {dest}")
        else:
            print(f"{target(cmd)} <- {', '.join(map(str, sources)) or 'library'}")


def read_plan(path):
    jobs = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    if not isinstance(jobs, list):
        raise TypeError(f"Expected a list of rules in {path}")
    if path.name == "genre-buckets.yaml" and any(
        not isinstance(job, dict) or job.get("group") != "Genres" for job in jobs
    ):
        raise ValueError("genre-buckets.yaml can only contain local Genres rules")
    source = path.with_name("genre-buckets.yaml")
    if path.name == "playlists.yaml" and source.exists():
        return read_plan(source) + jobs
    return jobs


def compile_sources(path):
    def read(source):
        return compile_rules(source.read_text(encoding="utf-8-sig"))

    if path.name not in {"playlists.md", "genre-buckets.md"}:
        return read(path)
    buckets = read(path.with_name("genre-buckets.md"))
    if not buckets or any(job["group"] != "Genres" for job in buckets):
        raise ValueError("genre-buckets.md must contain only Genres rules")
    if path.name == "genre-buckets.md":
        return buckets
    playlists = read(path)
    if not playlists or any(job["group"] == "Genres" for job in playlists):
        raise ValueError("Keep playlist rules in playlists.md and Genres in genre-buckets.md")
    return buckets + playlists


def load_plan(args, parser):
    if not args.compile_only and not args.yaml:
        if args.source:
            parser.error("Use generate --source first, then run the reviewed YAML")
        args.yaml = Path("playlists.yaml")
    if args.yaml:
        jobs = read_plan(args.yaml)
    else:
        source = args.source or Path("playlists.md")
        jobs = compile_sources(source)
        if source.name == "genre-buckets.md" and args.output.name == "playlists.yaml":
            args.output = args.output.with_name("genre-buckets.yaml")
    commands = validate(jobs, parser)
    if not args.yaml:
        buckets = [job for job in jobs if job["group"] == "Genres"]
        playlists = [job for job in jobs if job["group"] != "Genres"]
        if args.output.name == "playlists.yaml":
            write_plan(args.output.with_name("genre-buckets.yaml"), buckets)
            write_plan(args.output, playlists)
        else:
            write_plan(args.output, jobs)
    return select(commands, args.group, getattr(args, "target", None))


class PlanDumper(yaml.SafeDumper):
    def represent_str(self, data):
        return self.represent_scalar("tag:yaml.org,2002:str", data, style="|" if "\n" in data else None)


PlanDumper.add_representer(str, PlanDumper.represent_str)


def write_plan(path, jobs):
    data = "# Generated from Markdown. Edit the source rules.\n" + yaml.dump(
        jobs, Dumper=PlanDumper, sort_keys=False, allow_unicode=True, width=160
    )
    if not path.exists() or path.read_text(encoding="utf-8") != data:
        from tempfile import NamedTemporaryFile
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                delete=False) as temp:
            temp.write(data)
        Path(temp.name).replace(path)

"""Compile the ordered Markdown playlist rules into a portable YAML plan."""
from pathlib import Path

import yaml

MULTIPLE = {"artist", "genre", "exclude-genre", "track", "album", "include", "exclude"}
SWITCHES = {"include-holidays", "exclude-noise", "video-only", "sort-ascending"}
SCALARS = {"sort", "limit", "added-after", "released-before", "released-after",
           "video-file", "min-duration_ms", "max-duration_ms"}


def compile_rules(text):
    jobs = []
    group = None
    job = None
    in_description = False
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            in_description = False
            continue
        if line.startswith("## "):
            group = line[3:].strip()
            job = None
        elif line.startswith("### "):
            job = {"name": line[4:].strip(), "group": group, "description": None, "options": {}}
            jobs.append(job)
            in_description = False
        elif line.startswith("- ") and job:
            in_description = False
            key, colon, value = line[2:].partition(":")
            if key == "description":
                if not colon or job["description"] is not None:
                    raise ValueError(f"Line {number}: invalid or repeated description")
                job["description"] = value.strip()
                continue
            values = [v.strip() for v in value.split("|")]
            if key in job["options"]:
                raise ValueError(f"Line {number}: repeated option {key}")
            if key in SWITCHES and not colon:
                field = True
            elif key in MULTIPLE and all(values):
                field = values
            elif key in SCALARS and len(values) == 1 and values[0]:
                field = values[0]
            else:
                raise ValueError(f"Line {number}: invalid option {line}")
            job["options"][key] = field
        elif job and not line.startswith(("#", "-")):
            # Wrapped lines belong to the first paragraph. Later prose is private.
            if in_description:
                job["description"] += " " + line
            elif not job["options"] and job["description"] is None:
                job["description"] = line
                in_description = True
        elif group or line.startswith("-"):
            raise ValueError(f"Line {number}: unexpected text {line}")
    return jobs


def validate(jobs, parser):
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("Expected a nonempty list of playlists")
    parsed = []
    names = set()
    for job in jobs:
        if not isinstance(job, dict) or set(job) - {"description"} != {"name", "group", "options"}:
            raise ValueError("Expected name, group and options")
        name = job["name"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError(f"Missing or duplicate playlist name: {name}")
        if not isinstance(job["group"], str) or not job["group"]:
            raise ValueError(f"Missing group for {name}")
        if not isinstance(job["options"], dict) or not job["options"]:
            raise ValueError(f"Missing rules for {name}")
        argv = ["playlist", name]
        for key, value in job["options"].items():
            if key in SWITCHES and value is True:
                argv.append("--" + key)
                continue
            if key in MULTIPLE and isinstance(value, list):
                values = value
            elif key in SCALARS:
                values = [value]
            else:
                raise ValueError(f"{name}: invalid option {key}")
            if not values or not all(isinstance(v, str) and v.strip() for v in values):
                raise ValueError(f"{name}: invalid values for {key}")
            argv.extend(f"--{key}={v}" for v in values)
        description = job.get("description")
        if description is not None and not isinstance(description, str):
            raise ValueError(f"{name}: description must be text")
        command = parser.parse_args(argv)
        command.description = (description or "").strip() or None
        parsed.append(command)
        names.add(name)
    completed = set()
    for cmd in parsed:
        for source in (cmd.include or []) + (cmd.exclude or []):
            if source.endswith(" (A)") and source[:-4] in names - completed:
                raise ValueError(f"{cmd.name} references {source} before it runs")
        completed.add(cmd.name)
    return parsed


def load_plan(args, parser):
    if not args.compile_only and not args.yaml:
        if args.source:
            parser.error("Use generate --source first, then run the reviewed YAML")
        args.yaml = Path("run.yaml")
    if args.yaml:
        jobs = yaml.safe_load(args.yaml.read_text(encoding="utf-8-sig"))
    else:
        jobs = compile_rules((args.source or Path("run.md")).read_text(encoding="utf-8-sig"))
    commands = validate(jobs, parser)
    if not args.yaml:
        data = "# Generated from Markdown. Edit the source rules.\n" + yaml.safe_dump(
            jobs, sort_keys=False, allow_unicode=True, width=160
        )
        if not args.output.exists() or args.output.read_text(encoding="utf-8") != data:
            from tempfile import NamedTemporaryFile
            with NamedTemporaryFile("w", encoding="utf-8", dir=args.output.parent,
                                    delete=False) as temp:
                temp.write(data)
            Path(temp.name).replace(args.output)
    if args.group:
        commands = [cmd for cmd, job in zip(commands, jobs) if job["group"] == args.group]
        if not commands:
            raise ValueError(f"No playlists in group {args.group}")
    return commands


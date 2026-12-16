"""YAML writer for the overlay build scripts.

PyYAML (YAML 1.1) writes a string like '03562649' or '02090' without quotes: in YAML 1.1 it is not a number. Scalar and
other YAML 1.2 readers DO read it as a number (3562649, 2090), which silently corrupts examples (EDRPOU, zip, SKU ids).
This Dumper quotes every string that a YAML 1.2 reader could take for a number.
"""
import re

import yaml

NUMBER_LIKE = re.compile(r"[-+]?(?:[0-9][0-9_]*(?:\.[0-9_]*)?|\.[0-9_]+)(?:[eE][-+]?[0-9]+)?|0o[0-7]+|0x[0-9a-fA-F]+"
                         r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)")


class Dumper(getattr(yaml, "CSafeDumper", yaml.SafeDumper)):
    pass


def _str(dumper, s):
    if NUMBER_LIKE.fullmatch(s):
        return dumper.represent_scalar("tag:yaml.org,2002:str", s, style="'")
    return yaml.SafeDumper.represent_str(dumper, s)


Dumper.add_representer(str, _str)

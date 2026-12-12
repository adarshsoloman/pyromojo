"""Native Mojo implementations of selected Python difflib APIs."""

from mojo_difflib.close_matches import get_close_matches
from mojo_difflib.model import Match, Opcode
from mojo_difflib.sequence_matcher import SequenceMatcher, no_junk
from mojo_difflib.text_diff import context_diff, unified_diff

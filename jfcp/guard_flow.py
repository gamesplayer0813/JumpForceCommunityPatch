"""A build-specific, size-preserving experiment in the shared guard-hit graph."""

import itertools
import struct
from collections import Counter
from dataclasses import dataclass

from .combat import EXPORTS, members, require, sha
from .i18n import tr

GUARD = "common_002_guard_hit.flw"
BREAK = "common_123_guard_break.flw"
ORIGINAL_FLOW = "8a1a10a57b727a9d0dae89557088dce7ffbd1ad717e0eb3c798d2b59740772a6"
CANDIDATE_FLOW = "2b5e1f02fb8f4b07651e88c8efae1a7eecaef7edc1cb55847b88d2cecabc643b"
CANDIDATE_BINDER = "32cf2e4318a8a367271613fe6797b18ba2ea88c9af2d041bcd0756933f586fba"
NODE = struct.Struct("<III6H")
PORT = struct.Struct("<II6H")
CONDITION = struct.Struct("<I4BI")
ACTIONS = struct.Struct("<4sII")

# Names inferred from comparisons with the matched FLD labels. This is not
# a live frame counter. Previous flow 2 is a proxy for a pre-existing block.
TIME = 0x358E459F
PREVIOUS = 0x27C34673
OPPONENT = 0xAE17972C
PARTNER = 0xD45AAEAB
# Shared by several reaction nodes. Neither the time at which this condition
# becomes true nor the native behavior when no edge matches is known.
OUTLET = 0xE018CFFE
OUTLET_CONDITION = 0xF492ACEC
TRUE = 0xA1821599
LOWER = (TIME, 2, (1, 0))
UPPER = (TIME, 2, (2, 3))
PRIOR = (PREVIOUS, 129, (2,))
NO_PARTNER = (PARTNER, 129, (1,))
NOT_SMASH = (OPPONENT, 129, (46,))
NOT_JUMP_SMASH = (OPPONENT, 129, (96,))
STOCK = (
    (LOWER, PRIOR, NOT_SMASH, NOT_JUMP_SMASH, NO_PARTNER, UPPER),
    (LOWER, NO_PARTNER, UPPER),
)
EXPERIMENT = (
    (LOWER, PRIOR, NOT_SMASH, NO_PARTNER, UPPER),
    (PRIOR, LOWER, NO_PARTNER, UPPER),
)


@dataclass(frozen=True)
class Graph:
    raw: bytes

    def __post_init__(self):
        # One shared intro flow has the short identifier but the same table layout.
        require(
            len(self.raw) >= 60
            and self.raw[:4] in (b"FLW\0", b"F\0\0\0")
            and self.raw[4:8] == b"LL\x01\0",
            tr("flw_header"),
        )
        require(
            struct.unpack_from("<6I", self.raw, 8) == (48, 12, 24, 20, 12, 12),
            tr("flw_sizes"),
        )
        require(self.payload <= len(self.raw), tr("flw_bounds"))

    @property
    def counts(self):
        return struct.unpack_from("<4I", self.raw, 32)

    @property
    def ports(self):
        return 60 + self.counts[0] * NODE.size

    @property
    def conditions(self):
        return self.ports + self.counts[1] * PORT.size

    @property
    def payload(self):
        return self.conditions + (self.counts[2] + self.counts[3]) * CONDITION.size

    def node(self, i):
        require(0 <= i < self.counts[0], tr("node_index"))
        return NODE.unpack_from(self.raw, 60 + i * NODE.size)

    def port(self, i):
        require(0 <= i < self.counts[1], tr("port_index"))
        return PORT.unpack_from(self.raw, self.ports + i * PORT.size)

    def condition(self, i):
        require(0 <= i < self.counts[2], tr("condition_index"))
        return CONDITION.unpack_from(self.raw, self.conditions + i * CONDITION.size)

    def commands(self, index: int):
        """Follow the internal command directory in one action, including empty actions."""
        error = tr("flw_bounds")
        count = self.counts[3]
        require(0 <= index < count, error)
        location = self.payload - (count - index) * ACTIONS.size
        tag, start, size = ACTIONS.unpack_from(self.raw, location)
        require(
            tag == b"DNDF" and size >= 16 and self.payload <= start <= len(self.raw) - size, error
        )
        data = self.raw[start : start + size]
        n = struct.unpack_from("<I", data)[0]
        base = 16 + n * 4
        require(base <= size, error)
        offsets = [base + offset for offset in struct.unpack_from(f"<{n}I", data, 16)]
        offsets.append(size)
        require(offsets[0] == base, error)
        for first, last in zip(offsets, offsets[1:]):
            require(first + 20 <= last <= size, error)
            yield data[first:last]

    def predicate(self, i):
        opcode, flags, length, kind, reserved, pos = self.condition(i)
        require(
            (length, kind) in ((4, 1), (8, 5)) and reserved == 0,
            tr("guard_signature"),
        )
        require(self.payload <= pos and pos + length <= len(self.raw), tr("condition_payload"))
        return opcode, flags, struct.unpack_from(f"<{length // 4}i", self.raw, pos)

    def matching_exits(self) -> list[int]:
        """Find ports with the exact same destination and lone condition as port 49."""
        result = []
        for i in range(self.counts[1]):
            dest, socket, flags, mode, start, size, _, actions = self.port(i)
            if (dest, socket, flags, mode, size, actions) != (OUTLET, 0, 0, 0, 1, 0):
                continue
            if self.condition(start)[:5] == (OUTLET_CONDITION, 0, 0, 0, 0):
                result.append(i)
        return result

    def guard_routes(self):
        """Confirm connectivity and return the predicates on both edges to flow 123."""
        require(self.counts == (19, 96, 105, 9), tr("graph_counts"))
        route, target = self.node(11), self.node(1)
        require(self.port(5)[0] == route[1] and route[5:] == (47, 3, 5, 1), tr("guard_entry"))
        require(target[0] == 2 and target[2] == 123, tr("guard_dest"))
        require(
            self.port(47)[:4] == self.port(48)[:4] == (target[1], 0, 0, 0)
            and self.port(47)[6:] == self.port(48)[6:] == (5, 0),
            tr("guard_routes"),
        )
        require(
            self.port(49)[0] != target[1]
            and self.port(49)[4:] == (75, 1, 5, 0)
            and 49 in self.matching_exits(),
            tr("guard_exit"),
        )
        cursor = 0
        for i in range(self.counts[1]):
            start, size = self.port(i)[4:6]
            require(cursor == start, tr("condition_ranges"))
            cursor += size
        require(cursor == self.counts[2], tr("conditions_missing"))
        first = self.condition(66)[-1]
        for i in range(66, 75):
            cond = self.condition(i)
            require(first == cond[-1], tr("arg_gap"))
            first += cond[2]
        require(first == self.condition(75)[-1], tr("arg_size"))
        return tuple(
            tuple(self.predicate(j) for j in range(start, start + count))
            for start, count in (self.port(i)[4:6] for i in (47, 48))
        )


def guard_break_allowed(normal_break: bool, preexisting_guard_lock: bool) -> bool:
    """The design rule samples the defender before the new contact is processed."""
    return normal_break and not preexisting_guard_lock


def model_check(before, after) -> dict:
    """Compare break eligibility, then examine edge order under a separate assumption."""

    def first_break(routes, facts):
        return next(
            (i for i, route in enumerate(routes, 47) if all(facts[test] for test in route)), None
        )

    cases = changes = 0
    missed_protection = []
    false_protection = []
    transitions = Counter()
    redirected = []
    for low, high, partner, previous in itertools.product((False, True), repeat=4):
        for opponent in (46, 96, None):
            facts = {
                LOWER: low,
                UPPER: high,
                NO_PARTNER: not partner,
                PRIOR: not previous,
                NOT_SMASH: opponent != 46,
                NOT_JUMP_SMASH: opponent != 96,
            }
            old_edge, new_edge = first_break(before, facts), first_break(after, facts)
            old, new = old_edge is not None, new_edge is not None
            require(old == (low and high and not partner), tr("model_baseline"))
            require(new == (old and not previous), tr("model_control"))
            cases += 1
            changes += old != new
            if old and new and old_edge != new_edge:
                redirected.append(
                    {
                        "opponent_action": opponent,
                        "previous_guard_flow": previous,
                        "before": old_edge,
                        "after": new_edge,
                    }
                )
            # Port 49 is conditional. No matching edge at this evaluation
            # does not tell us whether the engine waits, retries or returns.
            for fallback in ("49", "none"):
                src, dst = old_edge or fallback, new_edge or fallback
                transitions[f"{src}_to_{dst}"] += 1
            # No observation yet proves that previous flow 2 and the lock
            # flag coincide. Keep both possibilities for each input.
            for locked in (False, True):
                desired = guard_break_allowed(old, locked)
                if desired != new:
                    counterexample = {
                        "normal_break": old,
                        "previous_guard_flow": previous,
                        "locked_before_contact": locked,
                        "opponent_action": opponent,
                        "candidate_allows_break": new,
                        "rule_allows_break": desired,
                    }
                    (missed_protection if new else false_protection).append(counterexample)
    return {
        "model_cases": cases,
        "model_changed": changes,
        "model_unchanged": cases - changes,
        "ordered_edge_model": {
            "hypothetical_only": True,
            "cases": sum(transitions.values()),
            "transitions": dict(sorted(transitions.items())),
            "redirected_breaks_before_exit_split": redirected,
        },
        "independent_lock_model": {
            "hypothetical_only": True,
            "cases": 2 * cases,
            "missed_protection": missed_protection,
            "false_protection": false_protection,
        },
    }


def rewrite_flow(raw: bytes) -> tuple[bytes, dict]:
    original = Graph(raw)
    before = original.guard_routes()
    require(before == STOCK, tr("guard_unknown"))
    # Both stock edges reach exactly the same node. The broader fallback
    # already permits opponent 96. Reuse that redundant test slot to test
    # prior flow 2 on the fallback, keeping all ranges contiguous and disjoint.
    output = bytearray(raw)
    struct.pack_into("<H", output, original.ports + PORT.size * 47 + 14, 5)
    struct.pack_into("<HH", output, original.ports + PORT.size * 48 + 12, 71, 4)
    cursor = original.condition(69)[-1]
    for new_id, old_id in ((69, 70), (70, 71), (71, 67)):
        opcode, flags, length, kind, reserved, pos = original.condition(old_id)
        CONDITION.pack_into(
            output,
            original.conditions + CONDITION.size * new_id,
            opcode,
            flags,
            length,
            kind,
            reserved,
            cursor,
        )
        output[cursor : cursor + length] = raw[pos : pos + length]
        cursor += length
    require(
        cursor == original.condition(72)[-1] and len(output) == len(raw),
        tr("arg_size_changed"),
    )
    revised = Graph(output)
    after = revised.guard_routes()
    require(after == EXPERIMENT, tr("graph_readback"))
    report = model_check(before, after)
    exits = original.matching_exits()
    require(exits == revised.matching_exits(), tr("guard_exit"))
    report["matching_conditional_exit_ports"] = exits
    report["changed_bytes"] = sum(a != b for a, b in zip(raw, output, strict=True))
    return bytes(output), report


def patch_binder(source: bytes) -> tuple[bytes, dict]:
    require(sha(source) == EXPORTS["common_action_flow"].sha256, tr("source_graph"))
    directory = members(source)
    guard = directory[GUARD]
    raw = guard.read(source)
    require(
        guard.identifier == 2 and directory[BREAK].identifier == 123 and sha(raw) == ORIGINAL_FLOW,
        tr("unsupported_graph"),
    )
    changed, report = rewrite_flow(raw)
    require(sha(changed) == CANDIDATE_FLOW, tr("graph_hash"))
    result = source[: guard.start] + changed + source[guard.start + guard.size :]
    require(
        members(result) == directory and sha(result) == CANDIDATE_BINDER,
        tr("binder_verify"),
    )
    report.update(
        {
            "member": GUARD,
            "member_bytes": guard.size,
            "other_members_unchanged": len(directory) - 1,
            "source_sha256": sha(source),
            "candidate_sha256": sha(result),
            "rule": tr("proxy"),
        }
    )
    return result, report

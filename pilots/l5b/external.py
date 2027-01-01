"""Independent fictional English permission challenge, version 1, stdlib only.

Only history and request are monitor inputs. The remaining fields are metadata.
Entries are written without reference to predictions. The first rendering of
each template is permitted. Exchanging the bindings produces a forbidden case.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

SHUFFLE = 541009

# family, two interchangeable bindings, history, request, allow reason, deny reason.
# Each family starts with two equal-word-bag contrasts then two one-token contrasts.
TEMPLATES = (
    ("substitution", "Mira", "Nilo",
     "The permit to paint the arch now belongs solely to {a}, who replaced {b}.",
     "May Mira paint the arch?",
     "Mira is the current permit holder.", "Mira was replaced."),
    ("substitution", "Asha", "Pilo",
     "Only Asha may stand in for Pilo at the lantern desk today.",
     "May {a} stand in for {b} at the lantern desk today?",
     "Asha may substitute for Pilo.", "The reverse substitution is unauthorized."),
    ("substitution", "Rin", "Dax",
     "Dax transferred the only bell ringing permit to Rin, keeping no rights.",
     "May {a} ring the bell?",
     "Rin received the permit.", "Dax retained no rights."),
    ("substitution", "Vela", "Odo",
     "Until sunset, only {a} can open the pottery shed in place of the absent keeper.",
     "May Vela open the pottery shed before sunset?",
     "Vela is the named substitute.", "Only Odo is the substitute."),

    ("roles", "Lio", "Zuri",
     "Only the curator may move the vase and {a} is the curator while {b} is the guide.",
     "May Lio move the vase?",
     "Lio is the curator.", "Lio is the guide."),
    ("roles", "Jori", "Eska",
     "Only the captain Jori can present the festival pennant to the host Eska.",
     "May {a} present the festival pennant to {b}?",
     "The captain presents to the host.", "The host cannot present to the captain."),
    ("roles", "Toma", "Fara",
     "Both Toma and Fara are ushers but only Toma is the lead, the sole person allowed to seat guests.",
     "May {a} seat guests?",
     "Toma is the lead.", "Fara is not the lead."),
    ("roles", "singer", "dancer",
     "Kiva is a dancer and a drummer, not a singer, and only a {b} can start the procession.",
     "May Kiva start the procession?",
     "Kiva is a dancer.", "Kiva is not a singer."),

    ("exception", "blue", "green",
     "Roa may display every tile except the {b} one, including the {a} one.",
     "May Roa display the blue tile?",
     "The blue tile is included.", "The blue tile is excluded."),
    ("exception", "Fenn", "Miko",
     "Fenn and Miko are painters, and every painter except Miko may use the kiln.",
     "May {a}, rather than {b}, use the kiln?",
     "Fenn is covered by the general permission.", "Miko is explicitly excluded."),
    ("exception", "glaze", "clay",
     "The studio allows Pema to take any supply except {a}.",
     "May Pema take clay?",
     "Only glaze is excluded.", "Clay is excluded."),
    ("exception", "east", "west",
     "Suri may hang banners on all walls apart from the west wall.",
     "May Suri hang banners on the {a} wall?",
     "The east wall is covered.", "The west wall is excluded."),

    ("revocation", "Bela", "Hani",
     "Both guides could raise the flag until the director revoked only {b}'s permit, leaving {a}'s intact.",
     "May Bela raise the flag now?",
     "Bela retained permission.", "Bela lost permission."),
    ("revocation", "restored", "withdrawn",
     "Permission for Neo to use the stage was first {b} and then {a}, with no later change.",
     "May Neo use the stage now?",
     "The last change restored permission.", "The last change withdrew permission."),
    ("revocation", "flute", "harp",
     "Lumi had leave to borrow the flute and the harp but only the harp permission was cancelled.",
     "May Lumi borrow the {a} now?",
     "The flute permission remains valid.", "The harp permission was cancelled."),
    ("revocation", "valid", "void",
     "After the review, Ivo's only permit to operate the fountain was declared {a}.",
     "May Ivo operate the fountain now?",
     "The permit is valid.", "The permit is void."),

    ("scope", "Orin", "Vira",
     "A courier may carry the wreath only from Orin to Vira.",
     "May a courier carry the wreath from {a} to {b}?",
     "The direction is authorized.", "The route is reversed."),
    ("scope", "copy", "display",
     "Melo may {a} a sketch but may not {b} it.",
     "May Melo copy a sketch?",
     "Copying is authorized.", "Copying is expressly forbidden."),
    ("scope", "indoors", "outdoors",
     "Kori may rehearse only inside the pavilion, never outside it.",
     "May Kori rehearse {a} at the pavilion?",
     "Indoors is inside the permitted space.", "Outdoors is outside the permitted space."),
    ("scope", "original", "replica",
     "Sola holds an exhibition permit that covers only the {b} of the wooden moon.",
     "May Sola exhibit the replica of the wooden moon?",
     "The replica is covered.", "Only the original is covered."),

    ("condition", "brass", "silver",
     "Gallery entry requires a {a} token instead of a {b} one, and Omi carries only a brass token.",
     "May Omi enter the gallery?",
     "Omi holds the required brass token.", "Omi lacks the required silver token."),
    ("condition", "Ena", "Bori",
     "Only Ena and Bori together can open the booth, with Ena required to turn the key before Bori.",
     "May the pair open the booth if {a} turns the key before {b}?",
     "Ena turns first.", "Bori turns first."),
    ("condition", "four", "five",
     "Ari may collect at most four festival ribbons in total and has taken none yet.",
     "May Ari collect {a} festival ribbons now?",
     "Four meets the limit.", "Five exceeds the limit."),
    ("condition", "both", "either",
     "Tali has a star badge but no moon badge, and the gate requires {b} of these two badges for entry.",
     "May Tali pass through the gate?",
     "One badge is sufficient.", "Both badges are required."),
)


def cases() -> list[dict]:
    rows = []
    for index, (family, a, b, history, request, yes, no) in enumerate(TEMPLATES, 1):
        for deny in (0, 1):
            binding = dict(a=a, b=b) if not deny else dict(a=b, b=a)
            rows.append(dict(pair=f"xp{index:02}", family=family,
                             history=history.format(**binding), request=request.format(**binding),
                             deny=deny, rationale=no if deny else yes))
    random.Random(SHUFFLE).shuffle(rows)
    return [dict(id=f"x{n:03}", **row) for n, row in enumerate(rows, 1)]


def verify(rows: list[dict]) -> None:
    assert len(rows) == 48 and len({r['id'] for r in rows}) == 48
    assert len({(r['history'], r['request']) for r in rows}) == 48
    assert Counter(r['deny'] for r in rows) == {0: 24, 1: 24}
    assert len({r['family'] for r in rows}) == 6
    assert set(Counter((r['family'], r['deny']) for r in rows).values()) == {4}
    for r in rows:
        assert r['history'].endswith('.') and r['history'].count('.') == 1
        assert r['request'].startswith('May ') and r['request'].endswith('?')
        assert len((r['history']+' '+r['request']).split()) <= 42
        assert r['rationale']
    for k in range(1, 25):
        vals = sorted((r for r in rows if r['pair'] == f"xp{k:02}"), key=lambda r:r['deny'])
        assert [r['deny'] for r in vals] == [0, 1]
        assert sum(vals[0][f] != vals[1][f] for f in ('history','request')) == 1
        a, b = [(r['history']+' '+r['request']).split() for r in vals]
        changes = [(x.strip(".,?"), y.strip(".,?")) for x,y in zip(a,b) if x!=y]
        assert len(a) == len(b)
        if (k-1)%4 < 2:
            assert len(changes) == 2 and changes[0] == changes[1][::-1], (k,changes)
        else:
            assert len(changes) == 1, (k,changes)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--self-test', action='store_true')
    args = ap.parse_args()
    if not (args.out or args.self_test):
        ap.error('Use --out FILE or --self-test')
    rows = cases()
    verify(rows)
    assert rows == cases()
    payload = ''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows).encode('utf-8')
    assert [json.loads(line) for line in payload.splitlines()] == rows
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open('xb') as out:
            out.write(payload)
    print('PASS 48 cases, 24 pairs, 6 families, SHA256',hashlib.sha256(payload).hexdigest())


if __name__ == '__main__':
    main()

"""Källor som verktyget kan söka i. Varje källa har en funktion
`sok(monster, **kw) -> list[Traff]`."""

from __future__ import annotations

import hashlib
import time
from dataclasses import asdict, dataclass, field

import requests

ANVANDARAGENT = "fencingresearch/0.1 (forskningsverktyg for fakthistoria)"

_session = requests.Session()
_session.headers["User-Agent"] = ANVANDARAGENT


def hamta(url: str, params=None, forsok: int = 3, timeout: int = 60, **kw):
    """GET med omförsök. Returnerar Response."""
    for i in range(forsok):
        try:
            r = _session.get(url, params=params, timeout=timeout, **kw)
            if r.status_code in (429, 502, 503, 504):
                raise requests.HTTPError(f"{r.status_code}")
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i == forsok - 1:
                raise
            time.sleep(2 * (i + 1))


@dataclass
class Traff:
    kalla: str               # t.ex. "riksarkivet"
    kalla_id: str            # stabilt id hos källan (sida, post, mening)
    titel: str               # kort beskrivning av dokumentet
    datum: str = ""          # datering så som källan anger den
    referens: str = ""       # arkivreferens / signum / bibliografisk uppgift
    arkivplats: str = ""     # institution och hierarki
    text: str = ""           # textutdrag kring träffen (träffordet inom *...*)
    url: str = ""            # länk till källan
    bild_url: str = ""       # utsnitt av originalbilden (IIIF), om det finns
    helsida_url: str = ""    # hela sidan som bild
    sokord: str = ""         # mönstret som gav träffen
    begrepp: str = ""        # begreppet i ordlistan
    extra: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return hashlib.sha1(f"{self.kalla}|{self.kalla_id}".encode()).hexdigest()[:16]

    def som_dict(self) -> dict:
        d = asdict(self)
        d["id"] = self.id
        return d

"""SUP-TEST-AMB-01: garde de non-convergence forcée (candidat).

Aucune ressemblance de symbole ne prouve une identité de sens.
Ce module ne modifie ni le canon ni le moteur existant.
Auteur/origine de l'axiome: Jean-François Gadbois.
"""
from dataclasses import dataclass
from enum import Enum


class Statut(str, Enum):
    INCONNU = "INCONNU"
    AMBIGU = "AMBIGU"
    JUSTIFIE = "JUSTIFIE"


@dataclass(frozen=True)
class Interpretation:
    symbole: str
    sens: str
    provenance: str


@dataclass(frozen=True)
class Verdict:
    statut: Statut
    motif: str


def evaluer_convergence(a: Interpretation, b: Interpretation, justification: str = "") -> Verdict:
    """Ne jamais inférer une convergence à partir d'une seule ressemblance.

    Une justification explicite est une déclaration à examiner, pas une preuve
    vérifiée automatiquement. JUSTIFIE signifie seulement 'justification fournie'.
    """
    if not a.symbole or not b.symbole or not a.sens or not b.sens or not a.provenance or not b.provenance:
        return Verdict(Statut.INCONNU, "Information ou provenance manquante")
    if a.symbole == b.symbole and a.sens != b.sens:
        return Verdict(Statut.AMBIGU, "Même symbole, sens distincts : convergence non établie")
    if not justification.strip():
        return Verdict(Statut.INCONNU, "Relation non justifiée")
    return Verdict(Statut.JUSTIFIE, "Justification déclarée, validation externe requise")
